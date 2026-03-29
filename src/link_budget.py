"""
Link Budget Calculation Engine

Computes free-space path loss, received power, link margin,
estimated throughput, and availability for tactical radio / Ethernet
backbone links.  Each scenario is wrapped in a LinkCase with a unique
case ID so results can be traced back to inputs.
"""

from __future__ import annotations

import math
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
SPEED_OF_LIGHT = 3e8  # m/s
BOLTZMANN_DB = -228.6  # dBW/K/Hz


# ---------------------------------------------------------------------------
# Modulation table  (modulation -> spectral efficiency b/s/Hz)
# ---------------------------------------------------------------------------
class Modulation(Enum):
    BPSK = "BPSK"
    QPSK = "QPSK"
    QAM16 = "16-QAM"
    QAM64 = "64-QAM"
    QAM256 = "256-QAM"


SPECTRAL_EFFICIENCY = {
    Modulation.BPSK: 1.0,
    Modulation.QPSK: 2.0,
    Modulation.QAM16: 4.0,
    Modulation.QAM64: 6.0,
    Modulation.QAM256: 8.0,
}

# Minimum required Eb/No (dB) for BER ≤ 1e-6 (approximate)
MIN_EBNO = {
    Modulation.BPSK: 10.5,
    Modulation.QPSK: 10.5,
    Modulation.QAM16: 14.5,
    Modulation.QAM64: 18.5,
    Modulation.QAM256: 22.5,
}


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------
@dataclass
class LinkParameters:
    """Input parameters for a single link budget calculation."""

    frequency_mhz: float          # Carrier frequency in MHz
    tx_power_dbm: float           # Transmitter power in dBm
    tx_antenna_gain_dbi: float    # Tx antenna gain in dBi
    rx_antenna_gain_dbi: float    # Rx antenna gain in dBi
    distance_km: float            # Path distance in km
    bandwidth_mhz: float          # Channel bandwidth in MHz
    modulation: Modulation        # Modulation scheme

    # Losses (all positive dB values)
    tx_cable_loss_db: float = 1.0
    rx_cable_loss_db: float = 1.0
    atmospheric_loss_db: float = 0.5
    rain_fade_margin_db: float = 5.0
    misc_loss_db: float = 1.0

    # Receiver
    rx_noise_figure_db: float = 5.0
    rx_noise_temp_k: float = 290.0

    # Environment
    fade_margin_db: float = 10.0  # Additional fade margin required


@dataclass
class Requirement:
    """A pass/fail requirement against the link results."""

    name: str
    metric: str           # attribute name on LinkResult
    operator: str         # ">=", "<=", ">", "<", "=="
    threshold: float
    unit: str = ""


@dataclass
class LinkResult:
    """Output of a link budget calculation."""

    fspl_db: float
    total_path_loss_db: float
    eirp_dbm: float
    rx_power_dbm: float
    noise_floor_dbm: float
    snr_db: float
    required_ebno_db: float
    link_margin_db: float
    throughput_mbps: float
    availability_percent: float

    def get_metric(self, name: str) -> float:
        return getattr(self, name)


@dataclass
class RequirementVerdict:
    requirement: Requirement
    actual: float
    passed: bool


@dataclass
class LinkCase:
    """A named scenario bundling parameters, requirements, and results."""

    case_id: str
    description: str
    parameters: LinkParameters
    requirements: List[Requirement] = field(default_factory=list)
    result: Optional[LinkResult] = None
    verdicts: List[RequirementVerdict] = field(default_factory=list)

    @staticmethod
    def generate_id(prefix: str = "LC") -> str:
        return f"{prefix}-{uuid.uuid4().hex[:8].upper()}"


# ---------------------------------------------------------------------------
# Core calculations
# ---------------------------------------------------------------------------
def fspl(frequency_mhz: float, distance_km: float) -> float:
    """Free-Space Path Loss in dB."""
    return 20 * math.log10(distance_km) + 20 * math.log10(frequency_mhz) + 32.44


def compute_link_budget(params: LinkParameters) -> LinkResult:
    """Run a full link budget calculation and return results."""

    # FSPL
    fspl_db = fspl(params.frequency_mhz, params.distance_km)

    # Total losses
    total_losses = (
        params.tx_cable_loss_db
        + params.rx_cable_loss_db
        + params.atmospheric_loss_db
        + params.rain_fade_margin_db
        + params.misc_loss_db
    )
    total_path_loss_db = fspl_db + total_losses

    # EIRP
    eirp_dbm = (
        params.tx_power_dbm
        + params.tx_antenna_gain_dbi
        - params.tx_cable_loss_db
    )

    # Received power
    rx_power_dbm = (
        eirp_dbm
        + params.rx_antenna_gain_dbi
        - fspl_db
        - params.rx_cable_loss_db
        - params.atmospheric_loss_db
        - params.rain_fade_margin_db
        - params.misc_loss_db
    )

    # Noise floor  (kTB)
    bandwidth_hz = params.bandwidth_mhz * 1e6
    noise_floor_dbm = (
        BOLTZMANN_DB
        + 10 * math.log10(params.rx_noise_temp_k)
        + 10 * math.log10(bandwidth_hz)
        + params.rx_noise_figure_db
        + 30  # convert dBW -> dBm
    )

    # SNR
    snr_db = rx_power_dbm - noise_floor_dbm

    # Required Eb/No
    modulation = params.modulation
    required_ebno = MIN_EBNO[modulation]

    # Link margin = SNR - required Eb/No - fade margin
    link_margin_db = snr_db - required_ebno - params.fade_margin_db

    # Throughput estimate
    spectral_eff = SPECTRAL_EFFICIENCY[modulation]
    throughput_mbps = spectral_eff * params.bandwidth_mhz

    # Availability estimate (simplified Vigants-Barnett)
    # P_outage ≈ 10^(-margin/10) for Rayleigh fading approximation
    if link_margin_db > 0:
        outage_fraction = 10 ** (-link_margin_db / 10)
        availability_percent = (1 - outage_fraction) * 100
    else:
        availability_percent = 0.0

    return LinkResult(
        fspl_db=round(fspl_db, 2),
        total_path_loss_db=round(total_path_loss_db, 2),
        eirp_dbm=round(eirp_dbm, 2),
        rx_power_dbm=round(rx_power_dbm, 2),
        noise_floor_dbm=round(noise_floor_dbm, 2),
        snr_db=round(snr_db, 2),
        required_ebno_db=round(required_ebno, 2),
        link_margin_db=round(link_margin_db, 2),
        throughput_mbps=round(throughput_mbps, 2),
        availability_percent=round(availability_percent, 6),
    )


# ---------------------------------------------------------------------------
# Requirement evaluation
# ---------------------------------------------------------------------------
_OPS = {
    ">=": lambda a, b: a >= b,
    "<=": lambda a, b: a <= b,
    ">":  lambda a, b: a > b,
    "<":  lambda a, b: a < b,
    "==": lambda a, b: a == b,
}


def evaluate_requirements(
    result: LinkResult,
    requirements: List[Requirement],
) -> List[RequirementVerdict]:
    verdicts = []
    for req in requirements:
        actual = result.get_metric(req.metric)
        op_fn = _OPS[req.operator]
        passed = op_fn(actual, req.threshold)
        verdicts.append(RequirementVerdict(requirement=req, actual=actual, passed=passed))
    return verdicts


def run_case(case: LinkCase) -> LinkCase:
    """Execute a link case: compute budget + evaluate requirements."""
    case.result = compute_link_budget(case.parameters)
    case.verdicts = evaluate_requirements(case.result, case.requirements)
    return case
