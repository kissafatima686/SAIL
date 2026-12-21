"""Agent B — Defense Analyst & Symbolic Receiver Neural Network (PyTorch).

Built completely from scratch with randomly initialized weights (no pretrained
models).

STRICT INFORMATION ISOLATION:
  - ReceiverAgent accepts ONLY the discrete symbolic message from the channel
    (shape `(batch, message_length, vocab_size)` or discrete integer indices
    `(batch, message_length)`).
  - It NEVER receives Agent A's original network event features, metadata, or
    ground-truth labels.
  - All outputs are model predictions with softmax confidence scores, kept
    strictly distinct from ground-truth labels.
"""

from __future__ import annotations

# === SAIL MODULE GUIDE ===
# Purpose: Dos (Receiver Agent) PyTorch Multi-Head MLP (64->64->3 heads) strictly isolated from raw data; decodes Threat, Risk, and Device from 4 symbols only.
# Key Libraries Used:
#   - dataclasses: dataclasses (stdlib) — clean typed configuration and result containers
#   - pathlib: pathlib (stdlib) — cross-platform file and directory path handling
#   - torch: PyTorch — deep learning framework for building & training Oona (Sender) and Dos (Receiver) MLPs from scratch
# =========================


from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Union

import torch
import torch.nn as nn
import torch.nn.functional as F

from config import (
    DEFAULT_COMM_CONFIG,
    DEVICE_LIST,
    IDX_TO_DEVICE,
    IDX_TO_RISK,
    IDX_TO_THREAT,
    MODELS_DIR,
    RISK_LEVELS,
    THREAT_TYPES,
)

DEFAULT_RECEIVER_PATH: Path = MODELS_DIR / "receiver.pt"


@dataclass
class ReceiverOutput:
    """Multi-head unnormalized logits predicted by Agent B from symbols only."""

    threat_logits: torch.Tensor  # (B, num_threats)
    risk_logits: torch.Tensor    # (B, num_risks)
    device_logits: torch.Tensor  # (B, num_devices)


class ReceiverAgent(nn.Module):
    """Neural receiver (Agent B) decoding symbolic messages into threat assessments."""

    def __init__(
        self,
        vocab_size: int = DEFAULT_COMM_CONFIG.vocab_size,
        message_length: int = DEFAULT_COMM_CONFIG.message_length,
        embedding_dim: int = DEFAULT_COMM_CONFIG.embedding_dim,
        hidden_dim: int = DEFAULT_COMM_CONFIG.hidden_dim,
        dropout: float = DEFAULT_COMM_CONFIG.dropout,
        num_threats: int = len(THREAT_TYPES),
        num_risks: int = len(RISK_LEVELS),
        num_devices: int = len(DEVICE_LIST),
        model_version: str = DEFAULT_COMM_CONFIG.model_version,
    ) -> None:
        super().__init__()
        if vocab_size < 2 or message_length <= 0 or embedding_dim <= 0 or hidden_dim <= 0:
            raise ValueError(
                f"Invalid ReceiverAgent dimensions: vocab_size={vocab_size}, "
                f"message_length={message_length}, embedding_dim={embedding_dim}, "
                f"hidden_dim={hidden_dim}"
            )

        self.vocab_size = int(vocab_size)
        self.message_length = int(message_length)
        self.embedding_dim = int(embedding_dim)
        self.hidden_dim = int(hidden_dim)
        self.dropout_p = float(dropout)
        self.num_threats = int(num_threats)
        self.num_risks = int(num_risks)
        self.num_devices = int(num_devices)
        self.model_version = model_version

        # Linear projection without bias behaves identically to nn.Embedding for
        # one-hot inputs, preserves Straight-Through Gumbel-Softmax gradients,
        # and maps dropped/zeroed symbol slots cleanly to the zero vector.
        self.symbol_embedding = nn.Linear(
            self.vocab_size, self.embedding_dim, bias=False
        )

        flattened_dim = self.message_length * self.embedding_dim
        self.decoder_trunk = nn.Sequential(
            nn.Linear(flattened_dim, self.hidden_dim),
            nn.LayerNorm(self.hidden_dim),
            nn.ReLU(),
            nn.Dropout(self.dropout_p),
            nn.Linear(self.hidden_dim, self.hidden_dim),
            nn.LayerNorm(self.hidden_dim),
            nn.ReLU(),
            nn.Dropout(self.dropout_p),
        )

        # Separate prediction heads for each reconstructed attribute
        self.threat_head = nn.Linear(self.hidden_dim, self.num_threats)
        self.risk_head = nn.Linear(self.hidden_dim, self.num_risks)
        self.device_head = nn.Linear(self.hidden_dim, self.num_devices)

    def forward(self, message_one_hot: torch.Tensor) -> ReceiverOutput:
        """Decode one-hot symbolic messages of shape (B, message_length, vocab_size)."""
        if (
            message_one_hot.ndim != 3
            or message_one_hot.shape[1] != self.message_length
            or message_one_hot.shape[2] != self.vocab_size
        ):
            raise ValueError(
                f"ReceiverAgent accepts ONLY symbolic messages of shape "
                f"(batch, {self.message_length}, {self.vocab_size}); "
                f"got {tuple(message_one_hot.shape)}."
            )

        embedded = self.symbol_embedding(message_one_hot)  # (B, L, E)
        flat = embedded.reshape(message_one_hot.shape[0], -1)  # (B, L * E)
        hidden = self.decoder_trunk(flat)

        return ReceiverOutput(
            threat_logits=self.threat_head(hidden),
            risk_logits=self.risk_head(hidden),
            device_logits=self.device_head(hidden),
        )

    def symbols_to_one_hot(self, symbols: torch.Tensor) -> torch.Tensor:
        """Convert discrete symbol IDs (B, L) into one-hot tensor (B, L, V).

        Dropped/masked symbol slots represented as -1 are converted to all-zero vectors.
        """
        if symbols.ndim != 2 or symbols.shape[1] != self.message_length:
            raise ValueError(
                f"Expected symbol tensor shape (batch, {self.message_length}), "
                f"got {tuple(symbols.shape)}."
            )
        if symbols.max().item() >= self.vocab_size or symbols.min().item() < -1:
            raise ValueError(
                f"Symbol IDs must be in [-1, {self.vocab_size - 1}], "
                f"got range [{symbols.min().item()}, {symbols.max().item()}]."
            )

        valid_mask = (symbols >= 0).unsqueeze(-1).to(dtype=torch.float32)
        safe_symbols = symbols.clamp(min=0)
        one_hot = F.one_hot(safe_symbols, num_classes=self.vocab_size).to(
            dtype=torch.float32
        )
        return one_hot * valid_mask

    def forward_from_symbols(self, symbols: torch.Tensor) -> ReceiverOutput:
        """Decode discrete integer symbol indices (B, L), supporting -1 for dropped slots."""
        one_hot = self.symbols_to_one_hot(symbols)
        return self.forward(one_hot)

    @torch.no_grad()
    def decode_symbols(
        self,
        symbols: Union[Sequence[int], Sequence[Sequence[int]], torch.Tensor],
    ) -> List[Dict[str, Any]]:
        """Interpret discrete symbol sequence(s) into human-readable predictions + confidences."""
        if isinstance(symbols, torch.Tensor):
            sym_tensor = symbols.long()
            if sym_tensor.ndim == 1:
                sym_tensor = sym_tensor.unsqueeze(0)
        elif len(symbols) > 0 and isinstance(symbols[0], int):
            sym_tensor = torch.tensor([list(symbols)], dtype=torch.long)  # type: ignore[arg-type]
        else:
            sym_tensor = torch.tensor(symbols, dtype=torch.long)

        was_training = self.training
        self.eval()
        try:
            out = self.forward_from_symbols(sym_tensor)
            threat_probs = F.softmax(out.threat_logits, dim=-1)
            risk_probs = F.softmax(out.risk_logits, dim=-1)
            device_probs = F.softmax(out.device_logits, dim=-1)

            results: List[Dict[str, Any]] = []
            for i in range(sym_tensor.shape[0]):
                t_idx = int(threat_probs[i].argmax().item())
                r_idx = int(risk_probs[i].argmax().item())
                d_idx = int(device_probs[i].argmax().item())

                t_conf = float(threat_probs[i, t_idx].item())
                r_conf = float(risk_probs[i, r_idx].item())
                d_conf = float(device_probs[i, d_idx].item())
                overall_conf = float((t_conf + r_conf + d_conf) / 3.0)

                results.append(
                    {
                        "predicted_threat": IDX_TO_THREAT[t_idx],
                        "threat_idx": t_idx,
                        "threat_confidence": round(t_conf, 4),
                        "predicted_risk": IDX_TO_RISK[r_idx],
                        "risk_idx": r_idx,
                        "risk_confidence": round(r_conf, 4),
                        "predicted_device": IDX_TO_DEVICE[d_idx],
                        "device_idx": d_idx,
                        "device_confidence": round(d_conf, 4),
                        "overall_confidence": round(overall_conf, 4),
                        "min_confidence": round(min(t_conf, r_conf, d_conf), 4),
                    }
                )
            return results
        finally:
            if was_training:
                self.train()

    def get_config(self) -> Dict[str, Any]:
        return {
            "vocab_size": self.vocab_size,
            "message_length": self.message_length,
            "embedding_dim": self.embedding_dim,
            "hidden_dim": self.hidden_dim,
            "dropout": self.dropout_p,
            "num_threats": self.num_threats,
            "num_risks": self.num_risks,
            "num_devices": self.num_devices,
            "model_version": self.model_version,
        }

    def save_checkpoint(self, path: Optional[Path] = None) -> Path:
        target = path or DEFAULT_RECEIVER_PATH
        target.parent.mkdir(parents=True, exist_ok=True)
        torch.save(
            {
                "config": self.get_config(),
                "state_dict": self.state_dict(),
            },
            target,
        )
        return target

    @classmethod
    def load_checkpoint(
        cls,
        path: Optional[Path] = None,
        map_location: str = "cpu",
    ) -> "ReceiverAgent":
        target = path or DEFAULT_RECEIVER_PATH
        if not target.is_file():
            raise FileNotFoundError(
                f"Receiver checkpoint not found at {target}. "
                "Train communication agents first (`python -m training.train_agents`)."
            )
        payload = torch.load(target, map_location=map_location, weights_only=True)
        cfg = payload["config"]
        model = cls(
            vocab_size=cfg["vocab_size"],
            message_length=cfg["message_length"],
            embedding_dim=cfg["embedding_dim"],
            hidden_dim=cfg["hidden_dim"],
            dropout=cfg["dropout"],
            num_threats=cfg["num_threats"],
            num_risks=cfg["num_risks"],
            num_devices=cfg["num_devices"],
            model_version=cfg.get("model_version", DEFAULT_COMM_CONFIG.model_version),
        )
        model.load_state_dict(payload["state_dict"])
        model.eval()
        return model
