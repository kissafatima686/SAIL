"""Multi-head communication loss with optional message-length regularization."""

from __future__ import annotations

# === SAIL MODULE GUIDE ===
# Purpose: Multi-task communication loss (L_threat + L_risk + L_device) using summed Cross-Entropy.
# Key Libraries Used:
#   - torch: PyTorch — deep learning framework for building & training Oona (Sender) and Dos (Receiver) MLPs from scratch
# =========================


from typing import Dict, Optional

import torch
import torch.nn as nn
import torch.nn.functional as F

from agents.receiver import ReceiverOutput


class CommunicationLoss(nn.Module):
    """Joint cross-entropy objective across threat, risk, and device heads.

    L_communication = w_t * L_threat + w_r * L_risk + w_d * L_device + lambda * R_len

    When `length_reg_weight > 0`, adds a differentiable penalty on non-zero symbol
    probability mass (treating symbol 0 as the quiet/null symbol) to encourage
    sparser/shorter effective messages in optional regularization experiments.
    """

    def __init__(
        self,
        threat_weight: float = 1.0,
        risk_weight: float = 1.0,
        device_weight: float = 1.0,
        length_reg_weight: float = 0.0,
    ) -> None:
        super().__init__()
        self.threat_weight = float(threat_weight)
        self.risk_weight = float(risk_weight)
        self.device_weight = float(device_weight)
        self.length_reg_weight = float(length_reg_weight)

    def forward(
        self,
        receiver_out: ReceiverOutput,
        y_threat: torch.Tensor,
        y_risk: torch.Tensor,
        y_device: torch.Tensor,
        sender_logits: Optional[torch.Tensor] = None,
    ) -> Dict[str, torch.Tensor]:
        l_threat = F.cross_entropy(receiver_out.threat_logits, y_threat)
        l_risk = F.cross_entropy(receiver_out.risk_logits, y_risk)
        l_device = F.cross_entropy(receiver_out.device_logits, y_device)

        total = (
            self.threat_weight * l_threat
            + self.risk_weight * l_risk
            + self.device_weight * l_device
        )

        if self.length_reg_weight > 0.0 and sender_logits is not None:
            # Penalize probability mass on non-zero symbols (indices 1..V-1)
            probs = F.softmax(sender_logits, dim=-1)
            l_reg = probs[..., 1:].sum(dim=-1).mean()
            total = total + self.length_reg_weight * l_reg
        else:
            l_reg = torch.zeros((), dtype=total.dtype, device=total.device)

        return {
            "total": total,
            "threat": l_threat,
            "risk": l_risk,
            "device": l_device,
            "length_reg": l_reg,
        }
