"""Unit tests for Chunk 13: AgentManager & learned protocol understanding."""

from __future__ import annotations

import pytest

from agents.agent_manager import AgentManager, verify_learned_protocol_on_test
from communication.decoder import MessageDecodingError


def test_agent_manager_loads_checkpoints_and_understands_learned_messages() -> None:
    summary = verify_learned_protocol_on_test(n_samples=200, show_examples=5)

    assert summary["samples_tested"] == 200
    assert summary["threat_accuracy"] > 0.95
    assert summary["device_accuracy"] > 0.95
    assert summary["risk_accuracy"] > 0.80
    assert summary["joint_exact_match"] > 0.80
    # Trained Agent B must dramatically outperform an untrained random receiver
    assert summary["joint_exact_match"] > summary["untrained_receiver_joint_match"] + 0.60
    assert summary["unique_messages_observed"] > 20


def test_agent_manager_manual_symbol_decoding() -> None:
    manager = AgentManager.from_checkpoints()
    decoded = manager.decode_manual_symbols([3, 8, 1, 6])
    assert decoded["encoded_message"] == [3, 8, 1, 6]
    assert 0.0 <= decoded["overall_confidence"] <= 1.0

    with pytest.raises(MessageDecodingError):
        manager.decode_manual_symbols([99, 0, 0, 0])
