import datetime
import json
import os
import re
import time
import urllib.parse
import xml.etree.ElementTree as ET
import feedparser
import requests

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_PATH = os.path.join(REPO_ROOT, "_data", "daily_intel.json")
HOURS_WINDOW = 24
USER_AGENT = "Mozilla/5.0 (compatible; GregSurberIntelBot/1.0; +https://gregsurber.com)"

# Categorized RSS/Atom sources
FEEDS = {
    "24h News & Breaches": [
        ("The Record", "https://therecord.media/feed"),
        ("Dark Reading", "https://www.darkreading.com/rss.xml"),
        ("The Hacker News", "https://feeds.feedburner.com/TheHackersNews"),
        ("SANS ISC", "https://isc.sans.edu/rssfeed_full.xml"),
    ],
    "Vulnerability Mgmt": [
        ("Google Project Zero", "https://googleprojectzero.blogspot.com/feeds/posts/default"),
        ("CISA Advisories", "https://www.cisa.gov/cybersecurity-advisories/all.xml"),
        ("GreyNoise Labs", "https://www.labs.greynoise.io/grimoire/index.xml"),
    ],
    "Incident Response": [
        ("Mandiant / Google Cloud Sec", "https://cloudblog.withgoogle.com/topics/threat-intelligence/rss/"),
        ("Palo Alto Unit 42", "https://unit42.paloaltonetworks.com/feed/"),
        ("Cisco Talos", "https://blog.talosintelligence.com/rss/"),
    ],
    "Cloud & AI Security": [
        ("AWS Security Blog", "https://aws.amazon.com/blogs/security/feed/"),
        ("Microsoft Security Blog", "https://www.microsoft.com/en-us/security/blog/feed/"),
        ("Cloudflare Security", "https://blog.cloudflare.com/tag/security/rss/"),
    ],
    "New Tooling": [
        ("ProjectDiscovery", "https://blog.projectdiscovery.io/rss/"),
        ("SpecterOps", "https://posts.specterops.io/feed"),
        ("TrustedSec", "https://trustedsec.com/feed.rss"),
    ],
        "Learning": [
        ("Daniel Miessler", "https://newsletter.danielmiessler.com/archive"),
        ("Bruce Schneier", "https://www.schneier.com/feed/atom/"),
        ("Brian Krebs", "https://krebsonsecurity.com/feed/"),
    ],
}

CVE_REGEX = re.compile(r"\bCVE-\d{4}-\d{4,7}\b", re.IGNORECASE)


def get_cutoff():
    return datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=HOURS_WINDOW)


def parse_entry_date(entry):
    parsed = entry.get("published_parsed") or entry.get("updated_parsed")
    if not parsed:
        return None
    return datetime.datetime.fromtimestamp(time.mktime(parsed), tz=datetime.timezone.utc)


def clean_summary(raw_html, max_len=280):
    text = re.sub(r"<[^>]+>", " ", raw_html or "")
    text = re.sub(r"\s+", " ", text).strip()
    return (text[:max_len] + "...") if len(text) > max_len else text


def fetch_rss_items(cutoff):
    items = []
    headers = {"User-Agent": USER_AGENT}

    for category, sources in FEEDS.items():
        for source_name, url in sources:
            try:
                resp = requests.get(url, headers=headers, timeout=15)
                resp.raise_for_status()
                feed = feedparser.parse(resp.content)
            except Exception as exc:
                print(f"[WARN] Failed {source_name}: {exc}")
                continue

            for entry in feed.entries:
                pub_dt = parse_entry_date(entry)
                if not pub_dt or pub_dt < cutoff:
                    continue

                title = entry.get("title", "").strip()
                link = entry.get("link", "").strip()
                summary = clean_summary(entry.get("summary", ""))
                cves = sorted(set(m.upper() for m in CVE_REGEX.findall(f"{title} {summary}")))

                items.append({
                    "category": category,
                    "source": source_name,
                    "title": title,
                    "url": link,
                    "published": pub_dt.isoformat(),
                    "summary": summary,
                    "cves": cves,
                    "related_links": [],
                })
    return items


def fetch_cisa_kev(cutoff):
    url = "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json"
    items = []
    try:
        resp = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=15)
        resp.raise_for_status()
        data = resp.json()
        cutoff_date = cutoff.date()

        for vuln in data.get("vulnerabilities", []):
            added_str = vuln.get("dateAdded", "")
            try:
                added_dt = datetime.date.fromisoformat(added_str)
            except ValueError:
                continue

            if added_dt >= cutoff_date:
                cve_id = vuln.get("cveID", "").upper()
                items.append({
                    "category": "Vulnerability Mgmt",
                    "source": "CISA KEV",
                    "title": f"{cve_id}: {vuln.get('vulnerabilityName', 'Known Exploited Vulnerability')}",
                    "url": f"https://nvd.nist.gov/vuln/detail/{cve_id}",
                    "published": f"{added_str}T12:00:00+00:00",
                    "summary": clean_summary(vuln.get("shortDescription", "")),
                    "cves": [cve_id] if cve_id else [],
                    "related_links": [],
                })
    except Exception as exc:
        print(f"[WARN] Failed CISA KEV: {exc}")
    return items


def fetch_arxiv_research(cutoff):
    # Query recent AI security, vulnerability research, and offensive/defensive tooling papers
    query = (
        '(cat:cs.CR OR cat:cs.AI) AND '
        '(abs:"agentic" OR abs:"LLM security" OR abs:"prompt injection" OR '
        'abs:"vulnerability" OR abs:"malware" OR abs:"cloud security")'
    )
    encoded_q = urllib.parse.quote(query)
    url = f"http://export.arxiv.org/api/query?search_query={encoded_q}&sortBy=submittedDate&sortOrder=descending&max_results=20"
    items = []

    try:
        resp = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=15)
        resp.raise_for_status()
        root = ET.fromstring(resp.text)
        ns = {"atom": "http://www.w3.org/2005/Atom"}

        for entry in root.findall("atom:entry", ns):
            pub_text = entry.findtext("atom:published", default="", namespaces=ns)
            if not pub_text:
                continue
            pub_dt = datetime.datetime.fromisoformat(pub_text.replace("Z", "+00:00"))
            # arXiv updates in daily batches; use a 48h buffer so weekend/batch delays aren't missed
            if pub_dt < (cutoff - datetime.timedelta(hours=24)):
                continue

            title = re.sub(r"\s+", " ", entry.findtext("atom:title", default="", namespaces=ns)).strip()
            link = entry.findtext("atom:id", default="", namespaces=ns).strip()
            abstract = clean_summary(entry.findtext("atom:summary", default="", namespaces=ns), max_len=300)

            items.append({
                "category": "Cloud & AI Security",
                "source": "arXiv (cs.CR / cs.AI)",
                "title": title,
                "url": link,
                "published": pub_dt.isoformat(),
                "summary": abstract,
                "cves": [],
                "related_links": [],
            })
    except Exception as exc:
        print(f"[WARN] Failed arXiv: {exc}")
    return items


def deduplicate_by_cve_and_url(items):
    seen_urls = set()
    cve_primary = {}
    consolidated = []

    # Sort newest first
    items.sort(key=lambda x: x["published"], reverse=True)

    for item in items:
        if item["url"] in seen_urls:
            continue
        seen_urls.add(item["url"])

        matched_primary = None
        for cve in item["cves"]:
            if cve in cve_primary:
                matched_primary = cve_primary[cve]
                break

        if matched_primary:
            # Attach duplicate outlet coverage to the primary CVE card
            if item["source"] != matched_primary["source"]:
                matched_primary["related_links"].append({
                    "source": item["source"],
                    "title": item["title"],
                    "url": item["url"],
                })
        else:
            consolidated.append(item)
            for cve in item["cves"]:
                cve_primary[cve] = item

    return consolidated


def main():
    cutoff = get_cutoff()
    raw_items = []
    raw_items.extend(fetch_cisa_kev(cutoff))
    raw_items.extend(fetch_rss_items(cutoff))
    raw_items.extend(fetch_arxiv_research(cutoff))

    final_items = deduplicate_by_cve_and_url(raw_items)

    payload = {
        "generated_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "total_items": len(final_items),
        "categories": list(FEEDS.keys()),
        "items": final_items,
    }

    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    print(f"Wrote {len(final_items)} items to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
