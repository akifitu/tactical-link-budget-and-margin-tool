# Tactical Link Budget & Margin Tool

A Python-based link budget analysis tool for tactical radio and Ethernet backbone planning. Computes free-space path loss, received power, SNR, link margin, throughput estimates, and availability — then evaluates pass/fail requirements for each scenario.

## Features

- **Link budget engine** — FSPL, EIRP, noise floor, SNR, link margin
- **Modulation support** — BPSK, QPSK, 16-QAM, 64-QAM, 256-QAM with spectral efficiency and Eb/No thresholds
- **Requirement verification** — define pass/fail criteria per scenario (margin, throughput, availability)
- **Case management** — each scenario gets a unique case ID for traceability
- **Dual reporting** — CSV for data analysis, HTML for visual dashboards
- **Availability estimation** — simplified Rayleigh fading model

## Quick Start

```bash
pip install -r requirements.txt

# Run built-in scenarios
python main.py

# Run custom scenarios from JSON
python main.py -i examples/custom_scenarios.json

# Custom output path
python main.py -o reports/my_analysis
```

## Built-in Scenarios

| Case ID | Description | Frequency | Distance | Modulation |
|---------|------------|-----------|----------|------------|
| LC-URBAN-01 | Urban backbone – high-throughput Ethernet bridge | 5.8 GHz | 3 km | 64-QAM |
| LC-RURAL-02 | Rural long-haul – reliability-focused | 2.4 GHz | 15 km | QPSK |
| LC-TACT-03 | Tactical manpack – UHF max range | 400 MHz | 8 km | BPSK |
| LC-MMWAVE-04 | mmWave short-range – high capacity | 60 GHz | 0.5 km | 256-QAM |
| LC-MESH-05 | Mesh node relay – balanced | 900 MHz | 5 km | 16-QAM |

## Custom Scenarios

Create a JSON file with scenario definitions:

```json
[
  {
    "case_id": "MY-LINK-01",
    "description": "My custom link",
    "parameters": {
      "frequency_mhz": 5800,
      "tx_power_dbm": 30,
      "tx_antenna_gain_dbi": 23,
      "rx_antenna_gain_dbi": 23,
      "distance_km": 3.0,
      "bandwidth_mhz": 40,
      "modulation": "64-QAM"
    },
    "requirements": [
      {"name": "Min margin", "metric": "link_margin_db", "operator": ">=", "threshold": 3.0, "unit": "dB"}
    ]
  }
]
```

## Project Structure

```
├── main.py                  # CLI entry point
├── src/
│   ├── link_budget.py       # Core calculation engine
│   ├── report.py            # CSV & HTML report generation
│   └── scenarios.py         # Scenario loader & built-in examples
├── tests/
│   └── test_link_budget.py  # Unit tests
├── examples/
│   └── custom_scenarios.json
├── reports/                 # Generated output (gitignored)
└── requirements.txt
```

## How It Works

1. **Input** — define link parameters (frequency, power, gains, losses, distance, modulation)
2. **Calculate** — compute FSPL → EIRP → Rx power → noise floor → SNR → margin → availability
3. **Verify** — evaluate each requirement against computed metrics
4. **Report** — output results to CSV and styled HTML dashboard

## Testing

```bash
pytest tests/ -v
```

## License

MIT
