"""Unit tests for Chunk 3: Simulated network environment and behavioral scenarios."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from config import DEVICE_LIST, RISK_LEVELS, THREAT_TYPES
from environment.network_simulator import NetworkSimulator, VALID_DEVICE_STATUSES
from environment.scenarios import (
    SCENARIO_SPECS,
    get_scenario_documentation,
    sample_scenario_features,
)


def test_simulator_initializes_all_five_devices() -> None:
    sim = NetworkSimulator()
    assert not sim.is_running
    assert tuple(sim.devices.keys()) == DEVICE_LIST
    assert len(sim.devices) == 5
    for dev in sim.devices.values():
        assert dev.status == "normal"
        assert dev.active_alerts == 0


def test_simulator_start_stop_and_state_transition() -> None:
    sim = NetworkSimulator()
    status = sim.start()
    assert status["is_running"] is True
    assert status["started_at"] is not None

    result = sim.apply_simulated_state_change(
        device_id="PC-04",
        new_status="isolated",
        reason="Simulated test isolation",
        approved_by="supervisor_test",
    )
    assert result["previous_status"] == "normal"
    assert result["new_status"] == "isolated"
    assert sim.get_device("PC-04").status == "isolated"
    assert len(sim.get_device("PC-04").history) == 1

    sim.reset()
    assert sim.get_device("PC-04").status == "normal"
    assert sim.get_device("PC-04").history == []

    stopped = sim.stop()
    assert stopped["is_running"] is False


def test_simulator_rejects_invalid_device_and_status() -> None:
    sim = NetworkSimulator()
    with pytest.raises(KeyError):
        sim.get_device("UNKNOWN-99")
    with pytest.raises(ValueError):
        sim.apply_simulated_state_change("PC-01", "destroy_host", "Invalid action")
    assert "isolated" in VALID_DEVICE_STATUSES


def test_simulator_state_persistence_roundtrip(tmp_path: Path) -> None:
    state_file = tmp_path / "sim_state.json"
    sim1 = NetworkSimulator(state_path=state_file)
    sim1.start()
    sim1.record_event_on_device("SRV-01", is_suspicious=True)
    sim1.apply_simulated_state_change("SRV-01", "flagged", "Suspicious access alert")
    sim1.save_state()

    sim2 = NetworkSimulator(state_path=state_file)
    loaded = sim2.load_state()
    assert loaded is True
    assert sim2.is_running is True
    assert sim2.total_events_processed == 1
    assert sim2.get_device("SRV-01").status == "flagged"
    assert sim2.get_device("SRV-01").active_alerts == 1


def test_all_six_scenarios_defined_and_documented() -> None:
    assert set(SCENARIO_SPECS.keys()) == set(THREAT_TYPES)
    docs = get_scenario_documentation()
    assert len(docs) == 6
    total_weight = sum(d["default_weight"] for d in docs)
    assert pytest.approx(total_weight, abs=1e-6) == 1.0


def test_scenario_sampling_validity_and_reproducibility() -> None:
    rng1 = np.random.default_rng(42)
    rng2 = np.random.default_rng(42)

    for threat in THREAT_TYPES:
        for device in DEVICE_LIST:
            e1 = sample_scenario_features(threat, device, rng1)
            e2 = sample_scenario_features(threat, device, rng2)
            assert e1 == e2  # Exact reproducibility with fixed seed

            assert e1["device_id"] == device
            assert e1["threat_type"] == threat
            assert e1["risk_level"] in RISK_LEVELS
            assert 0 <= e1["hour_of_day"] <= 23
            assert e1["unusual_access"] in (0, 1)
            assert e1["failed_logins"] >= 0
            assert e1["requests_per_minute"] > 0
            assert e1["data_transfer_mb"] > 0
            assert e1["connection_frequency"] > 0
            assert e1["event_duration"] > 0

            if threat == "normal":
                assert e1["label"] == 0
                assert e1["risk_level"] == "low"
            else:
                assert e1["label"] == 1
                assert e1["risk_level"] in {"medium", "high", "critical"}
