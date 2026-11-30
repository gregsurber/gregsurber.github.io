---
layout: single
title: "24-Hour Security & Research Briefing"
permalink: /intel/
author_profile: true
toc: false
---

<style>
  .intel-meta {
    font-size: 0.85em;
    color: #d8dee9;
    margin-bottom: 1rem;
  }
  .intel-filters {
    display: flex;
    flex-wrap: wrap;
    gap: 0.45rem;
    margin: 1rem 0 1.5rem;
  }
  .intel-filter-btn {
    padding: 0.4rem 0.8rem;
    border: 1px solid #4c566a;
    border-radius: 4px;
    background: #2e3440;
    color: #eceff4;
    cursor: pointer;
    font-size: 0.8rem;
    transition: all 0.15s ease;
  }
  .intel-filter-btn:hover {
    border-color: #88c0d0;
  }
  .intel-filter-btn.active {
    background: #5e81ac;
    border-color: #88c0d0;
    color: #eceff4;
    font-weight: 600;
  }
  .intel-card {
    background: #3b4252;
    border-left: 4px solid #88c0d0;
    border-radius: 4px;
    padding: 1rem 1.2rem;
    margin-bottom: 1rem;
  }
  .intel-card[data-category="Vulnerability Mgmt"] { border-left-color: #bf616a; }
  .intel-card[data-category="Incident Response"] { border-left-color: #d08770; }
  .intel-card[data-category="Cloud & AI Security"] { border-left-color: #a3be8c; }
  .intel-card[data-category="New Tooling"] { border-left-color: #b48ead; }

  .intel-card-top {
    display: flex;
    justify-content: space-between;
    font-size: 0.78em;
    color: #d8dee9;
    margin-bottom: 0.35rem;
  }
  .intel-title {
    margin: 0 0 0.45rem !important;
    font-size: 1.05em !important;
    border-bottom: none !important;
    padding-bottom: 0 !important;
  }
  .intel-title a {
    color: #88c0d0;
    text-decoration: none;
  }
  .intel-title a:hover {
    text-decoration: underline;
  }
  .intel-summary {
    margin: 0 0 0.5rem;
    font-size: 0.88em;
    line-height: 1.5;
    color: #eceff4;
  }
  .cve-badge {
    display: inline-block;
    font-family: monospace;
    font-size: 0.75em;
    padding: 0.1rem 0.45rem;
    margin-right: 0.35rem;
    border-radius: 3px;
    background: rgba(191, 97, 106, 0.25);
    border: 1px solid #bf616a;
    color: #eceff4;
  }
  .related-list {
    margin: 0.5rem 0 0;
    padding-left: 1.2rem;
    font-size: 0.82em;
    color: #d8dee9;
  }
</style>

<p class="intel-meta">
  Last updated: <strong>{{ site.data.daily_intel.generated_at | default: "Pending first run" }}</strong>
  &bull; Items tracked: <strong>{{ site.data.daily_intel.total_items | default: 0 }}</strong>
</p>

<div class="intel-filters" id="intel-filters">
  <button class="intel-filter-btn active" data-category="ALL">All ({{ site.data.daily_intel.total_items | default: 0 }})</button>
  {% for cat in site.data.daily_intel.categories %}
  <button class="intel-filter-btn" data-category="{{ cat }}">{{ cat }}</button>
  {% endfor %}
</div>

<div id="intel-feed">
  {% for item in site.data.daily_intel.items %}
  <article class="intel-card" data-category="{{ item.category }}">
    <div class="intel-card-top">
      <span><strong>{{ item.category }}</strong> &mdash; {{ item.source }}</span>
      <time datetime="{{ item.published }}">{{ item.published | date: "%b %d, %H:%M UTC" }}</time>
    </div>
    <h3 class="intel-title">
      <a href="{{ item.url }}" target="_blank" rel="noopener noreferrer">{{ item.title }}</a>
    </h3>
    {% if item.cves.size > 0 %}
    <div style="margin-bottom: 0.4rem;">
      {% for cve in item.cves %}
      <span class="cve-badge">{{ cve }}</span>
      {% endfor %}
    </div>
    {% endif %}
    <p class="intel-summary">{{ item.summary }}</p>
    {% if item.related_links.size > 0 %}
    <ul class="related-list">
      {% for rel in item.related_links %}
      <li>Also covered by <strong>{{ rel.source }}</strong>: <a href="{{ rel.url }}" target="_blank" rel="noopener noreferrer">{{ rel.title }}</a></li>
      {% endfor %}
    </ul>
    {% endif %}
  </article>
  {% endfor %}
</div>

<script>
  document.querySelectorAll('.intel-filter-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('.intel-filter-btn').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      const selected = btn.getAttribute('data-category');
      document.querySelectorAll('.intel-card').forEach(card => {
        card.style.display = (selected === 'ALL' || card.getAttribute('data-category') === selected) ? 'block' : 'none';
      });
    });
  });
</script>
