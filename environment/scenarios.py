"""Documented synthetic behavioral scenarios for the SAIL network simulator.

DISCLAIMER:
All traffic patterns, distributions, and risk rules in this module are
synthetic educational models designed for controlled multi-agent ML research.
They do NOT represent real-world enterprise network traffic or real attack
execution procedures.
"""

from __future__ import annotations

# === SAIL MODULE GUIDE ===
# Purpose: Defines realistic statistical feature distributions and risk rules for all 6 simulated cybersecurity event categories.
# Key Libraries Used:
#   - dataclasses: dataclasses (stdlib) — clean typed configuration and result containers
#   - numpy: NumPy — fast numerical arrays, synthetic distributions, and pure-NumPy inference
# =========================


from dataclasses import dataclass
from typing import Any, Dict, Tuple

import numpy as np

from config import DEVICES, DEVICE_LIST, RISK_LEVELS, THREAT_TYPES


@dataclass(frozen=True)
class ScenarioSpec:
    """Statistical profile for a single simulated behavioral category."""

    threat_type: str
    is_suspicious: bool
    description: str
    # Approximate sampling weight when generating balanced-yet-realistic datasets
    default_weight: float


SCENARIO_SPECS: Dict[str, ScenarioSpec] = {
    "normal": ScenarioSpec(
        threat_type="normal",
        is_suspicious=False,
        description="Routine employee/server login and standard internal traffic.",
        default_weight=0.40,
    ),
    "login_anomaly": ScenarioSpec(
        threat_type="login_anomaly",
        is_suspicious=True,
        description="Repeated failed authentication attempts above normal baseline.",
        default_weight=0.12,
    ),
    "unusual_traffic": ScenarioSpec(
        threat_type="unusual_traffic",
        is_suspicious=True,
        description="Abnormal spike in requests per minute and bursty traffic.",
        default_weight=0.12,
    ),
    "unusual_data_transfer": ScenarioSpec(
        threat_type="unusual_data_transfer",
        is_suspicious=True,
        description="Unexpectedly large outbound/internal data transfer volume.",
        default_weight=0.12,
    ),
    "suspicious_access": ScenarioSpec(
        threat_type="suspicious_access",
        is_suspicious=True,
        description="Unusual resource access attempts, often off-hours.",
        default_weight=0.12,
    ),
    "suspicious_connection": ScenarioSpec(
        threat_type="suspicious_connection",
        is_suspicious=True,
        description="High-frequency or irregular host connection patterns.",
        default_weight=0.12,
    ),
}

CRITICALITY_BONUS: Dict[str, float] = {
    "standard": 0.0,
    "elevated": 0.10,
    "critical": 0.18,
}


def _sample_hour(rng: np.random.Generator, off_hours_prob: float) -> int:
    """Sample hour of day (0-23) with configurable off-hours probability."""
    if rng.random() < off_hours_prob:
        # Off-hours: 22, 23, 0, 1, 2, 3, 4, 5
        return int(rng.choice([0, 1, 2, 3, 4, 5, 22, 23]))
    # Business / evening hours: 6..21, peaked around 9..17
    hour = int(np.round(rng.normal(loc=13.0, scale=3.2)))
    return int(np.clip(hour, 6, 21))


def compute_risk_level(
    threat_type: str,
    severity_score: float,
    device_id: str,
    hour_of_day: int,
    rng: np.random.Generator,
) -> str:
    """Assign a documented synthetic risk level from severity, time, and host.

    Normal events are always assigned 'low'. Suspicious events combine:
      - severity_score in [0, 1]: normalized intensity of the anomalous event
      - off-hours bonus (+0.08 if hour < 6 or hour >= 22)
      - device criticality bonus (SRV-01: +0.18, PC-04: +0.10, others: +0.0)
      - small Gaussian jitter (std=0.04) so boundaries are realistic, not rigid
    """
    if threat_type == "normal":
        return "low"

    criticality = DEVICES[device_id]["criticality"]
    off_hours_bonus = 0.08 if (hour_of_day < 6 or hour_of_day >= 22) else 0.0
    total_score = (
        severity_score
        + CRITICALITY_BONUS[criticality]
        + off_hours_bonus
        + float(rng.normal(0.0, 0.04))
    )

    if total_score < 0.45:
        return "medium"
    if total_score < 0.78:
        return "high"
    return "critical"


def sample_scenario_features(
    threat_type: str,
    device_id: str,
    rng: np.random.Generator,
    target_risk: str | None = None,
) -> Dict[str, Any]:
    """Sample one realistic synthetic network event for a given threat and device.

    Args:
        threat_type: One of config.THREAT_TYPES.
        device_id: One of config.DEVICE_LIST.
        rng: NumPy random generator for full reproducibility.
        target_risk: Optional desired risk level ('low', 'medium', 'high', 'critical')
            used when sampling controlled scenarios or balanced grids.

    Returns:
        Dictionary containing raw numerical features, device_id, label,
        threat_type, and risk_level.
    """
    if threat_type not in SCENARIO_SPECS:
        raise ValueError(f"Unknown threat_type '{threat_type}'. Expected one of {THREAT_TYPES}.")
    if device_id not in DEVICES:
        raise ValueError(f"Unknown device_id '{device_id}'. Expected one of {DEVICE_LIST}.")
    if target_risk is not None and target_risk not in RISK_LEVELS:
        raise ValueError(f"Unknown target_risk '{target_risk}'. Expected one of {RISK_LEVELS}.")

    # Server SRV-01 naturally has slightly higher baseline traffic than workstations
    is_server = device_id == "SRV-01"
    srv_traffic_mult = 1.25 if is_server else 1.0

    # Sample latent intensity in [0.05, 0.95] so each suspicious threat spans medium/high/critical
    if target_risk == "medium":
        intensity = float(rng.uniform(0.10, 0.35))
    elif target_risk == "high":
        intensity = float(rng.uniform(0.45, 0.72))
    elif target_risk == "critical":
        intensity = float(rng.uniform(0.78, 0.98))
    else:
        intensity = float(rng.uniform(0.08, 0.96))

    if threat_type == "normal":
        failed_logins = int(rng.choice([0, 0, 0, 1, 1, 2, 3], p=[0.45, 0.15, 0.10, 0.15, 0.08, 0.05, 0.02]))
        requests_per_minute = float(np.clip(rng.normal(42.0 * srv_traffic_mult, 16.0), 5.0, 130.0))
        data_transfer_mb = float(np.clip(rng.gamma(shape=2.5, scale=14.0 * srv_traffic_mult), 1.0, 150.0))
        unusual_access = int(rng.random() < 0.02)
        connection_frequency = float(np.clip(rng.normal(12.0 * srv_traffic_mult, 5.0), 1.0, 35.0))
        hour_of_day = _sample_hour(rng, off_hours_prob=0.10)
        event_duration = float(np.clip(rng.normal(95.0, 45.0), 5.0, 300.0))
        severity = 0.0

    elif threat_type == "login_anomaly":
        failed_logins = int(np.clip(round(7 + intensity * 38 + rng.normal(0, 2.5)), 5, 60))
        requests_per_minute = float(np.clip(rng.normal(75.0 + intensity * 70.0, 22.0), 20.0, 260.0))
        data_transfer_mb = float(np.clip(rng.normal(28.0 * srv_traffic_mult, 15.0), 1.0, 140.0))
        unusual_access = int(rng.random() < (0.15 + 0.25 * intensity))
        connection_frequency = float(np.clip(rng.normal(24.0 + intensity * 28.0, 8.0), 5.0, 90.0))
        hour_of_day = _sample_hour(rng, off_hours_prob=0.45)
        event_duration = float(np.clip(rng.normal(65.0 + intensity * 90.0, 25.0), 8.0, 320.0))
        severity = float(np.clip((failed_logins - 5) / 42.0, 0.0, 1.0))

    elif threat_type == "unusual_traffic":
        failed_logins = int(rng.choice([0, 1, 2, 3, 4], p=[0.45, 0.25, 0.15, 0.10, 0.05]))
        requests_per_minute = float(np.clip((210.0 + intensity * 850.0) * srv_traffic_mult + rng.normal(0, 55.0), 150.0, 1600.0))
        data_transfer_mb = float(np.clip(rng.normal(90.0 + intensity * 140.0, 35.0), 10.0, 400.0))
        unusual_access = int(rng.random() < 0.10)
        connection_frequency = float(np.clip(rng.normal(42.0 + intensity * 65.0, 14.0), 15.0, 160.0))
        hour_of_day = _sample_hour(rng, off_hours_prob=0.35)
        event_duration = float(np.clip(rng.normal(140.0 + intensity * 240.0, 50.0), 15.0, 700.0))
        severity = float(np.clip((requests_per_minute - 160.0) / 1050.0, 0.0, 1.0))

    elif threat_type == "unusual_data_transfer":
        failed_logins = int(rng.choice([0, 1, 2, 3], p=[0.55, 0.25, 0.12, 0.08]))
        requests_per_minute = float(np.clip(rng.normal(85.0 + intensity * 110.0, 28.0), 15.0, 340.0))
        data_transfer_mb = float(np.clip(240.0 + intensity * 1950.0 + rng.normal(0, 110.0), 180.0, 2800.0))
        unusual_access = int(rng.random() < (0.20 + 0.35 * intensity))
        connection_frequency = float(np.clip(rng.normal(22.0 + intensity * 25.0, 8.0), 4.0, 85.0))
        hour_of_day = _sample_hour(rng, off_hours_prob=0.55)
        event_duration = float(np.clip(rng.normal(180.0 + intensity * 520.0, 75.0), 30.0, 1200.0))
        severity = float(np.clip((data_transfer_mb - 200.0) / 2100.0, 0.0, 1.0))

    elif threat_type == "suspicious_access":
        failed_logins = int(np.clip(round(2 + intensity * 10 + rng.normal(0, 1.5)), 0, 18))
        requests_per_minute = float(np.clip(rng.normal(65.0 + intensity * 85.0, 22.0), 10.0, 260.0))
        data_transfer_mb = float(np.clip(rng.normal(55.0 + intensity * 190.0, 35.0), 5.0, 420.0))
        unusual_access = int(rng.random() < 0.92)
        connection_frequency = float(np.clip(rng.normal(20.0 + intensity * 30.0, 8.0), 4.0, 85.0))
        hour_of_day = _sample_hour(rng, off_hours_prob=0.65)
        event_duration = float(np.clip(rng.normal(110.0 + intensity * 190.0, 45.0), 15.0, 520.0))
        severity = float(np.clip(0.25 * unusual_access + 0.75 * intensity, 0.0, 1.0))

    else:  # suspicious_connection
        failed_logins = int(rng.choice([0, 1, 2, 3, 4], p=[0.40, 0.25, 0.15, 0.12, 0.08]))
        requests_per_minute = float(np.clip(rng.normal(130.0 + intensity * 220.0, 45.0), 35.0, 560.0))
        data_transfer_mb = float(np.clip(rng.normal(50.0 + intensity * 120.0, 30.0), 5.0, 350.0))
        unusual_access = int(rng.random() < (0.15 + 0.25 * intensity))
        connection_frequency = float(np.clip(65.0 + intensity * 175.0 + rng.normal(0, 16.0), 45.0, 300.0))
        hour_of_day = _sample_hour(rng, off_hours_prob=0.50)
        event_duration = float(np.clip(rng.normal(120.0 + intensity * 320.0, 65.0), 10.0, 800.0))
        severity = float(np.clip((connection_frequency - 50.0) / 195.0, 0.0, 1.0))

    if target_risk is not None:
        risk_level = "low" if threat_type == "normal" else target_risk
    else:
        risk_level = compute_risk_level(
            threat_type=threat_type,
            severity_score=severity,
            device_id=device_id,
            hour_of_day=hour_of_day,
            rng=rng,
        )

    return {
        "device_id": device_id,
        "failed_logins": failed_logins,
        "requests_per_minute": round(requests_per_minute, 2),
        "data_transfer_mb": round(data_transfer_mb, 2),
        "unusual_access": unusual_access,
        "connection_frequency": round(connection_frequency, 2),
        "hour_of_day": hour_of_day,
        "event_duration": round(event_duration, 2),
        "label": 0 if threat_type == "normal" else 1,
        "threat_type": threat_type,
        "risk_level": risk_level,
    }


def get_scenario_documentation() -> Tuple[Dict[str, Any], ...]:
    """Return structured documentation of all synthetic event scenarios."""
    return tuple(
        {
            "threat_type": spec.threat_type,
            "is_suspicious": spec.is_suspicious,
            "default_weight": spec.default_weight,
            "description": spec.description,
        }
        for spec in SCENARIO_SPECS.values()
    )
