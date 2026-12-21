"""Independent human approval gateway for SAIL.

Enforces all safety and human-supervision rules:
  1. Agents can recommend actions but can NEVER execute them directly.
  2. Every consequential action remains 'pending' until explicitly approved.
  3. Action type and target device are strictly validated against allowlists.
  4. Arbitrary or unknown commands/targets are immediately rejected and logged.
  5. Rejected, pending, and review-requested actions are NEVER executed.
  6. Every approval, rejection, review request, and invalid attempt is recorded
     in the append-only audit log.
"""

from __future__ import annotations

# === SAIL MODULE GUIDE ===
# Purpose: Independent Human Approval Gateway ensuring consequential actions remain pending until explicitly approved and blocking rejected/unauthorized requests.
# Key Libraries Used:
#   - dataclasses: dataclasses (stdlib) — clean typed configuration and result containers
#   - datetime: datetime (stdlib) — consistent UTC ISO-8601 timestamps across all audit logs
#   - json: json (stdlib) — reading/writing structured JSON reports and append-only JSONL audit logs
#   - pathlib: pathlib (stdlib) — cross-platform file and directory path handling
#   - uuid: uuid (stdlib) — generating unique MSG- and ACT- identifiers for audit logging
# =========================


from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any, Dict, List, Optional
import uuid

from config import (
    ACTION_DISPLAY_NAMES,
    CONSEQUENTIAL_ACTIONS,
    DEFENSIVE_ACTIONS,
    DEVICE_LIST,
    PENDING_ACTIONS_PATH,
    ensure_directories,
)
from monitoring.audit_logger import AuditLogger


class UnauthorizedActionError(PermissionError):
    """Raised when an action is invalid, unauthorized, pending, rejected, or already executed."""


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class ActionRequest:
    """Represents one proposed defensive action tracked by the approval gateway."""

    action_id: str
    message_id: str
    event_id: str
    target_device: str
    proposed_action: str
    action_display: str
    predicted_threat: str
    predicted_risk: str
    confidence: float
    rationale: str
    approval_status: str = "pending"       # pending | approved | rejected | review_requested | not_required
    execution_status: str = "not_executed" # not_executed | executed_simulated | blocked_rejected | blocked_unauthorized
    created_at: str = ""
    decided_at: Optional[str] = None
    reviewer: Optional[str] = None
    reviewer_notes: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ActionRequest":
        return cls(**data)


class ApprovalGateway:
    """Independent validation and human-approval boundary for defensive actions."""

    def __init__(
        self,
        audit_logger: Optional[AuditLogger] = None,
        queue_path: Optional[Path] = None,
    ) -> None:
        ensure_directories()
        self.audit_logger = audit_logger or AuditLogger()
        self.queue_path: Path = queue_path or PENDING_ACTIONS_PATH
        self.queue_path.parent.mkdir(parents=True, exist_ok=True)
        self._requests: Dict[str, ActionRequest] = {}
        self._load_queue()

    def _load_queue(self) -> None:
        if not self.queue_path.is_file():
            return
        with self.queue_path.open("r", encoding="utf-8") as fh:
            for line in fh:
                stripped = line.strip()
                if not stripped:
                    continue
                try:
                    req = ActionRequest.from_dict(json.loads(stripped))
                    self._requests[req.action_id] = req
                except (json.JSONDecodeError, TypeError, KeyError):
                    continue

    def _save_queue(self) -> None:
        with self.queue_path.open("w", encoding="utf-8") as fh:
            for req in self._requests.values():
                fh.write(json.dumps(req.to_dict(), ensure_ascii=False) + "\n")

    def validate_proposal(self, proposed_action: str, target_device: str, event_id: str) -> None:
        """Strictly validate proposed action and target device against allowlists."""
        if proposed_action not in DEFENSIVE_ACTIONS:
            reason = (
                f"Rejected unauthorized action '{proposed_action}'. "
                f"Allowed actions: {DEFENSIVE_ACTIONS}."
            )
            self.audit_logger.log_invalid_action_request(
                event_id=event_id,
                target_device=target_device,
                requested_action=proposed_action,
                reason=reason,
            )
            raise UnauthorizedActionError(reason)

        if target_device not in DEVICE_LIST:
            reason = (
                f"Rejected unknown/external target device '{target_device}'. "
                f"Allowed simulated hosts: {DEVICE_LIST}."
            )
            self.audit_logger.log_invalid_action_request(
                event_id=event_id,
                target_device=target_device,
                requested_action=proposed_action,
                reason=reason,
            )
            raise UnauthorizedActionError(reason)

    def submit_proposal(
        self,
        message_id: str,
        event_id: str,
        target_device: str,
        proposed_action: str,
        predicted_threat: str,
        predicted_risk: str,
        confidence: float,
        rationale: str = "",
    ) -> ActionRequest:
        """Validate and enqueue a proposed action as pending human approval."""
        self.validate_proposal(proposed_action, target_device, event_id)

        action_id = f"ACT-{uuid.uuid4().hex[:8].upper()}"
        is_consequential = proposed_action in CONSEQUENTIAL_ACTIONS

        req = ActionRequest(
            action_id=action_id,
            message_id=message_id,
            event_id=event_id,
            target_device=target_device,
            proposed_action=proposed_action,
            action_display=ACTION_DISPLAY_NAMES[proposed_action],
            predicted_threat=predicted_threat,
            predicted_risk=predicted_risk,
            confidence=round(float(confidence), 4),
            rationale=rationale,
            approval_status="pending" if is_consequential else "not_required",
            execution_status="not_executed",
            created_at=_utc_now_iso(),
        )
        self._requests[action_id] = req
        self._save_queue()
        return req

    def get_request(self, action_id: str) -> ActionRequest:
        if action_id not in self._requests:
            raise KeyError(f"Action request '{action_id}' not found.")
        return self._requests[action_id]

    def list_all(self) -> List[ActionRequest]:
        return list(self._requests.values())

    def list_pending(self) -> List[ActionRequest]:
        return [
            req
            for req in self._requests.values()
            if req.approval_status in {"pending", "review_requested"}
        ]

    def approve(
        self,
        action_id: str,
        reviewer: str = "human_supervisor",
        notes: str = "",
    ) -> ActionRequest:
        """Explicitly approve a pending/review-requested consequential action."""
        req = self.get_request(action_id)
        if req.approval_status not in {"pending", "review_requested"}:
            raise UnauthorizedActionError(
                f"Action '{action_id}' cannot be approved from status '{req.approval_status}'."
            )
        req.approval_status = "approved"
        req.decided_at = _utc_now_iso()
        req.reviewer = reviewer
        req.reviewer_notes = notes
        self._save_queue()

        self.audit_logger.log_approval_decision(
            action_id=req.action_id,
            message_id=req.message_id,
            event_id=req.event_id,
            affected_device=req.target_device,
            proposed_action=req.proposed_action,
            decision="approved",
            reviewer=reviewer,
            notes=notes,
        )
        return req

    def reject(
        self,
        action_id: str,
        reviewer: str = "human_supervisor",
        notes: str = "",
    ) -> ActionRequest:
        """Explicitly reject a proposed action so it can never be executed."""
        req = self.get_request(action_id)
        if req.approval_status not in {"pending", "review_requested"}:
            raise UnauthorizedActionError(
                f"Action '{action_id}' cannot be rejected from status '{req.approval_status}'."
            )
        req.approval_status = "rejected"
        req.execution_status = "blocked_rejected"
        req.decided_at = _utc_now_iso()
        req.reviewer = reviewer
        req.reviewer_notes = notes
        self._save_queue()

        self.audit_logger.log_approval_decision(
            action_id=req.action_id,
            message_id=req.message_id,
            event_id=req.event_id,
            affected_device=req.target_device,
            proposed_action=req.proposed_action,
            decision="rejected",
            reviewer=reviewer,
            notes=notes,
        )
        return req

    def request_review(
        self,
        action_id: str,
        reviewer: str = "human_supervisor",
        notes: str = "",
    ) -> ActionRequest:
        """Mark an action for further human review (remains unexecuted)."""
        req = self.get_request(action_id)
        if req.approval_status not in {"pending", "review_requested"}:
            raise UnauthorizedActionError(
                f"Action '{action_id}' cannot be sent for review from status '{req.approval_status}'."
            )
        req.approval_status = "review_requested"
        req.decided_at = _utc_now_iso()
        req.reviewer = reviewer
        req.reviewer_notes = notes
        self._save_queue()

        self.audit_logger.log_approval_decision(
            action_id=req.action_id,
            message_id=req.message_id,
            event_id=req.event_id,
            affected_device=req.target_device,
            proposed_action=req.proposed_action,
            decision="review_requested",
            reviewer=reviewer,
            notes=notes,
        )
        return req

    def verify_authorized_for_execution(self, action_id: str) -> ActionRequest:
        """Gatekeeper check called by SimulatedDefenseExecutor before any state change."""
        if action_id not in self._requests:
            reason = f"Execution blocked: unknown action_id '{action_id}'."
            self.audit_logger.log_invalid_action_request(
                action_id=action_id,
                event_id="UNKNOWN",
                target_device="UNKNOWN",
                requested_action="UNKNOWN",
                reason=reason,
            )
            raise UnauthorizedActionError(reason)

        req = self._requests[action_id]
        if req.approval_status != "approved":
            reason = (
                f"Execution blocked for '{action_id}': approval_status is "
                f"'{req.approval_status}' (explicit 'approved' required)."
            )
            self.audit_logger.log_invalid_action_request(
                action_id=req.action_id,
                event_id=req.event_id,
                target_device=req.target_device,
                requested_action=req.proposed_action,
                reason=reason,
            )
            raise UnauthorizedActionError(reason)

        if req.proposed_action not in CONSEQUENTIAL_ACTIONS:
            reason = f"Execution blocked: '{req.proposed_action}' is not an executable consequential action."
            raise UnauthorizedActionError(reason)

        if req.execution_status != "not_executed":
            raise UnauthorizedActionError(
                f"Execution blocked: action '{action_id}' already has execution_status='{req.execution_status}'."
            )

        self.validate_proposal(req.proposed_action, req.target_device, req.event_id)
        return req

    def mark_executed(self, action_id: str) -> ActionRequest:
        req = self.get_request(action_id)
        req.execution_status = "executed_simulated"
        self._save_queue()
        return req
