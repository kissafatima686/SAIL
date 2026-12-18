"""Unit tests for Chunk 9: Agent A (SenderAgent) neural network."""

from __future__ import annotations

from pathlib import Path

import pytest
import torch

from agents.sender import DEFAULT_SENDER_INPUT_DIM, SenderAgent


def test_sender_output_shapes_and_discrete_validity() -> None:
    torch.manual_seed(42)
    sender = SenderAgent(
        input_dim=DEFAULT_SENDER_INPUT_DIM,
        vocab_size=16,
        message_length=4,
        hidden_dim=64,
    )
    x = torch.randn(10, DEFAULT_SENDER_INPUT_DIM)

    sender.train()
    out_train = sender(x, temperature=1.5, hard=True)
    assert out_train.message_one_hot.shape == (10, 4, 16)
    assert out_train.symbols.shape == (10, 4)
    assert out_train.logits.shape == (10, 4, 16)
    # Forward pass must be strictly discrete one-hot (0s and a single 1 per slot)
    assert torch.allclose(out_train.message_one_hot.sum(dim=-1), torch.ones(10, 4))
    assert torch.all((out_train.message_one_hot == 0.0) | (out_train.message_one_hot == 1.0))
    assert out_train.symbols.min().item() >= 0
    assert out_train.symbols.max().item() < 16


def test_sender_straight_through_gumbel_gradient_flow() -> None:
    torch.manual_seed(7)
    sender = SenderAgent(input_dim=19, vocab_size=12, message_length=3, hidden_dim=32)
    sender.train()
    x = torch.randn(8, 19)

    out = sender(x, temperature=1.0, hard=True)
    # Simulate a downstream receiver linear projection consuming ONLY message_one_hot
    dummy_receiver_weight = torch.randn(3 * 12, 6)
    pred = out.message_one_hot.reshape(8, -1) @ dummy_receiver_weight
    loss = (pred ** 2).mean()
    loss.backward()

    first_layer = sender.encoder[0]
    assert first_layer.weight.grad is not None
    assert torch.isfinite(first_layer.weight.grad).all()
    assert first_layer.weight.grad.abs().sum().item() > 0.0


def test_sender_eval_mode_is_deterministic() -> None:
    torch.manual_seed(99)
    sender = SenderAgent(input_dim=19, vocab_size=16, message_length=4)
    x = torch.randn(5, 19)

    syms_1 = sender.encode_to_symbols(x)
    syms_2 = sender.encode_to_symbols(x)
    assert syms_1 == syms_2
    assert len(syms_1) == 5 and all(len(s) == 4 for s in syms_1)


def test_sender_checkpoint_save_and_load_roundtrip(tmp_path: Path) -> None:
    torch.manual_seed(13)
    sender = SenderAgent(input_dim=19, vocab_size=8, message_length=3, hidden_dim=48)
    x = torch.randn(6, 19)
    expected = sender.encode_to_symbols(x)

    ckpt = tmp_path / "sender.pt"
    sender.save_checkpoint(ckpt)
    loaded = SenderAgent.load_checkpoint(ckpt)

    assert loaded.vocab_size == 8
    assert loaded.message_length == 3
    assert loaded.hidden_dim == 48
    assert loaded.encode_to_symbols(x) == expected


def test_sender_rejects_wrong_input_dim() -> None:
    sender = SenderAgent(input_dim=19)
    with pytest.raises(ValueError):
        sender(torch.randn(4, 12))
