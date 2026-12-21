"""Configurable channel noise perturbations (symbol corruption & dropout).

Noise is DISABLED by default (corruption_rate=0.0, dropout_rate=0.0) and can
be enabled during robustness experiments in Phase 8 / Chunk 19.
"""

from __future__ import annotations

# === SAIL MODULE GUIDE ===
# Purpose: Controlled symbol corruption and symbol dropout (-1) noise generators for robustness stress tests.
# Key Libraries Used:
#   - dataclasses: dataclasses (stdlib) — clean typed configuration and result containers
#   - torch: PyTorch — deep learning framework for building & training Oona (Sender) and Dos (Receiver) MLPs from scratch
# =========================


from dataclasses import dataclass
from typing import Optional, Tuple

import torch
import torch.nn.functional as F

from communication.vocabulary import DROPPED_SYMBOL_ID


@dataclass(frozen=True)
class ChannelNoiseConfig:
    """Noise rates applied independently to each symbol position in a message."""

    corruption_rate: float = 0.0
    dropout_rate: float = 0.0
    seed: Optional[int] = None

    def __post_init__(self) -> None:
        if not (0.0 <= self.corruption_rate <= 1.0):
            raise ValueError(
                f"corruption_rate must be in [0.0, 1.0], got {self.corruption_rate}."
            )
        if not (0.0 <= self.dropout_rate <= 1.0):
            raise ValueError(
                f"dropout_rate must be in [0.0, 1.0], got {self.dropout_rate}."
            )

    @property
    def is_noisy(self) -> bool:
        return self.corruption_rate > 0.0 or self.dropout_rate > 0.0


def apply_channel_noise(
    message_one_hot: torch.Tensor,
    corruption_rate: float = 0.0,
    dropout_rate: float = 0.0,
    generator: Optional[torch.Generator] = None,
) -> Tuple[torch.Tensor, torch.Tensor, int, int]:
    """Apply optional random symbol corruption and symbol dropout to one-hot messages.

    Args:
        message_one_hot: Tensor of shape (B, L, V).
        corruption_rate: Probability each symbol is replaced by a different random symbol.
        dropout_rate: Probability each symbol slot is dropped (zeroed out, symbol ID = -1).
        generator: Optional torch.Generator for deterministic noise tests.

    Returns:
        Tuple of:
          - noisy_one_hot: Tensor of shape (B, L, V)
          - received_symbols: LongTensor of shape (B, L) with -1 for dropped slots
          - corrupted_count: Total number of corrupted slots in this batch
          - dropped_count: Total number of dropped slots in this batch
    """
    if message_one_hot.ndim != 3:
        raise ValueError(
            f"Expected 3D tensor (B, L, V), got shape {tuple(message_one_hot.shape)}."
        )

    batch_size, msg_len, vocab_size = message_one_hot.shape
    base_symbols = message_one_hot.argmax(dim=-1)

    if corruption_rate == 0.0 and dropout_rate == 0.0:
        return message_one_hot, base_symbols, 0, 0

    device = message_one_hot.device
    dtype = message_one_hot.dtype

    corrupted_one_hot = message_one_hot
    received_symbols = base_symbols.clone()
    corrupted_count = 0
    dropped_count = 0

    # 1. Symbol corruption: replace selected symbols with a guaranteed DIFFERENT symbol
    if corruption_rate > 0.0:
        corr_mask = (
            torch.rand((batch_size, msg_len), generator=generator, device=device)
            < corruption_rate
        )
        corrupted_count = int(corr_mask.sum().item())
        if corrupted_count > 0:
            # Offset in [1, vocab_size - 1] guarantees replacement != original symbol
            offsets = torch.randint(
                1,
                vocab_size,
                (batch_size, msg_len),
                generator=generator,
                device=device,
            )
            alt_symbols = (base_symbols + offsets) % vocab_size
            alt_one_hot = F.one_hot(alt_symbols, num_classes=vocab_size).to(dtype=dtype)

            mask_3d = corr_mask.unsqueeze(-1)
            corrupted_one_hot = torch.where(mask_3d, alt_one_hot, corrupted_one_hot)
            received_symbols = torch.where(corr_mask, alt_symbols, received_symbols)

    # 2. Symbol dropout: zero out selected symbol slots and mark ID as -1
    if dropout_rate > 0.0:
        drop_mask = (
            torch.rand((batch_size, msg_len), generator=generator, device=device)
            < dropout_rate
        )
        dropped_count = int(drop_mask.sum().item())
        if dropped_count > 0:
            keep_mask = (~drop_mask).unsqueeze(-1).to(dtype=dtype)
            corrupted_one_hot = corrupted_one_hot * keep_mask
            received_symbols = torch.where(
                drop_mask,
                torch.full_like(received_symbols, DROPPED_SYMBOL_ID),
                received_symbols,
            )

    return corrupted_one_hot, received_symbols, corrupted_count, dropped_count
