# Tactical Link Budget & Margin Tool

A systems-engineering-grade Python tool for planning tactical radio links.
It computes EIRP, free-space path loss, received power, SNR, and link margin;
evaluates pass/fail against design thresholds; estimates link availability;
and generates an HTML dashboard with scenario comparisons and design
recommendations.

---

## Features

- **RF link budget engine** — EIRP, FSPL, received power, noise floor, SNR, link margin
- **Margin analysis** — pass/fail at the 6 dB field-operations threshold with design recommendations
- **Three tactical scenarios** — Urban (2 km), Rural (15 km), Mountainous (8 km)
- **HTML report** — budget table, margin visualization, scenario comparison, design suggestions
- **YAML-driven configuration** — all scenario parameters live in `configs/`
- **Traceability** — requirements IDs (SN-001..005, SR-001..010, SUB-001..008) with verification matrix
- **GitHub Actions** — CI runs all scenarios and uploads the HTML report as an artifact

---

## Quick Start

```bash
pip install -r requirements.txt

# Run a single scenario (YAML-driven CLI)
python src/link_budget.py --scenario configs/scenario_rural.yaml

# Run all built-in scenarios and generate HTML + JSON
python src/link_budget.py --all

# Run the full test suite
pytest tests/ -v
```

---

## Project Structure

```
tactical-link-budget-and-margin-tool/
├── README.md
├── requirements.txt
├── .github/workflows/report.yml         # CI: run all scenarios, upload report
├── requirements/
│   ├── stakeholder_needs.yaml           # SN-001 … SN-005
│   ├── system_requirements.yaml         # SR-001 … SR-010
│   └── subsystem_requirements.yaml      # SUB-001 … SUB-008
├── interfaces/
│   └── interface_definitions.yaml       # ICD between subsystems
├── verification/
│   ├── test_cases.yaml                  # Formal test cases
│   └── traceability_matrix.csv          # Req → test mapping
├── src/
│   ├── link_budget.py                   # Core calculations + CLI
│   ├── margin_analyzer.py               # Margin analysis, pass/fail, recommendations
│   ├── report_generator.py              # HTML & JSON report generation
│   └── scenarios.py                     # Predefined tactical scenarios
├── configs/
│   ├── scenario_urban.yaml
│   ├── scenario_rural.yaml
│   └── scenario_mountainous.yaml
├── results/
│   ├── sample_report.html               # Pre-generated sample
│   └── link_budget_summary.json         # Pre-generated JSON summary
├── docs/
│   └── mission_scenario.md              # Mission context and planning narrative
└── tests/
    └── test_link_budget.py              # Unit + integration tests
```

---

## Link Budget Formulas

```
EIRP (dBm)      = P_tx + G_tx - L_cable_tx
FSPL (dB)       = 20·log10(4π·d·f / c)   [SI units]
                = 20·log10(d_km) + 20·log10(f_MHz) + 32.44
Rx Power (dBm)  = EIRP + G_rx - FSPL - L_cable_rx - L_misc
Noise Floor     = k·T·B (dBm) + NF
SNR (dB)        = Rx Power - Noise Floor
Link Margin (dB)= SNR - SNR_required - Fade_margin
```

Pass threshold: **Link Margin ≥ 6 dB** for field operations.

---

## Scenarios

| Scenario | Frequency | Distance | Environment |
|----------|-----------|----------|-------------|
| Urban    | 2.4 GHz   | 2 km     | Cluttered urban, building clutter |
| Rural    | 900 MHz   | 15 km    | Open terrain, low obstruction |
| Mountainous | 400 MHz | 8 km   | Terrain shielding, knife-edge diffraction |

---

## Mission Context

A radio operator must plan a 10 km tactical link between two infantry units
in mountainous terrain. See `docs/mission_scenario.md` for the full planning
narrative, scenario assumptions, and design trade-offs.

---

## Testing

```bash
pytest tests/ -v
```

---

## License

MIT
