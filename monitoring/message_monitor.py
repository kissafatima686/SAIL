"""High-level message monitor combining HumanDecoder and append-only AuditLogger.

Allows human supervisors to record agent communications, inspect recent logs,
and trace the full problem -> communication -> proposed solution -> human
decision -> simulated outcome story for any specific event_id.
"""

from __future__ import annotations

# === SAIL MODULE GUIDE ===
# Purpose: High-level monitoring service querying event stories, recent exchanges, and audit summaries.
# Key Libraries Used:
#   - collections: collections (stdlib) — counting threat classes, actions, and log statistics
# =========================


from collections import Counter
from typing import TYPE_CHECKING, Any, Dict, List, Optional

from config import ACTION_DISPLAY_NAMES
from monitoring.audit_logger import AuditLogger
from monitoring.human_decoder import HumanDecoder

if TYPE_CHECKING:
    from agents.agent_manager import AgentCommunicationResult


class MessageMonitor:
    """Supervision and query layer over SAIL's agent communication logs."""

    def __init__(
        self,
        audit_logger: Optional[AuditLogger] = None,
        human_decoder: Optional[HumanDecoder] = None,
    ) -> None:
        self.audit_logger = audit_logger or AuditLogger()
        self.human_decoder = human_decoder or HumanDecoder()

    def record_exchange(
        self,
        comm_result: AgentCommunicationResult,
        proposed_action: str = "no_action",
        solution_reason: str = "",
        approval_status: str = "pending",
        execution_status: str = "not_executed",
    ) -> Dict[str, Any]:
        """Decode for human monitoring and append the exchange to the audit log."""
        view = self.human_decoder.build_supervision_view(
            comm_result=comm_result,
            proposed_action=proposed_action,
            solution_reason=solution_reason,
        )
        pred = comm_result.decoded_prediction
        action_display = ACTION_DISPLAY_NAMES.get(proposed_action, proposed_action)

        logged = self.audit_logger.log_communication(
            message_id=comm_result.message_id,
            timestamp=comm_result.timestamp,
            sender_id=comm_result.sender_id,
            receiver_id=comm_result.receiver_id,
            event_id=comm_result.event_id,
            affected_device=pred["predicted_device"],
            encoded_message=comm_result.received_symbols,
            decoded_prediction={
                "predicted_threat": pred["predicted_threat"],
                "predicted_risk": pred["predicted_risk"],
                "predicted_device": pred["predicted_device"],
                "threat_confidence": pred["threat_confidence"],
                "risk_confidence": pred["risk_confidence"],
                "device_confidence": pred["device_confidence"],
            },
            confidence=pred["overall_confidence"],
            model_version=comm_result.model_version,
            proposed_action=proposed_action,
            proposed_action_display=action_display,
            solution_reason=solution_reason,
            approval_status=approval_status,
            execution_status=execution_status,
            original_event_summary=view["original_event_monitoring_only"],
        )
        return {"log_record": logged, "supervision_view": view}

    def get_recent_communications(
        self,
        limit: int = 20,
        device_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        return self.audit_logger.get_communication_logs(
            device_id=device_id, limit=limit
        )

    def inspect_problem(self, event_id: str) -> Dict[str, Any]:
        """Return the complete communication, solution, and decision history for an event."""
        story = self.audit_logger.get_event_story(event_id)
        comms = [r for r in story if r.get("record_type") == "communication"]
        decisions = [r for r in story if r.get("record_type") == "approval_decision"]
        outcomes = [r for r in story if r.get("record_type") == "simulation_outcome"]
        invalid_reqs = [r for r in story if r.get("record_type") == "invalid_action_request"]

        return {
            "event_id": event_id,
            "found": len(story) > 0,
            "communications": comms,
            "approval_decisions": decisions,
            "simulation_outcomes": outcomes,
            "invalid_requests": invalid_reqs,
            "chronological_records": story,
        }

    def summarize_logs(self) -> Dict[str, Any]:
        """Compute high-level audit statistics across all logged records."""
        all_records = self.audit_logger.read_all_records()
        type_counts = Counter(r.get("record_type", "unknown") for r in all_records)
        comms = [r for r in all_records if r.get("record_type") == "communication"]
        decisions = [r for r in all_records if r.get("record_type") == "approval_decision"]

        unique_signals = {tuple(c.get("encoded_message", [])) for c in comms}
        decision_counts = Counter(d.get("approval_status", "unknown") for d in decisions)
        action_counts = Counter(c.get("proposed_action", "unknown") for c in comms)

        return {
            "total_records": len(all_records),
            "record_types": dict(type_counts),
            "total_communications": len(comms),
            "unique_signals_logged": len(unique_signals),
            "proposed_actions": dict(action_counts),
            "approval_decisions": dict(decision_counts),
            "decoding_failures": type_counts.get("decoding_failure", 0),
            "invalid_action_requests": type_counts.get("invalid_action_request", 0),
        }
