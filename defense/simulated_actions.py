"""Simulated defensive action executor for SAIL.

SAFETY GUARANTEE:
- ONLY executes actions that pass `ApprovalGateway.verify_authorized_for_execution()`.
- ONLY modifies virtual device state inside `NetworkSimulator` (in-memory + local JSON).
- NEVER runs OS commands, NEVER touches real firewalls, and NEVER isolates real hosts.
"""

from __future__ import annotations

# === SAIL MODULE GUIDE ===
# Purpose: Executes ONLY human-approved defensive actions inside the local simulated network environment.
# Key Libraries Used: Internal SAIL modules & Python standard library
# =========================


from typing import Any, Dict, Optional

from defense.approval_gateway import ApprovalGateway
from environment.network_simulator import NetworkSimulator
from monitoring.audit_logger import AuditLogger

ACTION_TO_SIMULATED_STATUS: Dict[str, str] = {
    "increase_monitoring": "monitored",
    "flag_device": "flagged",
    "isolate_device": "isolated",
    "request_investigation": "under_investigation",
}


class SimulatedDefenseExecutor:
    """Executes gateway-approved defensive actions strictly within NetworkSimulator."""

    def __init__(
        self,
        simulator: NetworkSimulator,
        gateway: ApprovalGateway,
        audit_logger: Optional[AuditLogger] = None,
    ) -> None:
        self.simulator = simulator
        self.gateway = gateway
        self.audit_logger = audit_logger or gateway.audit_logger

    def execute_approved_action(self, action_id: str) -> Dict[str, Any]:
        """Verify approval via the independent gateway, then apply simulated change."""
        req = self.gateway.verify_authorized_for_execution(action_id)
        target_status = ACTION_TO_SIMULATED_STATUS[req.proposed_action]

        outcome = self.simulator.apply_simulated_state_change(
            device_id=req.target_device,
            new_status=target_status,
            reason=f"{req.action_display} ({req.predicted_threat}/{req.predicted_risk}) [{req.action_id}]",
            approved_by=req.reviewer or "human_supervisor",
        )
        self.gateway.mark_executed(action_id)
        self.simulator.save_state()

        self.audit_logger.log_simulation_outcome(
            action_id=req.action_id,
            event_id=req.event_id,
            affected_device=req.target_device,
            action=req.proposed_action,
            previous_status=outcome["previous_status"],
            new_status=outcome["new_status"],
            approved_by=req.reviewer or "human_supervisor",
        )
        return {
            "action_id": req.action_id,
            "event_id": req.event_id,
            "device_id": req.target_device,
            "action": req.proposed_action,
            "previous_status": outcome["previous_status"],
            "new_status": outcome["new_status"],
            "approved_by": req.reviewer or "human_supervisor",
            "execution_status": "executed_simulated",
        }
