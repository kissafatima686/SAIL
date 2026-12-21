"""Learned message decoder wrapping Agent B (ReceiverAgent).

Translates Agent A's symbolic signals into structured threat/risk/device
predictions strictly via Agent B's trained neural weights — NEVER via a
hardcoded or manually invented symbol dictionary.
"""

from __future__ import annotations

# === SAIL MODULE GUIDE ===
# Purpose: Baseline decoders for Method A (Natural Language) and Method B (Manual Codebook) used in 3-way experimental comparisons.
# Key Libraries Used: Internal SAIL modules & Python standard library
# =========================


from typing import Any, Dict, Sequence

from agents.receiver import ReceiverAgent
from communication.vocabulary import SymbolicVocabulary
from config import RISK_DISPLAY_NAMES, THREAT_DISPLAY_NAMES


class MessageDecodingError(ValueError):
    """Raised when an incoming symbolic message cannot be validated or decoded."""


class LearnedMessageDecoder:
    """Validates and decodes discrete symbolic messages using Agent B."""

    def __init__(
        self,
        receiver: ReceiverAgent,
        vocabulary: SymbolicVocabulary | None = None,
    ) -> None:
        self.receiver = receiver
        self.vocabulary = vocabulary or SymbolicVocabulary(
            vocab_size=receiver.vocab_size,
            message_length=receiver.message_length,
        )

    def decode(self, symbols: Sequence[int]) -> Dict[str, Any]:
        """Validate a symbolic message and return Agent B's learned interpretation."""
        try:
            self.vocabulary.validate_message(symbols, allow_dropped=True)
        except ValueError as exc:
            raise MessageDecodingError(f"Invalid symbolic message {list(symbols)}: {exc}") from exc

        prediction = self.receiver.decode_symbols(list(symbols))[0]
        prediction["encoded_message"] = list(symbols)
        prediction["formatted_message"] = self.vocabulary.format_message(symbols)
        prediction["threat_display"] = THREAT_DISPLAY_NAMES[prediction["predicted_threat"]]
        prediction["risk_display"] = RISK_DISPLAY_NAMES[prediction["predicted_risk"]]
        prediction["model_version"] = self.receiver.model_version
        return prediction
