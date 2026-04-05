#!/usr/bin/env python3
"""
Link Budget Calculation Engine
================================
Computes EIRP, free-space path loss, received power, noise floor, SNR,
and link margin for tactical RF links.

Formulas implemented:
  EIRP (dBm)     = P_tx + G_tx - L_cable_tx
  FSPL (dB)      = 20*log10(d_km) + 20*log10(f_MHz) + 32.44
  Rx Power (dBm) = EIRP + G_rx - FSPL - L_cable_rx - L_misc
  Noise Floor    = k*T*B (dBm) + NF
  SNR (dB)       = Rx_power - Noise_floor
  Margin (dB)    = SNR - SNR_required - Fade_margin

CLI usage:
  python src/link_budget.py --scenario configs/scenario_rural.yaml
  python src/link_budget.py --all
  python src/link_budget.py --all --output results/
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import yaml

# Ensure project root is on sys.path so 'src' package is importable
# when the script is run directly (python src/link_budget.py).
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

# Boltzmann constant in dBW/K/Hz
_BOLTZMANN_DBW = -228.6

# Default pass threshold per SR-007
DEFAULT_PASS_MARGIN_DB = 6.0

# Supported scenario config keys (required)
_REQUIRED_KEYS = [
    "scenario_name",
    "frequency_mhz",
    "distance_km",
    "tx_power_dbm",
    "tx_gain_dbi",
    "rx_gain_dbi",
    "noise_figure_db",
    "bandwidth_mhz",
    "required_snr_db",
]


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

@dataclass
class ScenarioConfig:
    """All input parameters for a single link budget scenario."""
    scenario_name: str
    frequency_mhz: float
    distance_km: float
    tx_power_dbm: float
    tx_gain_dbi: float
    rx_gain_dbi: float
    noise_figure_db: float
    bandwidth_mhz: float
    required_snr_db: float
    description: str = ""
    case_id: str = ""
    environment: str = "rural"
    tx_cable_loss_db: float = 1.0
    rx_cable_loss_db: float = 1.0
    misc_loss_db: float = 2.0
    noise_temp_k: float = 290.0
    required_margin_db: float = DEFAULT_PASS_MARGIN_DB
    fade_margin_db: float = 0.0
    design_notes: str = ""


@dataclass
class LinkBudgetResult:
    """All computed metrics from a link budget calculation."""
    eirp_dbm: float
    fspl_db: float
    total_loss_db: float
    rx_power_dbm: float
    noise_floor_dbm: float
    snr_db: float
    link_margin_db: float
    margin_deficit_db: float       # 0 if passing, positive if failing
    required_snr_db: float
    required_margin_db: float


# ---------------------------------------------------------------------------
# Core calculation functions
# ---------------------------------------------------------------------------

def compute_fspl(frequency_mhz: float, distance_km: float) -> float:
    """
    Free-Space Path Loss in dB.

    FSPL = 20*log10(d_km) + 20*log10(f_MHz) + 32.44

    The constant 32.44 comes from:
      20*log10(4*pi / c) + 20*log10(1e3) + 20*log10(1e6)
    where c = 3e8 m/s, converting km and MHz to SI.
    """
    if distance_km <= 0:
        raise ValueError(f"distance_km must be > 0, got {distance_km}")
    if frequency_mhz <= 0:
        raise ValueError(f"frequency_mhz must be > 0, got {frequency_mhz}")
    return 20.0 * math.log10(distance_km) + 20.0 * math.log10(frequency_mhz) + 32.44


def compute_link_budget(cfg: ScenarioConfig) -> LinkBudgetResult:
    """
    Execute the full link budget calculation pipeline.

    Returns a LinkBudgetResult with all intermediate and final values.
    """
    # Step 1: EIRP
    eirp_dbm = cfg.tx_power_dbm + cfg.tx_gain_dbi - cfg.tx_cable_loss_db

    # Step 2: Free-Space Path Loss
    fspl_db = compute_fspl(cfg.frequency_mhz, cfg.distance_km)

    # Step 3: Total path loss (FSPL + all additional losses except Rx cable)
    total_loss_db = fspl_db + cfg.rx_cable_loss_db + cfg.misc_loss_db

    # Step 4: Received power at Rx antenna terminal
    rx_power_dbm = (
        eirp_dbm
        + cfg.rx_gain_dbi
        - fspl_db
        - cfg.rx_cable_loss_db
        - cfg.misc_loss_db
    )

    # Step 5: Thermal noise floor  N = kTB + NF  (converted to dBm)
    bandwidth_hz = cfg.bandwidth_mhz * 1e6
    noise_floor_dbm = (
        _BOLTZMANN_DBW
        + 10.0 * math.log10(cfg.noise_temp_k)
        + 10.0 * math.log10(bandwidth_hz)
        + cfg.noise_figure_db
        + 30.0  # dBW → dBm
    )

    # Step 6: SNR
    snr_db = rx_power_dbm - noise_floor_dbm

    # Step 7: Link margin = SNR - required SNR - fade margin
    link_margin_db = snr_db - cfg.required_snr_db - cfg.fade_margin_db

    # Step 8: Margin relative to the pass/fail threshold
    margin_deficit_db = max(0.0, cfg.required_margin_db - link_margin_db)

    return LinkBudgetResult(
        eirp_dbm=round(eirp_dbm, 2),
        fspl_db=round(fspl_db, 2),
        total_loss_db=round(total_loss_db, 2),
        rx_power_dbm=round(rx_power_dbm, 2),
        noise_floor_dbm=round(noise_floor_dbm, 2),
        snr_db=round(snr_db, 2),
        link_margin_db=round(link_margin_db, 2),
        margin_deficit_db=round(margin_deficit_db, 2),
        required_snr_db=cfg.required_snr_db,
        required_margin_db=cfg.required_margin_db,
    )


# ---------------------------------------------------------------------------
# Scenario loading
# ---------------------------------------------------------------------------

def _validate_config(data: dict, source: str) -> None:
    """Raise SystemExit with a descriptive message if required keys are missing."""
    missing = [k for k in _REQUIRED_KEYS if k not in data]
    if missing:
        sys.exit(
            f"ERROR: Scenario file '{source}' is missing required field(s): "
            + ", ".join(missing)
        )
    # Range checks
    checks = [
        ("frequency_mhz", data["frequency_mhz"], 30, 100_000),
        ("distance_km", data["distance_km"], 0.1, 500),
    ]
    for name, val, lo, hi in checks:
        if not (lo <= val <= hi):
            sys.exit(
                f"ERROR: Field '{name}' = {val} is out of supported range "
                f"[{lo}, {hi}] in '{source}'."
            )


def load_scenario(path: Path) -> ScenarioConfig:
    """Load and validate a YAML scenario file into a ScenarioConfig."""
    if not path.exists():
        sys.exit(f"ERROR: Scenario file not found: {path}")
    with open(path, "r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    if not isinstance(data, dict):
        sys.exit(f"ERROR: Scenario file '{path}' does not contain a YAML mapping.")
    _validate_config(data, str(path))
    return ScenarioConfig(
        scenario_name=data["scenario_name"],
        description=data.get("description", ""),
        case_id=data.get("case_id", path.stem.upper()),
        environment=data.get("environment", "rural"),
        frequency_mhz=float(data["frequency_mhz"]),
        distance_km=float(data["distance_km"]),
        tx_power_dbm=float(data["tx_power_dbm"]),
        tx_gain_dbi=float(data["tx_gain_dbi"]),
        rx_gain_dbi=float(data["rx_gain_dbi"]),
        tx_cable_loss_db=float(data.get("tx_cable_loss_db", 1.0)),
        rx_cable_loss_db=float(data.get("rx_cable_loss_db", 1.0)),
        misc_loss_db=float(data.get("misc_loss_db", 2.0)),
        noise_figure_db=float(data["noise_figure_db"]),
        noise_temp_k=float(data.get("noise_temp_k", 290.0)),
        bandwidth_mhz=float(data["bandwidth_mhz"]),
        required_snr_db=float(data["required_snr_db"]),
        required_margin_db=float(data.get("required_margin_db", DEFAULT_PASS_MARGIN_DB)),
        fade_margin_db=float(data.get("fade_margin_db", 0.0)),
        design_notes=data.get("design_notes", ""),
    )


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _print_result(cfg: ScenarioConfig, result: LinkBudgetResult, passed: bool) -> None:
    verdict = "PASS" if passed else "FAIL"
    bar = "=" * 60
    print(bar)
    print(f"  {cfg.case_id or cfg.scenario_name}  [{verdict}]")
    print(f"  {cfg.scenario_name}")
    print(bar)
    print(f"  Frequency       : {cfg.frequency_mhz:>10.1f} MHz")
    print(f"  Distance        : {cfg.distance_km:>10.1f} km")
    print(f"  Environment     : {cfg.environment}")
    print()
    print(f"  EIRP            : {result.eirp_dbm:>+10.2f} dBm")
    print(f"  FSPL            : {result.fspl_db:>+10.2f} dB")
    print(f"  Total Loss      : {result.total_loss_db:>+10.2f} dB")
    print(f"  Rx Power        : {result.rx_power_dbm:>+10.2f} dBm")
    print(f"  Noise Floor     : {result.noise_floor_dbm:>+10.2f} dBm")
    print(f"  SNR             : {result.snr_db:>+10.2f} dB")
    print(f"  Link Margin     : {result.link_margin_db:>+10.2f} dB  "
          f"(threshold: {result.required_margin_db:.1f} dB)  [{verdict}]")
    if not passed:
        print(f"  Margin Deficit  : {result.margin_deficit_db:>+10.2f} dB  "
              "(additional margin needed)")
    print()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Tactical Link Budget & Margin Tool",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python src/link_budget.py --scenario configs/scenario_rural.yaml
  python src/link_budget.py --all
  python src/link_budget.py --all --output results/
""",
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--scenario",
        metavar="FILE",
        help="Path to a YAML scenario configuration file",
    )
    group.add_argument(
        "--all",
        action="store_true",
        help="Run all scenarios found in the configs/ directory",
    )
    parser.add_argument(
        "--output",
        metavar="DIR",
        default="results",
        help="Output directory for reports (default: results/)",
    )
    return parser.parse_args()


def main() -> int:
    args = _parse_args()

    # Determine which scenarios to run
    if args.all:
        configs_dir = Path(__file__).parent.parent / "configs"
        yaml_files = sorted(configs_dir.glob("scenario_*.yaml"))
        if not yaml_files:
            print(f"No scenario YAML files found in {configs_dir}", file=sys.stderr)
            return 1
        scenarios = [load_scenario(p) for p in yaml_files]
    else:
        scenarios = [load_scenario(Path(args.scenario))]

    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Run calculations
    results_data = []
    all_cfgs = []
    all_results = []
    all_passed = []

    for cfg in scenarios:
        result = compute_link_budget(cfg)
        passed = result.link_margin_db >= result.required_margin_db
        _print_result(cfg, result, passed)
        all_cfgs.append(cfg)
        all_results.append(result)
        all_passed.append(passed)
        results_data.append({
            "scenario_name": cfg.scenario_name,
            "case_id": cfg.case_id,
            "environment": cfg.environment,
            "frequency_mhz": cfg.frequency_mhz,
            "distance_km": cfg.distance_km,
            "eirp_dbm": result.eirp_dbm,
            "fspl_db": result.fspl_db,
            "total_loss_db": result.total_loss_db,
            "rx_power_dbm": result.rx_power_dbm,
            "noise_floor_dbm": result.noise_floor_dbm,
            "snr_db": result.snr_db,
            "link_margin_db": result.link_margin_db,
            "required_margin_db": result.required_margin_db,
            "margin_deficit_db": result.margin_deficit_db,
            "passed": passed,
        })

    # Generate reports (import here to avoid circular issues at module level)
    from src.margin_analyzer import MarginAnalyzer
    from src.report_generator import ReportGenerator

    analyzer = MarginAnalyzer()
    analyses = [
        analyzer.analyze(cfg, res)
        for cfg, res in zip(all_cfgs, all_results)
    ]

    # Enrich JSON results with recommendations
    for entry, analysis in zip(results_data, analyses):
        entry["recommendations"] = analysis.recommendations

    json_path = output_dir / "link_budget_summary.json"
    with open(json_path, "w", encoding="utf-8") as fh:
        json.dump(results_data, fh, indent=2)
    print(f"JSON summary  : {json_path}")

    html_path = output_dir / "sample_report.html"
    rg = ReportGenerator()
    rg.write_html(analyses, str(html_path))
    print(f"HTML report   : {html_path}")

    overall = all(all_passed)
    print(f"\nOverall verdict: {'PASS' if overall else 'FAIL'} "
          f"({sum(all_passed)}/{len(all_passed)} scenarios passing)")
    return 0 if overall else 2


if __name__ == "__main__":
    raise SystemExit(main())
