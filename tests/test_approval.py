"""Unit tests for Chunks 15-17: Action recommender, approval gateway & simulated execution."""

from __future__ import annotations

from pathlib import Path

import pytest

from defense.action_recommender import recommend_action, recommend_from_prediction
from defense.approval_gateway import ApprovalGateway, UnauthorizedActionError
from defense.simulated_actions import SimulatedDefenseExecutor
from environment.network_simulator import NetworkSimulator
from monitoring.audit_logger import AuditLogger


def test_action_recommender_policy_and_low_confidence_fallback() -> None:
    normal_rec = recommend_action("normal", "low", "PC-01", confidence=0.98)
    assert normal_rec.recommended_action == "no_action"
    assert normal_rec.requires_approval is False

    crit_rec = recommend_action("unusual_traffic", "critical", "PC-04", confidence=0.92)
    assert crit_rec.recommended_action == "isolate_device"
    assert crit_rec.requires_approval is True

    med_rec = recommend_action("login_anomaly", "medium", "PC-02", confidence=0.85)
    assert med_rec.recommended_action == "increase_monitoring"
    assert med_rec.requires_approval is True

    # Low confidence must automatically fall back to human investigation
    low_conf = recommend_from_prediction(
        {
            "predicted_threat": "unusual_traffic",
            "predicted_risk": "critical",
            "predicted_device": "SRV-01",
            "overall_confidence": 0.42,
        }
    )
    assert low_conf.recommended_action == "request_investigation"
    assert low_conf.requires_approval is True


def test_pending_and_rejected_actions_are_never_executed(tmp_path: Path) -> None:
    logger = AuditLogger(log_path=tmp_path / "audit.jsonl")
    gateway = ApprovalGateway(audit_logger=logger, queue_path=tmp_path / "queue.jsonl")
    sim = NetworkSimulator(state_path=tmp_path / "sim.json")
    sim.start()
    executor = SimulatedDefenseExecutor(sim, gateway, logger)

    req = gateway.submit_proposal(
        message_id="MSG-1",
        event_id="EVT-1",
        target_device="PC-04",
        proposed_action="isolate_device",
        predicted_threat="unusual_traffic",
        predicted_risk="high",
        confidence=0.95,
        rationale="High-risk traffic spike.",
    )
    assert req.approval_status == "pending"

    # Pending action MUST be blocked from execution
    with pytest.raises(UnauthorizedActionError):
        executor.execute_approved_action(req.action_id)
    assert sim.get_device("PC-04").status == "normal"

    # Requesting review keeps it unexecuted
    gateway.request_review(req.action_id, reviewer="supervisor_1", notes="Checking logs")
    with pytest.raises(UnauthorizedActionError):
        executor.execute_approved_action(req.action_id)
    assert sim.get_device("PC-04").status == "normal"

    # Rejecting permanently blocks execution
    gateway.reject(req.action_id, reviewer="supervisor_1", notes="False alarm")
    assert gateway.get_request(req.action_id).approval_status == "rejected"
    with pytest.raises(UnauthorizedActionError):
        executor.execute_approved_action(req.action_id)
    assert sim.get_device("PC-04").status == "normal"


def test_unauthorized_commands_and_external_targets_are_rejected(tmp_path: Path) -> None:
    logger = AuditLogger(log_path=tmp_path / "audit.jsonl")
    gateway = ApprovalGateway(audit_logger=logger, queue_path=tmp_path / "queue.jsonl")

    # Arbitrary shell/firewall command must be rejected and logged
    with pytest.raises(UnauthorizedActionError):
        gateway.submit_proposal(
            message_id="MSG-BAD1",
            event_id="EVT-BAD1",
            target_device="PC-01",
            proposed_action="run_firewall_iptables",
            predicted_threat="unusual_traffic",
            predicted_risk="critical",
            confidence=0.99,
        )

    # Unknown / external IP target must be rejected and logged
    with pytest.raises(UnauthorizedActionError):
        gateway.submit_proposal(
            message_id="MSG-BAD2",
            event_id="EVT-BAD2",
            target_device="192.168.1.50",
            proposed_action="isolate_device",
            predicted_threat="unusual_traffic",
            predicted_risk="critical",
            confidence=0.99,
        )

    invalid_logs = logger.read_all_records(record_type="invalid_action_request")
    assert len(invalid_logs) == 2


def test_approved_action_executes_only_in_simulation_and_prevents_double_run(tmp_path: Path) -> None:
    logger = AuditLogger(log_path=tmp_path / "audit.jsonl")
    gateway = ApprovalGateway(audit_logger=logger, queue_path=tmp_path / "queue.jsonl")
    sim = NetworkSimulator(state_path=tmp_path / "sim.json")
    sim.start()
    executor = SimulatedDefenseExecutor(sim, gateway, logger)

    req = gateway.submit_proposal(
        message_id="MSG-OK1",
        event_id="EVT-OK1",
        target_device="SRV-01",
        proposed_action="flag_device",
        predicted_threat="suspicious_access",
        predicted_risk="medium",
        confidence=0.88,
        rationale="Suspicious resource access on SRV-01.",
    )
    gateway.approve(req.action_id, reviewer="supervisor_kissa", notes="Approved for sim")

    outcome = executor.execute_approved_action(req.action_id)
    assert outcome["previous_status"] == "normal"
    assert outcome["new_status"] == "flagged"
    assert outcome["execution_status"] == "executed_simulated"
    assert sim.get_device("SRV-01").status == "flagged"

    # Double-execution must be blocked
    with pytest.raises(UnauthorizedActionError):
        executor.execute_approved_action(req.action_id)

    # Audit log must record both approval_decision and simulation_outcome
    assert len(logger.read_all_records(record_type="approval_decision")) == 1
    assert len(logger.read_all_records(record_type="simulation_outcome")) == 1
