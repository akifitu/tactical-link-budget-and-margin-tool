#!/usr/bin/env python3
"""
Tactical Link Budget & Margin Tool
===================================
CLI entry-point that loads built-in (or user-supplied JSON) scenarios,
runs link-budget calculations, evaluates pass/fail requirements, and
writes CSV + HTML reports.

Usage
-----
    python main.py                         # run built-in scenarios
    python main.py -i scenarios.json       # run custom scenarios from JSON
    python main.py -o reports/my_report    # set output prefix
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from src.link_budget import run_case
from src.report import write_csv, write_html
from src.scenarios import BUILTIN_SCENARIOS, load_cases_from_list


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Tactical Link Budget & Margin Analysis Tool",
    )
    parser.add_argument(
        "-i", "--input",
        type=str,
        default=None,
        help="Path to a JSON file with scenario definitions (default: built-in scenarios)",
    )
    parser.add_argument(
        "-o", "--output",
        type=str,
        default="reports/link_budget_report",
        help="Output file prefix (default: reports/link_budget_report)",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    # Load scenarios
    if args.input:
        path = Path(args.input)
        if not path.exists():
            print(f"Error: file not found: {path}", file=sys.stderr)
            return 1
        with open(path, "r", encoding="utf-8") as f:
            raw = json.load(f)
        scenarios = raw if isinstance(raw, list) else raw.get("scenarios", [raw])
    else:
        scenarios = BUILTIN_SCENARIOS

    cases = load_cases_from_list(scenarios)

    # Run calculations
    for case in cases:
        run_case(case)
        status = "PASS" if all(v.passed for v in case.verdicts) else "FAIL"
        print(f"[{status}] {case.case_id}: {case.description}")
        print(f"       Margin = {case.result.link_margin_db:+.2f} dB | "
              f"Throughput = {case.result.throughput_mbps:.1f} Mbps | "
              f"Availability = {case.result.availability_percent:.4f}%")
        for v in case.verdicts:
            tag = "PASS" if v.passed else "FAIL"
            print(f"       [{tag}] {v.requirement.name}: "
                  f"{v.actual:.2f} {v.requirement.operator} {v.requirement.threshold} {v.requirement.unit}")
        print()

    # Generate reports
    csv_path = args.output + ".csv"
    html_path = args.output + ".html"
    write_csv(cases, csv_path)
    write_html(cases, html_path)
    print(f"Reports written to:\n  CSV:  {csv_path}\n  HTML: {html_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
