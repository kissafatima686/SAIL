"""Discrete communication channel between Agent A (Sender) and Agent B (Receiver).

Enforces the strict architectural boundary: ONLY symbolic tensors matching
(batch, message_length, vocab_size) pass through the channel.
"""

from __future__ import annotations

# === SAIL MODULE GUIDE ===
# Purpose: Isolated symbolic communication channel delivering 4-symbol messages with optional noise injection and latency measurement.
# Key Libraries Used:
#   - dataclasses: dataclasses (stdlib) — clean typed configuration and result containers
#   - time: time (stdlib) — measuring training duration and communication latency
#   - torch: PyTorch — deep learning framework for building & training Oona (Sender) and Dos (Receiver) MLPs from scratch
# =========================


from dataclasses import dataclass
import time
from typing import Any, Dict, Optional, Sequence, Union

import torch
import torch.nn.functional as F

from communication.noise import ChannelNoiseConfig, apply_channel_noise
from communication.vocabulary import SymbolicVocabulary


@dataclass
class ChannelPacket:
    """Result of transmitting a batch of symbolic messages across the channel."""

    message_one_hot: torch.Tensor      # (B, L, V) delivered to Agent B
    transmitted_symbols: torch.Tensor  # (B, L) sent by Agent A
    received_symbols: torch.Tensor     # (B, L) received by Agent B (-1 = dropped)
    latency_ms: float
    corrupted_count: int
    dropped_count: int


class CommunicationChannel:
    """Transmits discrete symbolic messages from Agent A to Agent B."""

    def __init__(
        self,
        vocabulary: Optional[SymbolicVocabulary] = None,
        noise_config: Optional[ChannelNoiseConfig] = None,
    ) -> None:
        self.vocabulary = vocabulary or SymbolicVocabulary()
        self.noise_config = noise_config or ChannelNoiseConfig()
        self._generator: Optional[torch.Generator] = None
        if self.noise_config.seed is not None:
            self._generator = torch.Generator()
            self._generator.manual_seed(self.noise_config.seed)

        self.total_messages_sent: int = 0
        self.total_corrupted_slots: int = 0
        self.total_dropped_slots: int = 0

    def transmit(
        self,
        message_one_hot: torch.Tensor,
        transmitted_symbols: Optional[torch.Tensor] = None,
    ) -> ChannelPacket:
        """Validate and transmit a one-hot symbolic message tensor (B, L, V)."""
        expected_l = self.vocabulary.message_length
        expected_v = self.vocabulary.vocab_size
        if (
            message_one_hot.ndim != 3
            or message_one_hot.shape[1] != expected_l
            or message_one_hot.shape[2] != expected_v
        ):
            raise ValueError(
                f"Channel expects shape (batch, {expected_l}, {expected_v}), "
                f"got {tuple(message_one_hot.shape)}."
            )

        t0 = time.perf_counter()
        sent_syms = (
            transmitted_symbols
            if transmitted_symbols is not None
            else message_one_hot.argmax(dim=-1)
        )

        delivered_one_hot, received_syms, corr_cnt, drop_cnt = apply_channel_noise(
            message_one_hot=message_one_hot,
            corruption_rate=self.noise_config.corruption_rate,
            dropout_rate=self.noise_config.dropout_rate,
            generator=self._generator,
        )
        latency_ms = (time.perf_counter() - t0) * 1000.0

        self.total_messages_sent += int(message_one_hot.shape[0])
        self.total_corrupted_slots += corr_cnt
        self.total_dropped_slots += drop_cnt

        return ChannelPacket(
            message_one_hot=delivered_one_hot,
            transmitted_symbols=sent_syms,
            received_symbols=received_syms,
            latency_ms=latency_ms,
            corrupted_count=corr_cnt,
            dropped_count=drop_cnt,
        )

    def transmit_symbols(
        self,
        symbols: Union[Sequence[int], Sequence[Sequence[int]], torch.Tensor],
    ) -> ChannelPacket:
        """Validate discrete symbol sequence(s), convert to one-hot, and transmit."""
        if isinstance(symbols, torch.Tensor):
            sym_tensor = symbols.long()
            if sym_tensor.ndim == 1:
                sym_tensor = sym_tensor.unsqueeze(0)
        elif len(symbols) > 0 and isinstance(symbols[0], int):
            self.vocabulary.validate_message(symbols, allow_dropped=False)  # type: ignore[arg-type]
            sym_tensor = torch.tensor([list(symbols)], dtype=torch.long)  # type: ignore[arg-type]
        else:
            for seq in symbols:
                self.vocabulary.validate_message(seq, allow_dropped=False)  # type: ignore[arg-type]
            sym_tensor = torch.tensor(symbols, dtype=torch.long)

        one_hot = F.one_hot(sym_tensor, num_classes=self.vocabulary.vocab_size).float()
        return self.transmit(one_hot, transmitted_symbols=sym_tensor)

    def get_stats(self) -> Dict[str, Any]:
        return {
            "vocab_size": self.vocabulary.vocab_size,
            "message_length": self.vocabulary.message_length,
            "message_bytes": self.vocabulary.message_bytes,
            "corruption_rate": self.noise_config.corruption_rate,
            "dropout_rate": self.noise_config.dropout_rate,
            "total_messages_sent": self.total_messages_sent,
            "total_corrupted_slots": self.total_corrupted_slots,
            "total_dropped_slots": self.total_dropped_slots,
        }
