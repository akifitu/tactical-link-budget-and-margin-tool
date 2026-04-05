"""
Predefined Tactical Scenarios
================================
Provides three canonical tactical link scenarios as ScenarioConfig objects.
These are the same parameters encoded in configs/scenario_*.yaml but are
available programmatically for tests and the legacy main.py interface.

The three scenarios:
  - Urban     : 2 km, 2.4 GHz, cluttered urban environment
  - Rural     : 15 km, 900 MHz, open terrain
  - Mountainous: 8 km, 400 MHz, terrain-shielded with knife-edge diffraction
"""

from __future__ import annotations

import os
import sys

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from src.link_budget import ScenarioConfig  # noqa: E402


SCENARIO_URBAN = ScenarioConfig(
    scenario_name="Urban Tactical Backbone",
    description=(
        "2 km tactical link in a dense urban environment between a company "
        "command post and a forward observation post. Rooftop-mounted 12 dBi "
        "Yagi antennas mitigate building clutter."
    ),
    case_id="URBAN-01",
    environment="urban",
    frequency_mhz=2400.0,
    distance_km=2.0,
    tx_power_dbm=30.0,
    tx_gain_dbi=12.0,
    rx_gain_dbi=12.0,
    tx_cable_loss_db=1.5,
    rx_cable_loss_db=1.5,
    misc_loss_db=3.0,
    noise_figure_db=5.0,
    noise_temp_k=290.0,
    bandwidth_mhz=20.0,
    required_snr_db=13.0,
    required_margin_db=6.0,
    fade_margin_db=8.0,
    design_notes=(
        "Urban multipath is the primary margin consumer. Consider raising "
        "antenna height or deploying a midpoint relay if margin is insufficient."
    ),
)

SCENARIO_RURAL = ScenarioConfig(
    scenario_name="Rural Long-Haul Battalion Link",
    description=(
        "15 km long-range tactical link across open agricultural terrain "
        "between a battalion TOC and a forward company position. 900 MHz "
        "provides extended range with modest antenna gain."
    ),
    case_id="RURAL-02",
    environment="rural",
    frequency_mhz=900.0,
    distance_km=15.0,
    tx_power_dbm=37.0,
    tx_gain_dbi=10.0,
    rx_gain_dbi=10.0,
    tx_cable_loss_db=1.0,
    rx_cable_loss_db=1.0,
    misc_loss_db=2.0,
    noise_figure_db=6.0,
    noise_temp_k=290.0,
    bandwidth_mhz=1.25,
    required_snr_db=10.5,
    required_margin_db=6.0,
    fade_margin_db=5.0,
    design_notes=(
        "Raising mast height from 9 m to 15 m typically recovers 3-6 dB. "
        "A directional Yagi adds 3 dBi over a collinear vertical."
    ),
)

SCENARIO_MOUNTAINOUS = ScenarioConfig(
    scenario_name="Mountainous Infantry Platoon Link",
    description=(
        "8 km tactical link between two infantry units operating on opposite "
        "sides of a mountainous ridge. 12 dB knife-edge diffraction loss is "
        "applied. UHF 400 MHz selected for terrain diffraction advantage."
    ),
    case_id="MOUNT-03",
    environment="mountainous",
    frequency_mhz=400.0,
    distance_km=8.0,
    tx_power_dbm=37.0,
    tx_gain_dbi=3.0,
    rx_gain_dbi=3.0,
    tx_cable_loss_db=0.5,
    rx_cable_loss_db=0.5,
    misc_loss_db=12.0,
    noise_figure_db=7.0,
    noise_temp_k=290.0,
    bandwidth_mhz=0.025,
    required_snr_db=10.5,
    required_margin_db=6.0,
    fade_margin_db=6.0,
    design_notes=(
        "Positioning antennas on the ridge crest eliminates the 12 dB "
        "diffraction loss entirely. A ridge-crest relay is the most "
        "effective mitigation for a failing mountainous link."
    ),
)

# Ordered list of all built-in scenarios
ALL_SCENARIOS = [SCENARIO_URBAN, SCENARIO_RURAL, SCENARIO_MOUNTAINOUS]
