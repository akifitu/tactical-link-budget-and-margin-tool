"""Tests for link budget calculation engine."""

import math
import pytest

from src.link_budget import (
    LinkCase,
    LinkParameters,
    LinkResult,
    Modulation,
    Requirement,
    compute_link_budget,
    evaluate_requirements,
    fspl,
    run_case,
)


class TestFSPL:
    def test_known_value(self):
        # FSPL at 1 GHz, 1 km = 32.44 + 20*log10(1) + 20*log10(1000) = 92.44 dB
        result = fspl(1000, 1.0)
        assert abs(result - 92.44) < 0.01

    def test_doubles_distance(self):
        # Doubling distance adds ~6.02 dB
        loss_1 = fspl(5800, 1.0)
        loss_2 = fspl(5800, 2.0)
        assert abs((loss_2 - loss_1) - 6.02) < 0.05

    def test_doubles_frequency(self):
        # Doubling frequency adds ~6.02 dB
        loss_1 = fspl(1000, 5.0)
        loss_2 = fspl(2000, 5.0)
        assert abs((loss_2 - loss_1) - 6.02) < 0.05


class TestComputeLinkBudget:
    @pytest.fixture
    def basic_params(self):
        return LinkParameters(
            frequency_mhz=5800,
            tx_power_dbm=30,
            tx_antenna_gain_dbi=23,
            rx_antenna_gain_dbi=23,
            distance_km=3.0,
            bandwidth_mhz=40,
            modulation=Modulation.QAM64,
        )

    def test_returns_link_result(self, basic_params):
        result = compute_link_budget(basic_params)
        assert isinstance(result, LinkResult)

    def test_positive_eirp(self, basic_params):
        result = compute_link_budget(basic_params)
        assert result.eirp_dbm > 0

    def test_rx_power_less_than_eirp(self, basic_params):
        result = compute_link_budget(basic_params)
        assert result.rx_power_dbm < result.eirp_dbm

    def test_shorter_distance_better_margin(self, basic_params):
        result_far = compute_link_budget(basic_params)
        basic_params.distance_km = 1.0
        result_near = compute_link_budget(basic_params)
        assert result_near.link_margin_db > result_far.link_margin_db

    def test_higher_power_better_margin(self, basic_params):
        result_low = compute_link_budget(basic_params)
        basic_params.tx_power_dbm = 40
        result_high = compute_link_budget(basic_params)
        assert result_high.link_margin_db > result_low.link_margin_db

    def test_throughput_matches_modulation(self, basic_params):
        result = compute_link_budget(basic_params)
        # 64-QAM = 6 b/s/Hz * 40 MHz = 240 Mbps
        assert result.throughput_mbps == 240.0

    def test_availability_positive_margin(self, basic_params):
        basic_params.distance_km = 0.1  # very short -> huge margin
        result = compute_link_budget(basic_params)
        assert result.availability_percent > 99.0

    def test_availability_negative_margin(self):
        # Create impossible link: extreme distance
        params = LinkParameters(
            frequency_mhz=60000,
            tx_power_dbm=0,
            tx_antenna_gain_dbi=0,
            rx_antenna_gain_dbi=0,
            distance_km=100.0,
            bandwidth_mhz=250,
            modulation=Modulation.QAM256,
            fade_margin_db=50.0,
        )
        result = compute_link_budget(params)
        assert result.availability_percent == 0.0


class TestRequirements:
    def test_pass(self):
        result = LinkResult(
            fspl_db=100, total_path_loss_db=110, eirp_dbm=50,
            rx_power_dbm=-60, noise_floor_dbm=-90, snr_db=30,
            required_ebno_db=10.5, link_margin_db=10.0,
            throughput_mbps=100, availability_percent=99.99,
        )
        reqs = [Requirement("Min margin", "link_margin_db", ">=", 5.0, "dB")]
        verdicts = evaluate_requirements(result, reqs)
        assert verdicts[0].passed is True

    def test_fail(self):
        result = LinkResult(
            fspl_db=100, total_path_loss_db=110, eirp_dbm=50,
            rx_power_dbm=-60, noise_floor_dbm=-90, snr_db=30,
            required_ebno_db=10.5, link_margin_db=2.0,
            throughput_mbps=100, availability_percent=99.99,
        )
        reqs = [Requirement("Min margin", "link_margin_db", ">=", 5.0, "dB")]
        verdicts = evaluate_requirements(result, reqs)
        assert verdicts[0].passed is False

    def test_multiple_requirements(self):
        result = LinkResult(
            fspl_db=100, total_path_loss_db=110, eirp_dbm=50,
            rx_power_dbm=-60, noise_floor_dbm=-90, snr_db=30,
            required_ebno_db=10.5, link_margin_db=10.0,
            throughput_mbps=50, availability_percent=99.99,
        )
        reqs = [
            Requirement("Min margin", "link_margin_db", ">=", 5.0, "dB"),
            Requirement("Min throughput", "throughput_mbps", ">=", 100.0, "Mbps"),
        ]
        verdicts = evaluate_requirements(result, reqs)
        assert verdicts[0].passed is True
        assert verdicts[1].passed is False


class TestLinkCase:
    def test_run_case(self):
        params = LinkParameters(
            frequency_mhz=2400, tx_power_dbm=27, tx_antenna_gain_dbi=18,
            rx_antenna_gain_dbi=18, distance_km=5.0, bandwidth_mhz=20,
            modulation=Modulation.QPSK,
        )
        reqs = [Requirement("Min margin", "link_margin_db", ">=", 0.0)]
        case = LinkCase(
            case_id="TEST-01", description="Test case",
            parameters=params, requirements=reqs,
        )
        run_case(case)
        assert case.result is not None
        assert len(case.verdicts) == 1

    def test_generate_id(self):
        id1 = LinkCase.generate_id()
        id2 = LinkCase.generate_id()
        assert id1 != id2
        assert id1.startswith("LC-")
