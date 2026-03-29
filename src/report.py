"""
Report generation module.

Produces CSV and HTML reports from a list of completed LinkCase objects.
"""

from __future__ import annotations

import csv
import io
import os
from typing import List

from jinja2 import Template

from .link_budget import LinkCase

# ---------------------------------------------------------------------------
# CSV
# ---------------------------------------------------------------------------
CSV_COLUMNS = [
    "case_id",
    "description",
    "frequency_mhz",
    "tx_power_dbm",
    "tx_antenna_gain_dbi",
    "rx_antenna_gain_dbi",
    "distance_km",
    "bandwidth_mhz",
    "modulation",
    "fspl_db",
    "total_path_loss_db",
    "eirp_dbm",
    "rx_power_dbm",
    "noise_floor_dbm",
    "snr_db",
    "required_ebno_db",
    "link_margin_db",
    "throughput_mbps",
    "availability_percent",
    "requirements_pass",
    "requirements_total",
]


def _case_to_row(case: LinkCase) -> dict:
    p = case.parameters
    r = case.result
    passed = sum(1 for v in case.verdicts if v.passed)
    total = len(case.verdicts)
    return {
        "case_id": case.case_id,
        "description": case.description,
        "frequency_mhz": p.frequency_mhz,
        "tx_power_dbm": p.tx_power_dbm,
        "tx_antenna_gain_dbi": p.tx_antenna_gain_dbi,
        "rx_antenna_gain_dbi": p.rx_antenna_gain_dbi,
        "distance_km": p.distance_km,
        "bandwidth_mhz": p.bandwidth_mhz,
        "modulation": p.modulation.value,
        "fspl_db": r.fspl_db,
        "total_path_loss_db": r.total_path_loss_db,
        "eirp_dbm": r.eirp_dbm,
        "rx_power_dbm": r.rx_power_dbm,
        "noise_floor_dbm": r.noise_floor_dbm,
        "snr_db": r.snr_db,
        "required_ebno_db": r.required_ebno_db,
        "link_margin_db": r.link_margin_db,
        "throughput_mbps": r.throughput_mbps,
        "availability_percent": r.availability_percent,
        "requirements_pass": passed,
        "requirements_total": total,
    }


def generate_csv(cases: List[LinkCase]) -> str:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=CSV_COLUMNS)
    writer.writeheader()
    for c in cases:
        writer.writerow(_case_to_row(c))
    return buf.getvalue()


def write_csv(cases: List[LinkCase], path: str) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", newline="") as f:
        f.write(generate_csv(cases))


# ---------------------------------------------------------------------------
# HTML
# ---------------------------------------------------------------------------
HTML_TEMPLATE = Template("""\
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Link Budget Analysis Report</title>
<style>
  :root { --pass: #22c55e; --fail: #ef4444; --bg: #0f172a; --card: #1e293b;
          --text: #e2e8f0; --border: #334155; --accent: #38bdf8; }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { font-family: 'Segoe UI', system-ui, sans-serif; background: var(--bg);
         color: var(--text); padding: 2rem; }
  h1 { color: var(--accent); margin-bottom: .25rem; }
  .subtitle { color: #94a3b8; margin-bottom: 2rem; font-size: .9rem; }
  .summary-bar { display: flex; gap: 1.5rem; margin-bottom: 2rem; flex-wrap: wrap; }
  .summary-card { background: var(--card); border: 1px solid var(--border);
                  border-radius: .5rem; padding: 1rem 1.5rem; min-width: 160px; }
  .summary-card .label { font-size: .75rem; color: #94a3b8; text-transform: uppercase; }
  .summary-card .value { font-size: 1.5rem; font-weight: 700; margin-top: .25rem; }
  .case { background: var(--card); border: 1px solid var(--border);
          border-radius: .5rem; margin-bottom: 1.5rem; overflow: hidden; }
  .case-header { padding: 1rem 1.5rem; border-bottom: 1px solid var(--border);
                 display: flex; justify-content: space-between; align-items: center; }
  .case-header h2 { font-size: 1rem; color: var(--accent); }
  .badge { padding: .25rem .75rem; border-radius: 9999px; font-size: .75rem;
           font-weight: 600; }
  .badge-pass { background: rgba(34,197,94,.15); color: var(--pass); }
  .badge-fail { background: rgba(239,68,68,.15); color: var(--fail); }
  .metrics { display: grid; grid-template-columns: repeat(auto-fill, minmax(180px, 1fr));
             gap: 1px; background: var(--border); }
  .metric { background: var(--card); padding: .75rem 1rem; }
  .metric .label { font-size: .7rem; color: #94a3b8; text-transform: uppercase; }
  .metric .value { font-size: 1.1rem; font-weight: 600; margin-top: .15rem; }
  table { width: 100%; border-collapse: collapse; }
  th, td { padding: .5rem 1rem; text-align: left; font-size: .85rem; }
  th { background: var(--bg); color: #94a3b8; font-weight: 600;
       text-transform: uppercase; font-size: .7rem; }
  td { border-top: 1px solid var(--border); }
  .pass { color: var(--pass); } .fail { color: var(--fail); }
  footer { margin-top: 3rem; text-align: center; color: #475569; font-size: .75rem; }
</style>
</head>
<body>

<h1>Link Budget Analysis Report</h1>
<p class="subtitle">Generated scenarios: {{ cases | length }}</p>

<div class="summary-bar">
  <div class="summary-card">
    <div class="label">Total Cases</div>
    <div class="value">{{ cases | length }}</div>
  </div>
  <div class="summary-card">
    <div class="label">All Requirements Met</div>
    <div class="value {% if all_pass %}pass{% else %}fail{% endif %}">
      {{ pass_count }} / {{ cases | length }}
    </div>
  </div>
  <div class="summary-card">
    <div class="label">Best Margin</div>
    <div class="value">{{ best_margin }} dB</div>
  </div>
  <div class="summary-card">
    <div class="label">Worst Margin</div>
    <div class="value {% if worst_margin < 0 %}fail{% endif %}">{{ worst_margin }} dB</div>
  </div>
</div>

{% for case in cases %}
<div class="case">
  <div class="case-header">
    <h2>{{ case.case_id }} &mdash; {{ case.description }}</h2>
    {% set passed = case.verdicts | selectattr('passed') | list | length %}
    {% set total = case.verdicts | length %}
    {% if total > 0 %}
    <span class="badge {% if passed == total %}badge-pass{% else %}badge-fail{% endif %}">
      {{ passed }}/{{ total }} requirements
    </span>
    {% endif %}
  </div>

  <div class="metrics">
    <div class="metric"><div class="label">EIRP</div><div class="value">{{ case.result.eirp_dbm }} dBm</div></div>
    <div class="metric"><div class="label">FSPL</div><div class="value">{{ case.result.fspl_db }} dB</div></div>
    <div class="metric"><div class="label">Total Path Loss</div><div class="value">{{ case.result.total_path_loss_db }} dB</div></div>
    <div class="metric"><div class="label">Rx Power</div><div class="value">{{ case.result.rx_power_dbm }} dBm</div></div>
    <div class="metric"><div class="label">Noise Floor</div><div class="value">{{ case.result.noise_floor_dbm }} dBm</div></div>
    <div class="metric"><div class="label">SNR</div><div class="value">{{ case.result.snr_db }} dB</div></div>
    <div class="metric"><div class="label">Link Margin</div>
      <div class="value {% if case.result.link_margin_db >= 0 %}pass{% else %}fail{% endif %}">
        {{ case.result.link_margin_db }} dB
      </div>
    </div>
    <div class="metric"><div class="label">Throughput</div><div class="value">{{ case.result.throughput_mbps }} Mbps</div></div>
    <div class="metric"><div class="label">Availability</div><div class="value">{{ "%.4f" | format(case.result.availability_percent) }}%</div></div>
  </div>

  {% if case.verdicts %}
  <table>
    <thead><tr><th>Requirement</th><th>Metric</th><th>Threshold</th><th>Actual</th><th>Result</th></tr></thead>
    <tbody>
    {% for v in case.verdicts %}
    <tr>
      <td>{{ v.requirement.name }}</td>
      <td>{{ v.requirement.metric }}</td>
      <td>{{ v.requirement.operator }} {{ v.requirement.threshold }} {{ v.requirement.unit }}</td>
      <td>{{ "%.2f" | format(v.actual) }} {{ v.requirement.unit }}</td>
      <td class="{% if v.passed %}pass{% else %}fail{% endif %}">
        {% if v.passed %}PASS{% else %}FAIL{% endif %}
      </td>
    </tr>
    {% endfor %}
    </tbody>
  </table>
  {% endif %}
</div>
{% endfor %}

<footer>Tactical Link Budget &amp; Margin Tool &mdash; Report generated automatically</footer>
</body>
</html>
""")


def generate_html(cases: List[LinkCase]) -> str:
    margins = [c.result.link_margin_db for c in cases if c.result]
    pass_count = sum(
        1 for c in cases
        if c.verdicts and all(v.passed for v in c.verdicts)
    )
    return HTML_TEMPLATE.render(
        cases=cases,
        all_pass=(pass_count == len(cases)),
        pass_count=pass_count,
        best_margin=max(margins) if margins else "N/A",
        worst_margin=min(margins) if margins else "N/A",
    )


def write_html(cases: List[LinkCase], path: str) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(generate_html(cases))
