"""Configurable discrete symbolic vocabulary for SAIL emergent communication.

IMPORTANT RESEARCH NOTE:
Individual symbol integers (0 .. vocab_size - 1) do NOT have manually assigned
English meanings. Their semantics emerge solely through joint neural training
of Agent A (Sender) and Agent B (Receiver).
"""

from __future__ import annotations

# === SAIL MODULE GUIDE ===
# Purpose: Configurable discrete communication vocabulary (V=16, L=4, 16 bits = 2.0 Bytes) and formatting utilities.
# Key Libraries Used:
#   - dataclasses: dataclasses (stdlib) — clean typed configuration and result containers
# =========================


from dataclasses import dataclass
import math
from typing import Sequence

from config import DEFAULT_COMM_CONFIG

DROPPED_SYMBOL_ID: int = -1


@dataclass(frozen=True)
class SymbolicVocabulary:
    """Defines symbol bounds, message length, validation, and size metrics."""

    vocab_size: int = DEFAULT_COMM_CONFIG.vocab_size
    message_length: int = DEFAULT_COMM_CONFIG.message_length

    def __post_init__(self) -> None:
        if self.vocab_size < 2:
            raise ValueError(f"vocab_size must be >= 2, got {self.vocab_size}.")
        if self.message_length < 1:
            raise ValueError(f"message_length must be >= 1, got {self.message_length}.")

    @property
    def bits_per_symbol(self) -> int:
        return int(math.ceil(math.log2(self.vocab_size)))

    @property
    def message_bits(self) -> int:
        return self.message_length * self.bits_per_symbol

    @property
    def message_bytes(self) -> float:
        """Exact information-theoretic payload size in bytes."""
        return self.message_bits / 8.0

    @property
    def total_codebook_capacity(self) -> int:
        return int(self.vocab_size ** self.message_length)

    def validate_message(
        self,
        symbols: Sequence[int],
        allow_dropped: bool = True,
    ) -> None:
        """Raise ValueError if a symbolic sequence has invalid length or out-of-range IDs."""
        if len(symbols) != self.message_length:
            raise ValueError(
                f"Expected message of length {self.message_length}, got {len(symbols)}."
            )
        min_allowed = DROPPED_SYMBOL_ID if allow_dropped else 0
        for pos, sym in enumerate(symbols):
            if not isinstance(sym, int) or isinstance(sym, bool):
                raise ValueError(
                    f"Symbol at position {pos} must be an integer, got {type(sym).__name__}."
                )
            if sym < min_allowed or sym >= self.vocab_size:
                raise ValueError(
                    f"Symbol {sym} at position {pos} is out of valid range "
                    f"[{min_allowed}, {self.vocab_size - 1}]."
                )

    @staticmethod
    def format_message(symbols: Sequence[int]) -> str:
        """Format a symbolic message for clean terminal/log display."""
        formatted = [
            "_" if int(s) == DROPPED_SYMBOL_ID else str(int(s)) for s in symbols
        ]
        return "[" + ", ".join(formatted) + "]"
