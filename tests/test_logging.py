"""Unit tests for Chunk 14: Append-only audit logging, human decoder, and message monitor."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

from monitoring.audit_logger import AuditLogger, REQUIRED_COMM_LOG_FIELDS
from monitoring.human_decoder import HumanDecoder
from monitoring.message_monitor import MessageMonitor


def _make_sample_comm_result(event_id: str = "EVT-000101") -> SimpleNamespace:
    return SimpleNamespace(
        message_id="MSG-1234ABCD",
        timestamp="2026-12-18T10:00:00+00:00",
        sender_id="agent_a_threat_detector",
        receiver_id="agent_b_defense_analyst",
        event_id=event_id,
        original_event={
            "event_id": event_id,
            "device_id": "PC-04",
            "failed_logins": 28,
            "requests_per_minute": 950.0,
            "data_transfer_mb": 850.0,
            "unusual_access": 1,
            "connection_frequency": 92.5,
            "hour_of_day": 2,
            "event_duration": 240.0,
            "threat_type": "unusual_traffic",
            "risk_level": "high",
        },
        anomaly_result={"anomaly_score": 0.14, "prediction": 1, "is_anomaly": True},
        classifier_result={"threat_type": "unusual_traffic", "threat_confidence": 0.98},
        transmitted_symbols=[9, 6, 0, 5],
        received_symbols=[9, 6, 0, 5],
        formatted_message="[9, 6, 0, 5]",
        channel_latency_ms=0.12,
        corrupted_slots=0,
        dropped_slots=0,
        decoded_prediction={
            "predicted_threat": "unusual_traffic",
            "threat_confidence": 0.96,
            "predicted_risk": "high",
            "risk_confidence": 0.89,
            "predicted_device": "PC-04",
            "device_confidence": 0.99,
            "overall_confidence": 0.9467,
            "min_confidence": 0.89,
        },
        model_version="sail-comm-v1.0",
    )


def test_audit_logger_is_append_only_and_contains_required_fields(tmp_path: Path) -> None:
    log_file = tmp_path / "audit_log.jsonl"
    logger = AuditLogger(log_path=log_file)

    r1 = logger.log_communication(
        message_id="MSG-0001",
        sender_id="agent_a_threat_detector",
        receiver_id="agent_b_defense_analyst",
        event_id="EVT-000001",
        affected_device="PC-04",
        encoded_message=[9, 6, 0, 5],
        decoded_prediction={"predicted_threat": "unusual_traffic", "predicted_risk": "high", "predicted_device": "PC-04"},
        confidence=0.95,
        model_version="sail-comm-v1.0",
        proposed_action="isolate_device",
        approval_status="pending",
        execution_status="not_executed",
    )
    for field in REQUIRED_COMM_LOG_FIELDS:
        assert field in r1

    # Second logger instance on same file must APPEND, never overwrite
    logger2 = AuditLogger(log_path=log_file)
    logger2.log_decoding_failure(raw_message=[99, 1, 2, 3], error="Out of range")
    logger2.log_training_run("emergent_agents", "sail-comm-v1.0", {"val_joint": 0.88})
    logger2.log_invalid_action_request("EVT-000001", "UNKNOWN-HOST", "rm_rf", "Unknown device")

    all_recs = logger2.read_all_records()
    assert len(all_recs) == 4
    assert all_recs[0]["message_id"] == "MSG-0001"
    assert all_recs[1]["record_type"] == "decoding_failure"
    assert all_recs[2]["record_type"] == "training_run"
    assert all_recs[3]["record_type"] == "invalid_action_request"


def test_human_decoder_keeps_layers_distinct_and_formats_report() -> None:
    comm = _make_sample_comm_result()
    view = HumanDecoder.build_supervision_view(
        comm,
        proposed_action="isolate_device",
        solution_reason="High-risk unusual traffic predicted on PC-04.",
    )
    assert view["original_event_monitoring_only"]["device_id"] == "PC-04"
    assert view["agent_a_encoded_message"] == [9, 6, 0, 5]
    assert view["agent_b_interpretation"]["is_prediction_not_ground_truth"] is True

    text = HumanDecoder.format_supervision_report(view)
    assert "ORIGINAL EVENT (Monitoring Layer Only)" in text
    assert "ENCODED MESSAGE" in text
    assert "[9, 6, 0, 5]" in text
    assert "Not Verified Ground Truth" in text
    assert "Temporarily isolate simulated device" in text


def test_message_monitor_traces_full_problem_story(tmp_path: Path) -> None:
    log_file = tmp_path / "audit_log.jsonl"
    logger = AuditLogger(log_path=log_file)
    monitor = MessageMonitor(audit_logger=logger)

    comm = _make_sample_comm_result(event_id="EVT-000555")
    monitor.record_exchange(
        comm,
        proposed_action="isolate_device",
        solution_reason="High-risk unusual traffic detected on PC-04.",
        approval_status="pending",
        execution_status="not_executed",
    )
    logger.log_approval_decision(
        action_id="ACT-001",
        message_id=comm.message_id,
        event_id="EVT-000555",
        affected_device="PC-04",
        proposed_action="isolate_device",
        decision="approved",
        reviewer="supervisor_kissa",
        notes="Confirmed traffic spike.",
    )
    logger.log_simulation_outcome(
        action_id="ACT-001",
        event_id="EVT-000555",
        affected_device="PC-04",
        action="isolate_device",
        previous_status="normal",
        new_status="isolated",
        approved_by="supervisor_kissa",
    )

    story = monitor.inspect_problem("EVT-000555")
    assert story["found"] is True
    assert len(story["communications"]) == 1
    assert story["communications"][0]["encoded_message"] == [9, 6, 0, 5]
    assert story["communications"][0]["proposed_action"] == "isolate_device"
    assert len(story["approval_decisions"]) == 1
    assert len(story["simulation_outcomes"]) == 1

    summary = monitor.summarize_logs()
    assert summary["total_communications"] == 1
    assert summary["unique_signals_logged"] == 1
    assert summary["approval_decisions"]["approved"] == 1
