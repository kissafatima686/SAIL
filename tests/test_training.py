"""Unit tests for Chunk 12: Emergent communication loss, rewards, and joint training."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import torch

from agents.receiver import ReceiverOutput
from config import CommunicationConfig, DEVICE_LIST, RISK_LEVELS, THREAT_TYPES
from training.loss import CommunicationLoss
from training.rewards import compute_batch_rewards
from training.train_agents import train_agents_from_arrays


def test_communication_loss_and_length_regularization() -> None:
    out = ReceiverOutput(
        threat_logits=torch.randn(8, len(THREAT_TYPES), requires_grad=True),
        risk_logits=torch.randn(8, len(RISK_LEVELS), requires_grad=True),
        device_logits=torch.randn(8, len(DEVICE_LIST), requires_grad=True),
    )
    yt = torch.randint(0, len(THREAT_TYPES), (8,))
    yr = torch.randint(0, len(RISK_LEVELS), (8,))
    yd = torch.randint(0, len(DEVICE_LIST), (8,))
    sender_logits = torch.randn(8, 4, 16, requires_grad=True)

    crit_base = CommunicationLoss(length_reg_weight=0.0)
    crit_reg = CommunicationLoss(length_reg_weight=0.1)

    res_base = crit_base(out, yt, yr, yd, sender_logits)
    res_reg = crit_reg(out, yt, yr, yd, sender_logits)

    assert res_base["length_reg"].item() == 0.0
    assert res_reg["length_reg"].item() > 0.0
    assert res_reg["total"].item() > res_base["total"].item()


def test_compute_batch_rewards_exact_match() -> None:
    out = ReceiverOutput(
        threat_logits=torch.tensor([[10.0, 0.0, 0.0, 0.0, 0.0, 0.0], [0.0, 10.0, 0.0, 0.0, 0.0, 0.0]]),
        risk_logits=torch.tensor([[10.0, 0.0, 0.0, 0.0], [0.0, 0.0, 10.0, 0.0]]),
        device_logits=torch.tensor([[10.0, 0.0, 0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 10.0, 0.0]]),
    )
    rewards = compute_batch_rewards(
        out,
        y_threat=torch.tensor([0, 1]),
        y_risk=torch.tensor([0, 2]),
        y_device=torch.tensor([0, 4]),  # second device intentionally wrong
    )
    assert rewards["threat_acc"] == 1.0
    assert rewards["risk_acc"] == 1.0
    assert rewards["device_acc"] == 0.5
    assert rewards["joint_exact_match"] == 0.5


def test_joint_training_improves_over_untrained_baseline(tmp_path: Path) -> None:
    # Build a small learnable synthetic dataset where features encode (threat, risk, device)
    rng = np.random.default_rng(42)
    n_train, n_val = 400, 120

    def make_batch(n: int):
        yt = rng.integers(0, len(THREAT_TYPES), size=n)
        yr = rng.integers(0, len(RISK_LEVELS), size=n)
        yd = rng.integers(0, len(DEVICE_LIST), size=n)
        x = np.zeros((n, 19), dtype=np.float32)
        for i in range(n):
            x[i, yt[i]] = 1.0
            x[i, 6 + yr[i]] = 1.0
            x[i, 10 + yd[i]] = 1.0
        x += rng.normal(0.0, 0.05, size=x.shape).astype(np.float32)
        return x, {"threat": yt, "risk": yr, "device": yd}

    x_tr, t_tr = make_batch(n_train)
    x_va, t_va = make_batch(n_val)

    cfg = CommunicationConfig(
        vocab_size=16,
        message_length=4,
        hidden_dim=64,
        embedding_dim=32,
        epochs=25,
        early_stopping_patience=10,
        batch_size=64,
        learning_rate=3e-3,
        seed=42,
    )

    summary = train_agents_from_arrays(
        x_train=x_tr,
        t_train=t_tr,
        x_val=x_va,
        t_val=t_va,
        cfg=cfg,
        sender_path=tmp_path / "sender.pt",
        receiver_path=tmp_path / "receiver.pt",
        history_path=tmp_path / "history.json",
        curves_path=tmp_path / "curves.png",
        verbose=False,
    )

    assert (tmp_path / "sender.pt").is_file()
    assert (tmp_path / "receiver.pt").is_file()
    assert (tmp_path / "history.json").is_file()
    assert (tmp_path / "curves.png").is_file()

    assert summary["best_validation"]["loss"] < summary["untrained_validation"]["loss"]
    assert summary["best_validation"]["mean_accuracy"] > summary["untrained_validation"]["mean_accuracy"] + 0.30
