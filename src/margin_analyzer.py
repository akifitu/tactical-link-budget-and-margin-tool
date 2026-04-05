"""
Margin Analyzer
================
Evaluates link budget results against design thresholds, produces
pass/fail verdicts, and generates tiered design recommendations per SUB-005.

Recommendation tiers (per SR-008 / SUB-005):
  Deficit 0 < d <= 3 dB  -> category (a): gain/loss adjustments
  Deficit 3 < d <= 10 dB -> category (a) + (b): distance/power changes
  Deficit > 10 dB        -> (a) + (b) + (c): architecture/frequency changes
"""

from __future__ import annotations

import math
import os
import sys
from dataclasses import dataclass, field
from typing import List

# Ensure project root is on sys.path so 'src' is importable regardless of cwd
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from src.link_budget import ScenarioConfig, LinkBudgetResult  # noqa: E402


@dataclass
class AnalysisResult:
    """Complete analysis output for a single scenario."""
    scenario: ScenarioConfig
    budget: LinkBudgetResult
    passed: bool
    verdict: str                       # "PASS" or "FAIL"
    margin_deficit_db: float           # 0.0 when passing
    recommendations: List[str] = field(default_factory=list)
    summary: str = ""


class MarginAnalyzer:
    """
    Evaluates a LinkBudgetResult against the scenario threshold and
    generates ranked design recommendations for failing links.
    """

    def analyze(
        self,
        cfg: ScenarioConfig,
        result: LinkBudgetResult,
    ) -> AnalysisResult:
        """
        Assess the link and return a full AnalysisResult.

        The pass criterion (SR-007) is:
            link_margin_db >= required_margin_db
        """
        passed = result.link_margin_db >= result.required_margin_db
        deficit = result.margin_deficit_db  # already clamped to >= 0 in engine

        recommendations: List[str] = []
        if not passed:
            recommendations = self._generate_recommendations(cfg, result, deficit)

        summary = self._build_summary(cfg, result, passed, deficit)

        return AnalysisResult(
            scenario=cfg,
            budget=result,
            passed=passed,
            verdict="PASS" if passed else "FAIL",
            margin_deficit_db=deficit,
            recommendations=recommendations,
            summary=summary,
        )

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _generate_recommendations(
        self,
        cfg: ScenarioConfig,
        result: LinkBudgetResult,
        deficit: float,
    ) -> List[str]:
        """
        Build a tiered, ordered list of design recommendations.

        Category (a) -- gain/loss adjustments (always included for FAIL)
        Category (b) -- distance/power changes (deficit > 3 dB)
        Category (c) -- architecture/frequency changes (deficit > 10 dB)
        """
        recs: List[str] = []

        # Category (a): Gain and loss adjustments (always present for FAIL)

        gain_needed = max(3, math.ceil(deficit / 2) if deficit <= 6 else math.ceil(deficit / 4))
        recs.append(
            f"[a] Increase Rx antenna gain by +{gain_needed} dBi "
            f"(e.g., replace whip with directional Yagi). "
            f"This alone recovers {gain_needed} dB of the {deficit:.1f} dB deficit."
        )

        combined_cable_loss = cfg.tx_cable_loss_db + cfg.rx_cable_loss_db
        if combined_cable_loss > 1.5:
            savings = round(combined_cable_loss - 1.0, 1)
            recs.append(
                f"[a] Reduce cable/connector losses: upgrade to LMR-600 "
                f"or shorten feedline runs. Potential saving: up to {savings:.1f} dB."
            )
        else:
            recs.append(
                "[a] Verify all connectors are weatherproofed and torqued "
                "to spec -- field-degraded connectors add 0.5-2 dB per joint."
            )

        if cfg.misc_loss_db > 3.0:
            recs.append(
                f"[a] Review miscellaneous loss budget ({cfg.misc_loss_db:.1f} dB): "
                "antenna obstruction or building clutter may be reducible by "
                "repositioning the antenna to a higher, more exposed location."
            )

        # Category (b): Distance and power changes (deficit > 3 dB)
        if deficit > 3.0:
            max_power_increase = 10.0
            power_rec = min(round(deficit / 2, 0), max_power_increase)
            recs.append(
                f"[b] Increase transmitter power by +{power_rec:.0f} dB "
                f"(subject to EMCON policy and radio hardware limits). "
                f"This partially covers the {deficit:.1f} dB deficit."
            )

            new_dist = cfg.distance_km * (10 ** (-deficit / 40))
            recs.append(
                f"[b] Reposition units to reduce link distance. "
                f"A distance of {new_dist:.1f} km (vs current {cfg.distance_km:.1f} km) "
                f"would recover the full {deficit:.1f} dB deficit via reduced path loss."
            )

            if cfg.environment in ("mountainous", "urban"):
                recs.append(
                    "[b] Raise antenna height: placing the antenna at an elevated "
                    "position (ridgeline, rooftop, or mast) can reduce terrain "
                    "diffraction and clutter losses by 6-15 dB in obstructed environments."
                )

        # Category (c): Architecture / frequency changes (deficit > 10 dB)
        if deficit > 10.0:
            half_dist = cfg.distance_km / 2
            relay_gain = round(20 * math.log10(2), 1)
            recs.append(
                f"[c] Deploy a relay node at the midpoint "
                f"({half_dist:.1f} km). Splitting the path into two "
                f"{half_dist:.1f} km hops recovers ~{relay_gain} dB "
                "(6 dB per halving of distance)."
            )

            if cfg.frequency_mhz > 1000:
                recs.append(
                    f"[c] Consider switching to a lower frequency band "
                    f"(e.g., UHF 400 MHz or VHF 150 MHz): lower frequencies "
                    "experience less path loss and diffract better around terrain. "
                    "Note: lower frequency requires physically larger antennas."
                )
            else:
                recs.append(
                    "[c] Re-evaluate the link architecture: this path may require "
                    "a mesh relay network or satellite backup circuit rather than "
                    "a single direct tactical link."
                )

        return recs

    def _build_summary(
        self,
        cfg: ScenarioConfig,
        result: LinkBudgetResult,
        passed: bool,
        deficit: float,
    ) -> str:
        if passed:
            excess = result.link_margin_db - result.required_margin_db
            return (
                f"Link PASSES with {result.link_margin_db:.1f} dB margin "
                f"({excess:.1f} dB above the {result.required_margin_db:.1f} dB threshold). "
                f"Rx power: {result.rx_power_dbm:.1f} dBm, SNR: {result.snr_db:.1f} dB."
            )
        return (
            f"Link FAILS: margin is {result.link_margin_db:.1f} dB, "
            f"which is {deficit:.1f} dB below the required "
            f"{result.required_margin_db:.1f} dB threshold. "
            f"Rx power: {result.rx_power_dbm:.1f} dBm, SNR: {result.snr_db:.1f} dB. "
            f"See recommendations."
        )
