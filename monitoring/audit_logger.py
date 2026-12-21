"""Append-only JSON Lines (JSONL) audit logger for SAIL.

Records every agent communication, proposed solution, human approval decision,
training run, failed decoding, invalid action request, and simulated execution
outcome without ever silently overwriting previous entries.
"""

from __future__ import annotations

# === SAIL MODULE GUIDE ===
# Purpose: Application-level append-only JSONL audit logger recording every communication, approval decision, and USB quarantine event.
# Key Libraries Used:
#   - datetime: datetime (stdlib) — consistent UTC ISO-8601 timestamps across all audit logs
#   - json: json (stdlib) — reading/writing structured JSON reports and append-only JSONL audit logs
#   - pathlib: pathlib (stdlib) — cross-platform file and directory path handling
# =========================


from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from config import AUDIT_LOG_PATH, ensure_directories

REQUIRED_COMM_LOG_FIELDS = (
    "message_id",
    "timestamp",
    "sender_id",
    "receiver_id",
    "event_id",
    "affected_device",
    "encoded_message",
    "decoded_prediction",
    "confidence",
    "model_version",
    "proposed_action",
    "approval_status",
    "execution_status",
)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class AuditLogger:
    """Application-level append-only JSONL audit log manager."""

    def __init__(self, log_path: Optional[Path] = None) -> None:
        ensure_directories()
        self.log_path: Path = log_path or AUDIT_LOG_PATH
        self.log_path.parent.mkdir(parents=True, exist_ok=True)

    def _append_record(self, record: Dict[str, Any]) -> Dict[str, Any]:
        """Append a single JSON record as one line; never truncates existing history."""
        payload = dict(record)
        payload.setdefault("timestamp", utc_now_iso())
        line = json.dumps(payload, ensure_ascii=False)
        with self.log_path.open("a", encoding="utf-8") as fh:
            fh.write(line + "\n")
        return payload

    def log_record(self, record: Dict[str, Any]) -> Dict[str, Any]:
        """Public append-only helper for structured audit records."""
        return self._append_record(record)

    def log_communication(
        self,
        message_id: str,
        sender_id: str,
        receiver_id: str,
        event_id: str,
        affected_device: str,
        encoded_message: List[int],
        decoded_prediction: Dict[str, Any],
        confidence: float,
        model_version: str,
        proposed_action: str,
        approval_status: str = "pending",
        execution_status: str = "not_executed",
        timestamp: Optional[str] = None,
        proposed_action_display: Optional[str] = None,
        solution_reason: Optional[str] = None,
        original_event_summary: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Record an Agent A -> Agent B symbolic exchange and its proposed solution."""
        record: Dict[str, Any] = {
            "record_type": "communication",
            "message_id": message_id,
            "timestamp": timestamp or utc_now_iso(),
            "sender_id": sender_id,
            "receiver_id": receiver_id,
            "event_id": event_id,
            "affected_device": affected_device,
            "encoded_message": list(encoded_message),
            "decoded_prediction": dict(decoded_prediction),
            "confidence": round(float(confidence), 4),
            "model_version": model_version,
            "proposed_action": proposed_action,
            "proposed_action_display": proposed_action_display or proposed_action,
            "solution_reason": solution_reason or "",
            "approval_status": approval_status,
            "execution_status": execution_status,
            "original_event_summary": original_event_summary or {},
        }
        return self._append_record(record)

    def log_training_run(
        self,
        model_name: str,
        model_version: str,
        metrics: Dict[str, Any],
        checkpoints: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        return self._append_record(
            {
                "record_type": "training_run",
                "timestamp": utc_now_iso(),
                "model_name": model_name,
                "model_version": model_version,
                "metrics": metrics,
                "checkpoints": checkpoints or {},
            }
        )

    def log_decoding_failure(
        self,
        raw_message: Any,
        error: str,
        sender_id: str = "unknown_sender",
        receiver_id: str = "agent_b_defense_analyst",
        model_version: str = "unknown",
    ) -> Dict[str, Any]:
        return self._append_record(
            {
                "record_type": "decoding_failure",
                "timestamp": utc_now_iso(),
                "sender_id": sender_id,
                "receiver_id": receiver_id,
                "raw_message": raw_message,
                "error": error,
                "model_version": model_version,
            }
        )

    def log_approval_decision(
        self,
        action_id: str,
        message_id: str,
        event_id: str,
        affected_device: str,
        proposed_action: str,
        decision: str,
        reviewer: str = "human_supervisor",
        notes: str = "",
    ) -> Dict[str, Any]:
        return self._append_record(
            {
                "record_type": "approval_decision",
                "timestamp": utc_now_iso(),
                "action_id": action_id,
                "message_id": message_id,
                "event_id": event_id,
                "affected_device": affected_device,
                "proposed_action": proposed_action,
                "approval_status": decision,
                "reviewer": reviewer,
                "notes": notes,
            }
        )

    def log_invalid_action_request(
        self,
        event_id: str,
        target_device: str,
        requested_action: str,
        reason: str,
        action_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        return self._append_record(
            {
                "record_type": "invalid_action_request",
                "timestamp": utc_now_iso(),
                "action_id": action_id or "INVALID",
                "event_id": event_id,
                "affected_device": target_device,
                "proposed_action": requested_action,
                "approval_status": "rejected",
                "execution_status": "blocked_unauthorized",
                "reason": reason,
            }
        )

    def log_simulation_outcome(
        self,
        action_id: str,
        event_id: str,
        affected_device: str,
        action: str,
        previous_status: str,
        new_status: str,
        approved_by: str = "human_supervisor",
    ) -> Dict[str, Any]:
        return self._append_record(
            {
                "record_type": "simulation_outcome",
                "timestamp": utc_now_iso(),
                "action_id": action_id,
                "event_id": event_id,
                "affected_device": affected_device,
                "action": action,
                "previous_status": previous_status,
                "new_status": new_status,
                "approved_by": approved_by,
                "execution_status": "executed_simulated",
            }
        )

    def read_all_records(
        self,
        record_type: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Read all valid JSONL records from the audit log without modifying it."""
        if not self.log_path.is_file():
            return []
        records: List[Dict[str, Any]] = []
        with self.log_path.open("r", encoding="utf-8") as fh:
            for line in fh:
                stripped = line.strip()
                if not stripped:
                    continue
                try:
                    entry = json.loads(stripped)
                except json.JSONDecodeError:
                    continue
                if record_type is None or entry.get("record_type") == record_type:
                    records.append(entry)
        return records

    def get_communication_logs(
        self,
        event_id: Optional[str] = None,
        device_id: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """Retrieve communication logs optionally filtered by event_id or device_id."""
        comms = self.read_all_records(record_type="communication")
        if event_id is not None:
            comms = [c for c in comms if c.get("event_id") == event_id]
        if device_id is not None:
            comms = [c for c in comms if c.get("affected_device") == device_id]
        if limit is not None and limit > 0:
            comms = comms[-limit:]
        return comms

    def get_event_story(self, event_id: str) -> List[Dict[str, Any]]:
        """Return every chronological audit record associated with a specific problem (event_id)."""
        return [
            rec
            for rec in self.read_all_records()
            if rec.get("event_id") == event_id
        ]
