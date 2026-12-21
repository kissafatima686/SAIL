"""Agent A — Threat Detector & Symbolic Sender Neural Network (PyTorch).

Built completely from scratch with randomly initialized weights (no pretrained
LLMs or hand-crafted symbol lookup tables).

How gradients flow through discrete symbols:
  - During training, Agent A produces logits of shape (batch, message_length, vocab_size)
    and applies Straight-Through (ST) Gumbel-Softmax (`F.gumbel_softmax(..., hard=True)`).
    * Forward pass: strictly discrete one-hot vectors (exact discrete symbols).
    * Backward pass: gradients flow through the smooth Gumbel-Softmax distribution
      so Agent A learns a useful symbolic protocol jointly with Agent B.
  - During evaluation (`eval()` mode or `deterministic=True`), Agent A applies
    exact `argmax` over logits to produce deterministic discrete symbol indices
    and their corresponding one-hot tensors.
"""

from __future__ import annotations

# === SAIL MODULE GUIDE ===
# Purpose: Oona (Sender Agent) PyTorch MLP (19->64->64->4x16) encoding network events into 4 discrete learned symbols via Straight-Through Gumbel-Softmax.
# Key Libraries Used:
#   - dataclasses: dataclasses (stdlib) — clean typed configuration and result containers
#   - pathlib: pathlib (stdlib) — cross-platform file and directory path handling
#   - torch: PyTorch — deep learning framework for building & training Oona (Sender) and Dos (Receiver) MLPs from scratch
# =========================


from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

import torch
import torch.nn as nn
import torch.nn.functional as F

from config import DEFAULT_COMM_CONFIG, MODELS_DIR

DEFAULT_SENDER_PATH: Path = MODELS_DIR / "sender.pt"
# Default structured input dim: 12 preprocessed features + 1 anomaly score + 6 RF threat probs
DEFAULT_SENDER_INPUT_DIM: int = 19


@dataclass
class SenderOutput:
    """Structured output produced by Agent A."""

    message_one_hot: torch.Tensor  # (B, L, V) float32 one-hot discrete symbols
    symbols: torch.Tensor          # (B, L) int64 discrete symbol IDs in [0, V-1]
    logits: torch.Tensor           # (B, L, V) float32 raw unnormalized logits


class SenderAgent(nn.Module):
    """Neural sender (Agent A) mapping event + detector features to discrete symbols."""

    def __init__(
        self,
        input_dim: int = DEFAULT_SENDER_INPUT_DIM,
        vocab_size: int = DEFAULT_COMM_CONFIG.vocab_size,
        message_length: int = DEFAULT_COMM_CONFIG.message_length,
        hidden_dim: int = DEFAULT_COMM_CONFIG.hidden_dim,
        dropout: float = DEFAULT_COMM_CONFIG.dropout,
        model_version: str = DEFAULT_COMM_CONFIG.model_version,
    ) -> None:
        super().__init__()
        if input_dim <= 0 or vocab_size < 2 or message_length <= 0 or hidden_dim <= 0:
            raise ValueError(
                f"Invalid SenderAgent dimensions: input_dim={input_dim}, "
                f"vocab_size={vocab_size}, message_length={message_length}, hidden_dim={hidden_dim}"
            )

        self.input_dim = int(input_dim)
        self.vocab_size = int(vocab_size)
        self.message_length = int(message_length)
        self.hidden_dim = int(hidden_dim)
        self.dropout_p = float(dropout)
        self.model_version = model_version

        self.encoder = nn.Sequential(
            nn.Linear(self.input_dim, self.hidden_dim),
            nn.LayerNorm(self.hidden_dim),
            nn.ReLU(),
            nn.Dropout(self.dropout_p),
            nn.Linear(self.hidden_dim, self.hidden_dim),
            nn.LayerNorm(self.hidden_dim),
            nn.ReLU(),
            nn.Dropout(self.dropout_p),
        )
        self.message_head = nn.Linear(
            self.hidden_dim, self.message_length * self.vocab_size
        )

    def forward(
        self,
        x: torch.Tensor,
        temperature: float = 1.0,
        hard: bool = True,
        deterministic: Optional[bool] = None,
    ) -> SenderOutput:
        """Encode input features into a discrete symbolic message.

        Args:
            x: Float tensor of shape (batch_size, input_dim).
            temperature: Gumbel-Softmax temperature (> 0) used during training.
            hard: If True (default), uses Straight-Through discrete one-hot symbols.
            deterministic: If True, uses exact argmax; if None, defaults to `not self.training`.
        """
        if x.ndim != 2 or x.shape[1] != self.input_dim:
            raise ValueError(
                f"Expected input shape (batch, {self.input_dim}), got {tuple(x.shape)}."
            )
        if temperature <= 0.0:
            raise ValueError(f"temperature must be > 0, got {temperature}.")

        use_deterministic = (not self.training) if deterministic is None else deterministic

        hidden = self.encoder(x)
        logits = self.message_head(hidden).view(
            -1, self.message_length, self.vocab_size
        )

        if use_deterministic:
            symbols = logits.argmax(dim=-1)
            message_one_hot = F.one_hot(symbols, num_classes=self.vocab_size).to(
                dtype=logits.dtype
            )
        else:
            message_one_hot = F.gumbel_softmax(
                logits, tau=float(temperature), hard=hard, dim=-1
            )
            symbols = message_one_hot.argmax(dim=-1)

        return SenderOutput(
            message_one_hot=message_one_hot,
            symbols=symbols,
            logits=logits,
        )

    @torch.no_grad()
    def encode_to_symbols(self, x: torch.Tensor) -> List[List[int]]:
        """Deterministically encode a batch of feature vectors into Python symbol lists."""
        was_training = self.training
        self.eval()
        try:
            out = self.forward(x, deterministic=True)
            return out.symbols.cpu().tolist()
        finally:
            if was_training:
                self.train()

    def get_config(self) -> Dict[str, Any]:
        return {
            "input_dim": self.input_dim,
            "vocab_size": self.vocab_size,
            "message_length": self.message_length,
            "hidden_dim": self.hidden_dim,
            "dropout": self.dropout_p,
            "model_version": self.model_version,
        }

    def save_checkpoint(self, path: Optional[Path] = None) -> Path:
        target = path or DEFAULT_SENDER_PATH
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
    ) -> "SenderAgent":
        target = path or DEFAULT_SENDER_PATH
        if not target.is_file():
            raise FileNotFoundError(
                f"Sender checkpoint not found at {target}. "
                "Train communication agents first (`python -m training.train_agents`)."
            )
        payload = torch.load(target, map_location=map_location, weights_only=True)
        cfg = payload["config"]
        model = cls(
            input_dim=cfg["input_dim"],
            vocab_size=cfg["vocab_size"],
            message_length=cfg["message_length"],
            hidden_dim=cfg["hidden_dim"],
            dropout=cfg["dropout"],
            model_version=cfg.get("model_version", DEFAULT_COMM_CONFIG.model_version),
        )
        model.load_state_dict(payload["state_dict"])
        model.eval()
        return model
