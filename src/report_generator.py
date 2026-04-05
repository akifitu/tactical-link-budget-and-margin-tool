"""
Report Generator
=================
Produces an HTML dashboard and JSON summary from a list of AnalysisResult
objects. The HTML report is self-contained (no CDN dependencies) and
includes: budget table, margin visualization, scenario comparison, and
design recommendations for failing links.
"""

from __future__ import annotations

import json
import os
import sys
from typing import List

from jinja2 import Template

# Ensure project root is on sys.path so 'src' is importable regardless of cwd
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from src.margin_analyzer import AnalysisResult  # noqa: E402


# ---------------------------------------------------------------------------
# HTML template
# ---------------------------------------------------------------------------

_HTML_TEMPLATE = Template(r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Tactical Link Budget &amp; Margin Analysis Report</title>
<style>
/* ── Base ─────────────────────────────────────────────────── */
:root {
  --pass:    #22c55e;
  --fail:    #ef4444;
  --warn:    #f59e0b;
  --bg:      #0f172a;
  --card:    #1e293b;
  --card2:   #162032;
  --border:  #334155;
  --text:    #e2e8f0;
  --muted:   #94a3b8;
  --accent:  #38bdf8;
  --accent2: #818cf8;
}
*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
body {
  font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
  background: var(--bg);
  color: var(--text);
  padding: 2rem 2.5rem;
  line-height: 1.5;
}
a { color: var(--accent); }

/* ── Typography ───────────────────────────────────────────── */
h1 { color: var(--accent); font-size: 1.75rem; margin-bottom: .15rem; }
h2 { font-size: 1rem; font-weight: 600; }
h3 { font-size: .875rem; font-weight: 600; color: var(--muted);
     text-transform: uppercase; letter-spacing: .05em; margin-bottom: .5rem; }
.subtitle { color: var(--muted); font-size: .875rem; margin-bottom: 2.5rem; }

/* ── Summary bar ─────────────────────────────────────────── */
.summary-bar {
  display: flex; gap: 1rem; flex-wrap: wrap; margin-bottom: 2.5rem;
}
.stat-card {
  background: var(--card); border: 1px solid var(--border);
  border-radius: .625rem; padding: 1rem 1.5rem; min-width: 148px;
}
.stat-card .label { font-size: .7rem; color: var(--muted);
  text-transform: uppercase; letter-spacing: .06em; }
.stat-card .value { font-size: 1.5rem; font-weight: 700; margin-top: .2rem; }

/* ── Comparison table ────────────────────────────────────── */
.comparison-wrap { margin-bottom: 2.5rem; overflow-x: auto; }
.comparison-wrap h3 { margin-bottom: .75rem; }
table.comparison {
  width: 100%; border-collapse: collapse; font-size: .825rem;
}
table.comparison th {
  background: var(--card2); color: var(--muted); font-size: .7rem;
  text-transform: uppercase; letter-spacing: .05em;
  padding: .6rem 1rem; text-align: left; border-bottom: 1px solid var(--border);
}
table.comparison td {
  padding: .6rem 1rem; border-bottom: 1px solid var(--border);
}
table.comparison tr:last-child td { border-bottom: none; }
table.comparison tr:hover td { background: rgba(56,189,248,.04); }

/* ── Margin bar visualization ────────────────────────────── */
.margin-bar-wrap { margin: .5rem 0 0; }
.margin-bar-track {
  background: var(--card2); border-radius: 4px; height: 12px;
  position: relative; overflow: hidden; margin-top: .35rem;
}
.margin-bar-fill {
  height: 100%; border-radius: 4px;
  transition: width .3s ease;
}
.margin-bar-threshold {
  position: absolute; top: 0; bottom: 0; width: 2px;
  background: var(--warn); opacity: .8;
}

/* ── Scenario cards ──────────────────────────────────────── */
.scenario-grid { display: flex; flex-direction: column; gap: 1.5rem; }
.scenario-card {
  background: var(--card); border: 1px solid var(--border);
  border-radius: .625rem; overflow: hidden;
}
.scenario-card.card-fail { border-color: rgba(239,68,68,.4); }
.scenario-card.card-pass { border-color: rgba(34,197,94,.25); }

.card-header {
  display: flex; justify-content: space-between; align-items: flex-start;
  padding: 1rem 1.5rem; border-bottom: 1px solid var(--border);
  gap: 1rem;
}
.card-header-left h2 { color: var(--accent2); }
.card-header-left .env-tag {
  display: inline-block; margin-top: .25rem;
  font-size: .7rem; color: var(--muted);
  text-transform: uppercase; letter-spacing: .07em;
}

/* ── Verdict badge ───────────────────────────────────────── */
.badge {
  display: inline-flex; align-items: center; gap: .35rem;
  padding: .3rem .85rem; border-radius: 9999px;
  font-size: .75rem; font-weight: 700; white-space: nowrap;
  flex-shrink: 0;
}
.badge-pass { background: rgba(34,197,94,.12); color: var(--pass);
              border: 1px solid rgba(34,197,94,.3); }
.badge-fail { background: rgba(239,68,68,.12); color: var(--fail);
              border: 1px solid rgba(239,68,68,.3); }

/* ── Metric grid ─────────────────────────────────────────── */
.metric-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(160px, 1fr));
  gap: 1px; background: var(--border);
}
.metric-cell {
  background: var(--card); padding: .75rem 1rem;
}
.metric-cell .m-label { font-size: .68rem; color: var(--muted);
  text-transform: uppercase; letter-spacing: .06em; }
.metric-cell .m-value { font-size: 1.1rem; font-weight: 600; margin-top: .1rem; }
.metric-cell .m-unit  { font-size: .7rem; color: var(--muted); margin-left: .2rem; }

/* ── Budget table ────────────────────────────────────────── */
.budget-section { padding: 1.25rem 1.5rem; border-top: 1px solid var(--border); }
table.budget { width: 100%; border-collapse: collapse; font-size: .825rem; }
table.budget th { color: var(--muted); font-size: .7rem; text-transform: uppercase;
  letter-spacing: .05em; padding: .45rem .75rem; text-align: left;
  background: var(--card2); }
table.budget td { padding: .45rem .75rem; border-top: 1px solid rgba(51,65,85,.5); }
table.budget tr.highlight td { background: rgba(56,189,248,.05); font-weight: 600; }
table.budget .row-margin td { border-top: 2px solid var(--border); }

/* ── Recommendations ─────────────────────────────────────── */
.recs-section {
  padding: 1.25rem 1.5rem; border-top: 1px solid var(--border);
  background: rgba(239,68,68,.04);
}
.recs-section h3 { color: var(--fail); }
.recs-list { list-style: none; display: flex; flex-direction: column; gap: .5rem; }
.recs-list li {
  padding: .6rem .9rem;
  background: var(--card2); border-radius: .375rem;
  font-size: .825rem; line-height: 1.55;
  border-left: 3px solid var(--warn);
}
.recs-list li.cat-a { border-left-color: #60a5fa; }
.recs-list li.cat-b { border-left-color: #f59e0b; }
.recs-list li.cat-c { border-left-color: #c084fc; }

/* ── Summary box ─────────────────────────────────────────── */
.summary-box {
  padding: .75rem 1rem; margin: 1rem 1.5rem 0;
  border-radius: .375rem; font-size: .85rem;
  background: var(--card2); border-left: 4px solid var(--accent2);
}
.summary-box.box-fail { border-left-color: var(--fail); }
.summary-box.box-pass { border-left-color: var(--pass); }

/* ── Colours ─────────────────────────────────────────────── */
.pass   { color: var(--pass); }
.fail   { color: var(--fail); }
.warn   { color: var(--warn); }
.accent { color: var(--accent); }

/* ── Footer ──────────────────────────────────────────────── */
footer {
  margin-top: 3.5rem; text-align: center;
  color: var(--muted); font-size: .75rem;
  border-top: 1px solid var(--border); padding-top: 1.5rem;
}
</style>
</head>
<body>

<h1>Tactical Link Budget &amp; Margin Analysis</h1>
<p class="subtitle">
  Systems Engineering Portfolio &mdash;
  {{ analyses | length }} scenario(s) evaluated &mdash;
  Pass threshold: {{ analyses[0].budget.required_margin_db }} dB link margin
</p>

{# ── Summary bar ───────────────────────────────────────────────────────── #}
{% set pass_count = analyses | selectattr('passed') | list | length %}
{% set margins    = analyses | map(attribute='budget.link_margin_db') | list %}
{% set best_m     = margins | max %}
{% set worst_m    = margins | min %}

<div class="summary-bar">
  <div class="stat-card">
    <div class="label">Scenarios</div>
    <div class="value accent">{{ analyses | length }}</div>
  </div>
  <div class="stat-card">
    <div class="label">Passing</div>
    <div class="value {% if pass_count == analyses|length %}pass{% else %}fail{% endif %}">
      {{ pass_count }} / {{ analyses | length }}
    </div>
  </div>
  <div class="stat-card">
    <div class="label">Best Margin</div>
    <div class="value {% if best_m >= 0 %}pass{% else %}fail{% endif %}">
      {{ "%.1f"|format(best_m) }} dB
    </div>
  </div>
  <div class="stat-card">
    <div class="label">Worst Margin</div>
    <div class="value {% if worst_m >= analyses[0].budget.required_margin_db %}pass{% elif worst_m >= 0 %}warn{% else %}fail{% endif %}">
      {{ "%.1f"|format(worst_m) }} dB
    </div>
  </div>
</div>

{# ── Scenario comparison table ──────────────────────────────────────────── #}
<div class="comparison-wrap">
  <h3>Scenario Comparison</h3>
  <table class="comparison">
    <thead>
      <tr>
        <th>Case ID</th>
        <th>Scenario</th>
        <th>Environment</th>
        <th>Freq (MHz)</th>
        <th>Distance (km)</th>
        <th>EIRP (dBm)</th>
        <th>Rx Power (dBm)</th>
        <th>SNR (dB)</th>
        <th>Margin (dB)</th>
        <th>Verdict</th>
      </tr>
    </thead>
    <tbody>
    {% for a in analyses %}
      <tr>
        <td>{{ a.scenario.case_id }}</td>
        <td>{{ a.scenario.scenario_name }}</td>
        <td style="text-transform:capitalize">{{ a.scenario.environment }}</td>
        <td>{{ "%.0f"|format(a.scenario.frequency_mhz) }}</td>
        <td>{{ "%.1f"|format(a.scenario.distance_km) }}</td>
        <td>{{ "%+.1f"|format(a.budget.eirp_dbm) }}</td>
        <td>{{ "%+.1f"|format(a.budget.rx_power_dbm) }}</td>
        <td>{{ "%+.1f"|format(a.budget.snr_db) }}</td>
        <td class="{% if a.budget.link_margin_db >= a.budget.required_margin_db %}pass{% else %}fail{% endif %}">
          {{ "%+.1f"|format(a.budget.link_margin_db) }}
        </td>
        <td>
          <span class="badge badge-{{ 'pass' if a.passed else 'fail' }}">
            {{ a.verdict }}
          </span>
        </td>
      </tr>
    {% endfor %}
    </tbody>
  </table>
</div>

{# ── Per-scenario detail cards ──────────────────────────────────────────── #}
<div class="scenario-grid">
{% for a in analyses %}
  {% set r = a.budget %}
  {% set cfg = a.scenario %}
  {% set margin_pct = [([r.link_margin_db / (r.required_margin_db * 2) * 100, 0]|max), 100]|min %}

  <div class="scenario-card {{ 'card-pass' if a.passed else 'card-fail' }}">

    {# Header #}
    <div class="card-header">
      <div class="card-header-left">
        <h2>{{ cfg.case_id }} &mdash; {{ cfg.scenario_name }}</h2>
        <span class="env-tag">{{ cfg.environment }} &bull;
          {{ "%.0f"|format(cfg.frequency_mhz) }} MHz &bull;
          {{ "%.1f"|format(cfg.distance_km) }} km</span>
      </div>
      <span class="badge badge-{{ 'pass' if a.passed else 'fail' }}">
        {{ a.verdict }}
      </span>
    </div>

    {# Summary sentence #}
    <div class="summary-box {{ 'box-pass' if a.passed else 'box-fail' }}">
      {{ a.summary }}
    </div>

    {# Key metrics #}
    <div class="metric-grid">
      <div class="metric-cell">
        <div class="m-label">EIRP</div>
        <div class="m-value">{{ "%+.1f"|format(r.eirp_dbm) }}<span class="m-unit">dBm</span></div>
      </div>
      <div class="metric-cell">
        <div class="m-label">FSPL</div>
        <div class="m-value">{{ "%.1f"|format(r.fspl_db) }}<span class="m-unit">dB</span></div>
      </div>
      <div class="metric-cell">
        <div class="m-label">Rx Power</div>
        <div class="m-value">{{ "%+.1f"|format(r.rx_power_dbm) }}<span class="m-unit">dBm</span></div>
      </div>
      <div class="metric-cell">
        <div class="m-label">Noise Floor</div>
        <div class="m-value">{{ "%+.1f"|format(r.noise_floor_dbm) }}<span class="m-unit">dBm</span></div>
      </div>
      <div class="metric-cell">
        <div class="m-label">SNR</div>
        <div class="m-value">{{ "%+.1f"|format(r.snr_db) }}<span class="m-unit">dB</span></div>
      </div>
      <div class="metric-cell">
        <div class="m-label">Link Margin</div>
        <div class="m-value {{ 'pass' if a.passed else 'fail' }}">
          {{ "%+.1f"|format(r.link_margin_db) }}<span class="m-unit">dB</span>
        </div>
        <div class="margin-bar-wrap">
          <div class="margin-bar-track">
            <div class="margin-bar-fill"
                 style="width:{{ margin_pct }}%;
                        background:{{ '#22c55e' if a.passed else '#ef4444' }};"></div>
            <div class="margin-bar-threshold"
                 style="left:50%;"></div>
          </div>
        </div>
      </div>
    </div>

    {# Detailed budget table #}
    <div class="budget-section">
      <h3>Link Budget Breakdown</h3>
      <table class="budget">
        <thead>
          <tr><th>Parameter</th><th>Value</th><th>Unit</th><th>Notes</th></tr>
        </thead>
        <tbody>
          <tr><td>Tx Power</td><td>{{ "%+.1f"|format(cfg.tx_power_dbm) }}</td><td>dBm</td><td>Radio output power</td></tr>
          <tr><td>Tx Antenna Gain</td><td>+{{ "%.1f"|format(cfg.tx_gain_dbi) }}</td><td>dBi</td><td></td></tr>
          <tr><td>Tx Cable Loss</td><td>&minus;{{ "%.1f"|format(cfg.tx_cable_loss_db) }}</td><td>dB</td><td>Feedline + connectors</td></tr>
          <tr class="highlight"><td>EIRP</td><td>{{ "%+.1f"|format(r.eirp_dbm) }}</td><td>dBm</td><td>P_tx + G_tx &minus; L_cable</td></tr>
          <tr><td>&nbsp;</td><td></td><td></td><td></td></tr>
          <tr><td>FSPL</td><td>&minus;{{ "%.1f"|format(r.fspl_db) }}</td><td>dB</td><td>20·log(d·f) + 32.44</td></tr>
          <tr><td>Rx Cable Loss</td><td>&minus;{{ "%.1f"|format(cfg.rx_cable_loss_db) }}</td><td>dB</td><td></td></tr>
          <tr><td>Misc Losses</td><td>&minus;{{ "%.1f"|format(cfg.misc_loss_db) }}</td><td>dB</td><td>Clutter, diffraction, connectors</td></tr>
          <tr><td>Rx Antenna Gain</td><td>+{{ "%.1f"|format(cfg.rx_gain_dbi) }}</td><td>dBi</td><td></td></tr>
          <tr class="highlight"><td>Rx Power</td><td>{{ "%+.1f"|format(r.rx_power_dbm) }}</td><td>dBm</td><td>EIRP + G_rx &minus; losses</td></tr>
          <tr><td>&nbsp;</td><td></td><td></td><td></td></tr>
          <tr><td>Noise Floor</td><td>{{ "%+.1f"|format(r.noise_floor_dbm) }}</td><td>dBm</td><td>kTB + NF</td></tr>
          <tr class="highlight"><td>SNR</td><td>{{ "%+.1f"|format(r.snr_db) }}</td><td>dB</td><td>Rx Power &minus; Noise Floor</td></tr>
          <tr><td>Required SNR</td><td>&minus;{{ "%.1f"|format(r.required_snr_db) }}</td><td>dB</td><td>Modulation / BER requirement</td></tr>
          <tr><td>Fade Margin Applied</td><td>&minus;{{ "%.1f"|format(cfg.fade_margin_db) }}</td><td>dB</td><td>Engineering reserve</td></tr>
          <tr class="row-margin highlight">
            <td>Link Margin</td>
            <td class="{{ 'pass' if a.passed else 'fail' }}">{{ "%+.1f"|format(r.link_margin_db) }}</td>
            <td>dB</td>
            <td>Threshold: ≥ {{ r.required_margin_db }} dB
                &rarr; <strong class="{{ 'pass' if a.passed else 'fail' }}">{{ a.verdict }}</strong>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    {# Recommendations (FAIL only) #}
    {% if not a.passed and a.recommendations %}
    <div class="recs-section">
      <h3>Design Recommendations ({{ a.recommendations | length }})</h3>
      <ul class="recs-list">
        {% for rec in a.recommendations %}
        <li class="{% if rec.startswith('[a]') %}cat-a{% elif rec.startswith('[b]') %}cat-b{% elif rec.startswith('[c]') %}cat-c{% endif %}">
          {{ rec }}
        </li>
        {% endfor %}
      </ul>
    </div>
    {% endif %}

  </div>
{% endfor %}
</div>

<footer>
  Tactical Link Budget &amp; Margin Tool &mdash; Systems Engineering Portfolio<br>
  Formulas: EIRP = P_tx + G_tx &minus; L_tx &nbsp;|&nbsp;
  FSPL = 20·log(d·f) + 32.44 &nbsp;|&nbsp;
  Margin = SNR &minus; SNR<sub>req</sub> &minus; Fade &nbsp;|&nbsp;
  Pass threshold: ≥ {{ analyses[0].budget.required_margin_db }} dB
</footer>

</body>
</html>
""")


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

class ReportGenerator:
    """Generates HTML and JSON reports from a list of AnalysisResult objects."""

    def generate_html(self, analyses: List[AnalysisResult]) -> str:
        """Render and return the HTML report as a string."""
        return _HTML_TEMPLATE.render(analyses=analyses)

    def write_html(self, analyses: List[AnalysisResult], path: str) -> None:
        """Write the HTML report to disk."""
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(self.generate_html(analyses))

    def generate_json(self, analyses: List[AnalysisResult]) -> str:
        """Serialise all analysis results to a JSON string."""
        records = []
        for a in analyses:
            records.append({
                "scenario_name": a.scenario.scenario_name,
                "case_id": a.scenario.case_id,
                "environment": a.scenario.environment,
                "frequency_mhz": a.scenario.frequency_mhz,
                "distance_km": a.scenario.distance_km,
                "eirp_dbm": a.budget.eirp_dbm,
                "fspl_db": a.budget.fspl_db,
                "total_loss_db": a.budget.total_loss_db,
                "rx_power_dbm": a.budget.rx_power_dbm,
                "noise_floor_dbm": a.budget.noise_floor_dbm,
                "snr_db": a.budget.snr_db,
                "link_margin_db": a.budget.link_margin_db,
                "required_margin_db": a.budget.required_margin_db,
                "margin_deficit_db": a.budget.margin_deficit_db,
                "passed": a.passed,
                "verdict": a.verdict,
                "summary": a.summary,
                "recommendations": a.recommendations,
            })
        return json.dumps(records, indent=2)

    def write_json(self, analyses: List[AnalysisResult], path: str) -> None:
        """Write the JSON summary to disk."""
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(self.generate_json(analyses))
