"""Communication success and coordination reward metrics for SAIL."""

from __future__ import annotations

# === SAIL MODULE GUIDE ===
# Purpose: Optional reward utilities for emergent communication analysis.
# Key Libraries Used:
#   - torch: PyTorch — deep learning framework for building & training Oona (Sender) and Dos (Receiver) MLPs from scratch
# =========================


from typing import Dict

import torch

from agents.receiver import ReceiverOutput


@torch.no_grad()
def compute_batch_rewards(
    receiver_out: ReceiverOutput,
    y_threat: torch.Tensor,
    y_risk: torch.Tensor,
    y_device: torch.Tensor,
) -> Dict[str, float]:
    """Compute per-head accuracies and exact joint reconstruction reward."""
    pred_threat = receiver_out.threat_logits.argmax(dim=-1)
    pred_risk = receiver_out.risk_logits.argmax(dim=-1)
    pred_device = receiver_out.device_logits.argmax(dim=-1)

    threat_ok = pred_threat == y_threat
    risk_ok = pred_risk == y_risk
    device_ok = pred_device == y_device
    joint_ok = threat_ok & risk_ok & device_ok

    threat_acc = float(threat_ok.float().mean().item())
    risk_acc = float(risk_ok.float().mean().item())
    device_acc = float(device_ok.float().mean().item())
    joint_acc = float(joint_ok.float().mean().item())

    return {
        "threat_acc": threat_acc,
        "risk_acc": risk_acc,
        "device_acc": device_acc,
        "joint_exact_match": joint_acc,
        "mean_reward": (threat_acc + risk_acc + device_acc) / 3.0,
    }
