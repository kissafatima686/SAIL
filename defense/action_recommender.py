"""Deterministic, auditable defensive action recommendation policy for SAIL.

Maps Agent B's predicted (threat_type, risk_level, device_id, confidence) to
one of the 5 allowed simulated defensive actions. Recommendations are strictly
advisory and NEVER execute automatically; consequential actions must pass
through defense/approval_gateway.py.
"""

from __future__ import annotations

# === SAIL MODULE GUIDE ===
# Purpose: Maps Dos decoded threat & risk predictions into proposed simulated defensive actions (separate from execution).
# Key Libraries Used:
#   - dataclasses: dataclasses (stdlib) — clean typed configuration and result containers
# =========================


from dataclasses import dataclass
from typing import Any, Dict

from config import (
    ACTION_DISPLAY_NAMES,
    CONSEQUENTIAL_ACTIONS,
    DEFAULT_COMM_CONFIG,
    DEVICE_LIST,
    RISK_LEVELS,
    THREAT_TYPES,
)


@dataclass(frozen=True)
class ActionRecommendation:
    """Proposed defensive solution produced from Agent B's predictions."""

    recommended_action: str
    action_display: str
    target_device: str
    predicted_threat: str
    predicted_risk: str
    confidence: float
    requires_approval: bool
    rationale: str


def recommend_action(
    threat_type: str,
    risk_level: str,
    device_id: str,
    confidence: float = 1.0,
    confidence_threshold: float = DEFAULT_COMM_CONFIG.confidence_threshold,
) -> ActionRecommendation:
    """Apply SAIL's deterministic defensive policy to predicted threat attributes."""
    if threat_type not in THREAT_TYPES:
        raise ValueError(f"Unknown threat_type '{threat_type}'. Expected one of {THREAT_TYPES}.")
    if risk_level not in RISK_LEVELS:
        raise ValueError(f"Unknown risk_level '{risk_level}'. Expected one of {RISK_LEVELS}.")
    if device_id not in DEVICE_LIST:
        raise ValueError(f"Unknown device_id '{device_id}'. Expected one of {DEVICE_LIST}.")

    # Low-confidence predictions always escalate to human investigation instead of host isolation
    if confidence < confidence_threshold:
        action = "request_investigation"
        rationale = (
            f"Agent B confidence ({confidence:.0%}) is below threshold "
            f"({confidence_threshold:.0%}) for {threat_type} on {device_id}; "
            "escalating for human supervisor investigation."
        )
    elif threat_type == "normal":
        action = "no_action"
        rationale = f"Normal activity predicted on {device_id}; no defensive action needed."
    elif risk_level == "critical":
        action = "isolate_device"
        rationale = (
            f"Critical-risk {threat_type} predicted on {device_id}; "
            "recommending temporary simulated isolation."
        )
    elif risk_level == "high":
        if threat_type in {"unusual_traffic", "unusual_data_transfer", "login_anomaly"} or device_id == "SRV-01":
            action = "isolate_device"
            rationale = (
                f"High-risk {threat_type} on {device_id}; "
                "recommending temporary simulated isolation to contain impact."
            )
        else:
            action = "flag_device"
            rationale = (
                f"High-risk {threat_type} on {device_id}; "
                "recommending flagging the simulated host for review."
            )
    elif risk_level == "medium":
        if threat_type in {"suspicious_access", "unusual_data_transfer"} or device_id == "SRV-01":
            action = "flag_device"
            rationale = (
                f"Medium-risk {threat_type} on {device_id}; "
                "recommending flagging the simulated host."
            )
        else:
            action = "increase_monitoring"
            rationale = (
                f"Medium-risk {threat_type} on {device_id}; "
                "recommending increased monitoring."
            )
    else:
        action = "increase_monitoring"
        rationale = (
            f"Low-risk non-normal activity ({threat_type}) on {device_id}; "
            "recommending increased monitoring."
        )

    return ActionRecommendation(
        recommended_action=action,
        action_display=ACTION_DISPLAY_NAMES[action],
        target_device=device_id,
        predicted_threat=threat_type,
        predicted_risk=risk_level,
        confidence=round(float(confidence), 4),
        requires_approval=action in CONSEQUENTIAL_ACTIONS,
        rationale=rationale,
    )


def recommend_from_prediction(
    decoded_prediction: Dict[str, Any],
    confidence_threshold: float = DEFAULT_COMM_CONFIG.confidence_threshold,
) -> ActionRecommendation:
    """Produce a proposed defensive action directly from Agent B's decoded prediction dict."""
    return recommend_action(
        threat_type=str(decoded_prediction["predicted_threat"]),
        risk_level=str(decoded_prediction["predicted_risk"]),
        device_id=str(decoded_prediction["predicted_device"]),
        confidence=float(decoded_prediction.get("overall_confidence", 1.0)),
        confidence_threshold=confidence_threshold,
    )


def expected_action_for_ground_truth(
    threat_type: str,
    risk_level: str,
    device_id: str,
) -> str:
    """Return the reference ground-truth defensive action for evaluation metrics."""
    return recommend_action(
        threat_type=threat_type,
        risk_level=risk_level,
        device_id=device_id,
        confidence=1.0,
    ).recommended_action
