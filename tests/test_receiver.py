"""Unit tests for Chunk 10: Agent B (ReceiverAgent) and strict information isolation."""

from __future__ import annotations

import inspect
from pathlib import Path

import pytest
import torch
import torch.nn.functional as F

from agents.receiver import ReceiverAgent
from agents.sender import DEFAULT_SENDER_INPUT_DIM, SenderAgent
from config import DEVICE_LIST, RISK_LEVELS, THREAT_TYPES


def test_receiver_multi_head_output_shapes() -> None:
    torch.manual_seed(42)
    receiver = ReceiverAgent(vocab_size=16, message_length=4, embedding_dim=32, hidden_dim=64)
    symbols = torch.randint(0, 16, (10, 4))
    out = receiver.forward_from_symbols(symbols)

    assert out.threat_logits.shape == (10, len(THREAT_TYPES))
    assert out.risk_logits.shape == (10, len(RISK_LEVELS))
    assert out.device_logits.shape == (10, len(DEVICE_LIST))


def test_receiver_enforces_strict_information_isolation() -> None:
    """Agent B must ONLY accept symbolic messages, never raw event feature tensors."""
    sig = inspect.signature(ReceiverAgent.forward)
    params = list(sig.parameters.keys())
    assert params == ["self", "message_one_hot"]

    receiver = ReceiverAgent(vocab_size=16, message_length=4)

    # Passing a 2D event feature matrix (e.g., shape (8, 19)) must raise ValueError
    raw_event_features = torch.randn(8, DEFAULT_SENDER_INPUT_DIM)
    with pytest.raises(ValueError):
        receiver(raw_event_features)

    # Wrong symbol dimensions must also be rejected
    with pytest.raises(ValueError):
        receiver(torch.randn(8, 3, 16))


def test_receiver_handles_dropped_symbols_gracefully() -> None:
    receiver = ReceiverAgent(vocab_size=16, message_length=4)
    # -1 indicates a symbol slot dropped by a noisy communication channel
    symbols_with_dropout = torch.tensor([[3, -1, 1, 6], [-1, -1, 0, 15]], dtype=torch.long)
    out = receiver.forward_from_symbols(symbols_with_dropout)
    assert torch.isfinite(out.threat_logits).all()
    assert torch.isfinite(out.risk_logits).all()
    assert torch.isfinite(out.device_logits).all()

    decoded = receiver.decode_symbols([3, -1, 1, 6])
    assert len(decoded) == 1
    assert decoded[0]["predicted_threat"] in THREAT_TYPES
    assert decoded[0]["predicted_risk"] in RISK_LEVELS
    assert decoded[0]["predicted_device"] in DEVICE_LIST
    assert 0.0 <= decoded[0]["overall_confidence"] <= 1.0


def test_joint_sender_receiver_gradient_flow_through_discrete_channel() -> None:
    torch.manual_seed(7)
    sender = SenderAgent(input_dim=19, vocab_size=16, message_length=4, hidden_dim=32)
    receiver = ReceiverAgent(vocab_size=16, message_length=4, embedding_dim=16, hidden_dim=32)
    sender.train()
    receiver.train()

    x = torch.randn(16, 19)
    y_threat = torch.randint(0, len(THREAT_TYPES), (16,))
    y_risk = torch.randint(0, len(RISK_LEVELS), (16,))
    y_device = torch.randint(0, len(DEVICE_LIST), (16,))

    sent = sender(x, temperature=1.2, hard=True)
    rec = receiver(sent.message_one_hot)

    loss = (
        F.cross_entropy(rec.threat_logits, y_threat)
        + F.cross_entropy(rec.risk_logits, y_risk)
        + F.cross_entropy(rec.device_logits, y_device)
    )
    loss.backward()

    # Both receiver AND sender (first encoder layer) must receive non-zero finite gradients
    assert receiver.symbol_embedding.weight.grad is not None
    assert receiver.symbol_embedding.weight.grad.abs().sum().item() > 0.0
    assert sender.encoder[0].weight.grad is not None
    assert sender.encoder[0].weight.grad.abs().sum().item() > 0.0


def test_receiver_checkpoint_save_and_load_roundtrip(tmp_path: Path) -> None:
    torch.manual_seed(21)
    receiver = ReceiverAgent(vocab_size=10, message_length=3, embedding_dim=16, hidden_dim=32)
    syms = [[1, 4, 9], [0, 2, 7]]
    expected = receiver.decode_symbols(syms)

    ckpt = tmp_path / "receiver.pt"
    receiver.save_checkpoint(ckpt)
    loaded = ReceiverAgent.load_checkpoint(ckpt)

    assert loaded.vocab_size == 10
    assert loaded.message_length == 3
    assert loaded.decode_symbols(syms) == expected
