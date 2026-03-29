"""
Scenario loader and builder.

Provides helpers to load scenarios from JSON/YAML-like dicts and
includes a set of built-in tactical comms example scenarios.
"""

from __future__ import annotations

from typing import Any, Dict, List

from .link_budget import (
    LinkCase,
    LinkParameters,
    Modulation,
    Requirement,
)

MODULATION_MAP = {
    "BPSK": Modulation.BPSK,
    "QPSK": Modulation.QPSK,
    "16-QAM": Modulation.QAM16,
    "64-QAM": Modulation.QAM64,
    "256-QAM": Modulation.QAM256,
}


def load_case_from_dict(data: Dict[str, Any]) -> LinkCase:
    """Build a LinkCase from a plain dictionary."""
    params = data["parameters"]
    mod_str = params.get("modulation", "QPSK")
    modulation = MODULATION_MAP.get(mod_str, Modulation.QPSK)

    lp = LinkParameters(
        frequency_mhz=params["frequency_mhz"],
        tx_power_dbm=params["tx_power_dbm"],
        tx_antenna_gain_dbi=params["tx_antenna_gain_dbi"],
        rx_antenna_gain_dbi=params["rx_antenna_gain_dbi"],
        distance_km=params["distance_km"],
        bandwidth_mhz=params["bandwidth_mhz"],
        modulation=modulation,
        tx_cable_loss_db=params.get("tx_cable_loss_db", 1.0),
        rx_cable_loss_db=params.get("rx_cable_loss_db", 1.0),
        atmospheric_loss_db=params.get("atmospheric_loss_db", 0.5),
        rain_fade_margin_db=params.get("rain_fade_margin_db", 5.0),
        misc_loss_db=params.get("misc_loss_db", 1.0),
        rx_noise_figure_db=params.get("rx_noise_figure_db", 5.0),
        rx_noise_temp_k=params.get("rx_noise_temp_k", 290.0),
        fade_margin_db=params.get("fade_margin_db", 10.0),
    )

    reqs = []
    for r in data.get("requirements", []):
        reqs.append(Requirement(
            name=r["name"],
            metric=r["metric"],
            operator=r["operator"],
            threshold=r["threshold"],
            unit=r.get("unit", ""),
        ))

    return LinkCase(
        case_id=data.get("case_id", LinkCase.generate_id()),
        description=data.get("description", "Unnamed scenario"),
        parameters=lp,
        requirements=reqs,
    )


def load_cases_from_list(scenarios: List[Dict[str, Any]]) -> List[LinkCase]:
    return [load_case_from_dict(s) for s in scenarios]


# ---------------------------------------------------------------------------
# Built-in example scenarios
# ---------------------------------------------------------------------------
BUILTIN_SCENARIOS: List[Dict[str, Any]] = [
    {
        "case_id": "LC-URBAN-01",
        "description": "Urban backbone – 5 GHz, 3 km, high-throughput Ethernet bridge",
        "parameters": {
            "frequency_mhz": 5800,
            "tx_power_dbm": 30,
            "tx_antenna_gain_dbi": 23,
            "rx_antenna_gain_dbi": 23,
            "distance_km": 3.0,
            "bandwidth_mhz": 40,
            "modulation": "64-QAM",
            "tx_cable_loss_db": 1.5,
            "rx_cable_loss_db": 1.5,
            "atmospheric_loss_db": 0.3,
            "rain_fade_margin_db": 6.0,
            "misc_loss_db": 2.0,
            "rx_noise_figure_db": 4.0,
            "fade_margin_db": 10.0,
        },
        "requirements": [
            {"name": "Minimum link margin", "metric": "link_margin_db", "operator": ">=", "threshold": 3.0, "unit": "dB"},
            {"name": "Minimum throughput", "metric": "throughput_mbps", "operator": ">=", "threshold": 200.0, "unit": "Mbps"},
            {"name": "Minimum availability", "metric": "availability_percent", "operator": ">=", "threshold": 99.99, "unit": "%"},
        ],
    },
    {
        "case_id": "LC-RURAL-02",
        "description": "Rural long-haul – 2.4 GHz, 15 km, QPSK for reliability",
        "parameters": {
            "frequency_mhz": 2400,
            "tx_power_dbm": 27,
            "tx_antenna_gain_dbi": 18,
            "rx_antenna_gain_dbi": 18,
            "distance_km": 15.0,
            "bandwidth_mhz": 20,
            "modulation": "QPSK",
            "tx_cable_loss_db": 1.0,
            "rx_cable_loss_db": 1.0,
            "atmospheric_loss_db": 0.8,
            "rain_fade_margin_db": 4.0,
            "misc_loss_db": 1.5,
            "rx_noise_figure_db": 5.0,
            "fade_margin_db": 12.0,
        },
        "requirements": [
            {"name": "Minimum link margin", "metric": "link_margin_db", "operator": ">=", "threshold": 5.0, "unit": "dB"},
            {"name": "Minimum availability", "metric": "availability_percent", "operator": ">=", "threshold": 99.9, "unit": "%"},
        ],
    },
    {
        "case_id": "LC-TACT-03",
        "description": "Tactical manpack – UHF 400 MHz, 8 km, BPSK for max range",
        "parameters": {
            "frequency_mhz": 400,
            "tx_power_dbm": 37,
            "tx_antenna_gain_dbi": 6,
            "rx_antenna_gain_dbi": 6,
            "distance_km": 8.0,
            "bandwidth_mhz": 1.25,
            "modulation": "BPSK",
            "tx_cable_loss_db": 0.5,
            "rx_cable_loss_db": 0.5,
            "atmospheric_loss_db": 0.2,
            "rain_fade_margin_db": 2.0,
            "misc_loss_db": 1.0,
            "rx_noise_figure_db": 6.0,
            "fade_margin_db": 8.0,
        },
        "requirements": [
            {"name": "Minimum link margin", "metric": "link_margin_db", "operator": ">=", "threshold": 10.0, "unit": "dB"},
            {"name": "Minimum throughput", "metric": "throughput_mbps", "operator": ">=", "threshold": 1.0, "unit": "Mbps"},
        ],
    },
    {
        "case_id": "LC-MMWAVE-04",
        "description": "mmWave short-range – 60 GHz, 0.5 km, 256-QAM high capacity",
        "parameters": {
            "frequency_mhz": 60000,
            "tx_power_dbm": 20,
            "tx_antenna_gain_dbi": 38,
            "rx_antenna_gain_dbi": 38,
            "distance_km": 0.5,
            "bandwidth_mhz": 250,
            "modulation": "256-QAM",
            "tx_cable_loss_db": 2.0,
            "rx_cable_loss_db": 2.0,
            "atmospheric_loss_db": 8.0,
            "rain_fade_margin_db": 15.0,
            "misc_loss_db": 3.0,
            "rx_noise_figure_db": 7.0,
            "fade_margin_db": 5.0,
        },
        "requirements": [
            {"name": "Minimum link margin", "metric": "link_margin_db", "operator": ">=", "threshold": 0.0, "unit": "dB"},
            {"name": "Minimum throughput", "metric": "throughput_mbps", "operator": ">=", "threshold": 1000.0, "unit": "Mbps"},
            {"name": "Minimum availability", "metric": "availability_percent", "operator": ">=", "threshold": 99.0, "unit": "%"},
        ],
    },
    {
        "case_id": "LC-MESH-05",
        "description": "Mesh node relay – 900 MHz, 5 km, 16-QAM balanced",
        "parameters": {
            "frequency_mhz": 900,
            "tx_power_dbm": 30,
            "tx_antenna_gain_dbi": 10,
            "rx_antenna_gain_dbi": 10,
            "distance_km": 5.0,
            "bandwidth_mhz": 10,
            "modulation": "16-QAM",
            "tx_cable_loss_db": 0.8,
            "rx_cable_loss_db": 0.8,
            "atmospheric_loss_db": 0.3,
            "rain_fade_margin_db": 3.0,
            "misc_loss_db": 1.0,
            "rx_noise_figure_db": 5.0,
            "fade_margin_db": 10.0,
        },
        "requirements": [
            {"name": "Minimum link margin", "metric": "link_margin_db", "operator": ">=", "threshold": 5.0, "unit": "dB"},
            {"name": "Minimum throughput", "metric": "throughput_mbps", "operator": ">=", "threshold": 30.0, "unit": "Mbps"},
            {"name": "Minimum availability", "metric": "availability_percent", "operator": ">=", "threshold": 99.9, "unit": "%"},
        ],
    },
]
