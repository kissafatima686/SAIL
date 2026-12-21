"""Joint emergent communication training script for SAIL (Agent A & Agent B).

Trains SenderAgent and ReceiverAgent from randomly initialized PyTorch weights
using Straight-Through Gumbel-Softmax with temperature annealing and
validation-based early stopping.

IMPORTANT:
- Validation split (validation.csv) is used ONLY for model selection & early stopping.
- Test split (test.csv) is NEVER touched during training.

Usage:
    python -m training.train_agents
"""

from __future__ import annotations

# === SAIL MODULE GUIDE ===
# Purpose: Full 60-epoch PyTorch joint training loop with Gumbel-Softmax temperature annealing (2.0->0.5), validation checkpointing, and learning curves.
# Key Libraries Used:
#   - json: json (stdlib) — reading/writing structured JSON reports and append-only JSONL audit logs
#   - pathlib: pathlib (stdlib) — cross-platform file and directory path handling
#   - time: time (stdlib) — measuring training duration and communication latency
#   - matplotlib: Matplotlib — generating evaluation plots, confusion matrices, and training curves
#   - numpy: NumPy — fast numerical arrays, synthetic distributions, and pure-NumPy inference
#   - torch: PyTorch — deep learning framework for building & training Oona (Sender) and Dos (Receiver) MLPs from scratch
# =========================


import copy
import json
import os
from pathlib import Path
import time
from typing import Any, Dict, List, Optional

from config import (
    CommunicationConfig,
    DEFAULT_COMM_CONFIG,
    MODELS_DIR,
    PROJECT_ROOT,
    RESULTS_DIR,
    ensure_directories,
)

os.environ.setdefault("MPLCONFIGDIR", str(PROJECT_ROOT / ".mplconfig"))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch

from agents.receiver import DEFAULT_RECEIVER_PATH, ReceiverAgent
from agents.sender import DEFAULT_SENDER_PATH, SenderAgent
from communication.channel import CommunicationChannel
from communication.noise import ChannelNoiseConfig
from communication.vocabulary import SymbolicVocabulary
from dataset.preprocessing import FeaturePreprocessor, load_splits
from detection.anomaly_detector import AnomalyDetector
from detection.threat_classifier import ThreatClassifier
from training.communication_game import (
    CommunicationGame,
    build_agent_a_features,
    make_dataloader,
)
from training.loss import CommunicationLoss

DEFAULT_TRAINING_HISTORY_PATH: Path = RESULTS_DIR / "training_history.json"
DEFAULT_TRAINING_CURVES_PATH: Path = RESULTS_DIR / "training_curves.png"


def set_global_seed(seed: int) -> None:
    np.random.seed(seed)
    torch.manual_seed(seed)


def plot_training_curves(
    history: List[Dict[str, Any]],
    save_path: Path = DEFAULT_TRAINING_CURVES_PATH,
) -> Path:
    """Save 2-panel Matplotlib plot showing loss and receiver validation accuracies."""
    save_path.parent.mkdir(parents=True, exist_ok=True)
    epochs = [h["epoch"] for h in history]
    train_loss = [h["train_loss"] for h in history]
    val_loss = [h["val_loss"] for h in history]
    val_threat = [h["val_threat_acc"] for h in history]
    val_risk = [h["val_risk_acc"] for h in history]
    val_device = [h["val_device_acc"] for h in history]
    val_joint = [h["val_joint_exact_match"] for h in history]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.8), dpi=150)

    ax1.plot(epochs, train_loss, label="Train Loss", color="#1f77b4", linewidth=2)
    ax1.plot(epochs, val_loss, label="Validation Loss", color="#d62728", linewidth=2)
    ax1.set_xlabel("Epoch")
    ax1.set_ylabel("Communication Loss")
    ax1.set_title("Emergent Communication Loss")
    ax1.legend()
    ax1.grid(alpha=0.3)

    ax2.plot(epochs, val_threat, label="Threat Acc", linewidth=1.8)
    ax2.plot(epochs, val_risk, label="Risk Acc", linewidth=1.8)
    ax2.plot(epochs, val_device, label="Device Acc", linewidth=1.8)
    ax2.plot(epochs, val_joint, label="Joint Exact Match", linewidth=2.2, linestyle="--", color="black")
    ax2.set_xlabel("Epoch")
    ax2.set_ylabel("Validation Accuracy")
    ax2.set_ylim(0.0, 1.05)
    ax2.set_title("Agent B Receiver Reconstruction Accuracy")
    ax2.legend()
    ax2.grid(alpha=0.3)

    plt.tight_layout()
    fig.savefig(save_path)
    plt.close(fig)
    return save_path


def train_communication_agents(
    cfg: CommunicationConfig = DEFAULT_COMM_CONFIG,
    sender_path: Optional[Path] = None,
    receiver_path: Optional[Path] = None,
    history_path: Optional[Path] = None,
    curves_path: Optional[Path] = None,
    verbose: bool = True,
) -> Dict[str, Any]:
    """Train Agent A and Agent B jointly on train.csv with validation early stopping."""
    ensure_directories()
    set_global_seed(cfg.seed)

    train_df, val_df, _ = load_splits()  # test_df intentionally NOT loaded here
    preprocessor = FeaturePreprocessor.load()
    anomaly_detector = AnomalyDetector.load()
    threat_classifier = ThreatClassifier.load()

    if verbose:
        print("Building leak-free Agent A features (5-fold OOF detector signals on train)...")
    x_train, t_train = build_agent_a_features(
        train_df,
        preprocessor=preprocessor,
        anomaly_detector=anomaly_detector,
        threat_classifier=threat_classifier,
        use_oof=True,
        seed=cfg.seed,
    )
    x_val, t_val = build_agent_a_features(
        val_df,
        preprocessor=preprocessor,
        anomaly_detector=anomaly_detector,
        threat_classifier=threat_classifier,
        use_oof=False,
        seed=cfg.seed,
    )

    return train_agents_from_arrays(
        x_train=x_train,
        t_train=t_train,
        x_val=x_val,
        t_val=t_val,
        cfg=cfg,
        sender_path=sender_path or DEFAULT_SENDER_PATH,
        receiver_path=receiver_path or DEFAULT_RECEIVER_PATH,
        history_path=history_path or DEFAULT_TRAINING_HISTORY_PATH,
        curves_path=curves_path or DEFAULT_TRAINING_CURVES_PATH,
        verbose=verbose,
    )


def train_agents_from_arrays(
    x_train: np.ndarray,
    t_train: Dict[str, np.ndarray],
    x_val: np.ndarray,
    t_val: Dict[str, np.ndarray],
    cfg: CommunicationConfig = DEFAULT_COMM_CONFIG,
    sender_path: Optional[Path] = None,
    receiver_path: Optional[Path] = None,
    history_path: Optional[Path] = None,
    curves_path: Optional[Path] = None,
    verbose: bool = True,
) -> Dict[str, Any]:
    """Core reusable joint training loop operating on prepared numpy arrays."""
    set_global_seed(cfg.seed)
    input_dim = int(x_train.shape[1])

    train_loader = make_dataloader(
        x_train, t_train, batch_size=cfg.batch_size, shuffle=True, seed=cfg.seed
    )
    val_loader = make_dataloader(
        x_val, t_val, batch_size=cfg.batch_size, shuffle=False, seed=cfg.seed
    )

    vocab = SymbolicVocabulary(vocab_size=cfg.vocab_size, message_length=cfg.message_length)
    channel = CommunicationChannel(
        vocabulary=vocab,
        noise_config=ChannelNoiseConfig(
            corruption_rate=cfg.corruption_rate,
            dropout_rate=cfg.dropout_rate,
            seed=cfg.seed,
        ),
    )

    sender = SenderAgent(
        input_dim=input_dim,
        vocab_size=cfg.vocab_size,
        message_length=cfg.message_length,
        hidden_dim=cfg.hidden_dim,
        dropout=cfg.dropout,
        model_version=cfg.model_version,
    )
    receiver = ReceiverAgent(
        vocab_size=cfg.vocab_size,
        message_length=cfg.message_length,
        embedding_dim=cfg.embedding_dim,
        hidden_dim=cfg.hidden_dim,
        dropout=cfg.dropout,
        model_version=cfg.model_version,
    )

    criterion = CommunicationLoss(length_reg_weight=cfg.length_reg_weight)
    game = CommunicationGame(
        sender=sender, receiver=receiver, channel=channel, criterion=criterion
    )

    optimizer = torch.optim.AdamW(
        list(sender.parameters()) + list(receiver.parameters()),
        lr=cfg.learning_rate,
        weight_decay=cfg.weight_decay,
    )

    # Measure untrained random-weight baseline on validation before Epoch 1
    untrained_val = game.evaluate(val_loader)
    if verbose:
        print(
            f"Untrained Baseline (Val) | Loss={untrained_val['loss']:.4f} | "
            f"Threat={untrained_val['threat_acc']:.4f} | Risk={untrained_val['risk_acc']:.4f} | "
            f"Device={untrained_val['device_acc']:.4f} | Joint={untrained_val['joint_exact_match']:.4f}"
        )

    start_time = time.perf_counter()
    best_val_loss = float("inf")
    best_epoch = 0
    best_sender_state = copy.deepcopy(sender.state_dict())
    best_receiver_state = copy.deepcopy(receiver.state_dict())
    best_val_metrics = dict(untrained_val)
    epochs_without_improvement = 0
    history: List[Dict[str, Any]] = []

    for epoch in range(1, cfg.epochs + 1):
        temperature = max(
            cfg.temperature_end,
            cfg.temperature_start * (cfg.temperature_decay ** (epoch - 1)),
        )

        train_loss_sum = 0.0
        train_joint_sum = 0.0
        train_samples = 0

        for x_b, yt_b, yr_b, yd_b in train_loader:
            optimizer.zero_grad()
            losses, rewards = game.play_training_batch(
                x_b, yt_b, yr_b, yd_b, temperature=temperature
            )
            losses["total"].backward()
            torch.nn.utils.clip_grad_norm_(
                list(sender.parameters()) + list(receiver.parameters()), max_norm=2.0
            )
            optimizer.step()

            bs = int(x_b.shape[0])
            train_samples += bs
            train_loss_sum += float(losses["total"].item()) * bs
            train_joint_sum += rewards["joint_exact_match"] * bs

        train_loss = train_loss_sum / max(1, train_samples)
        train_joint = train_joint_sum / max(1, train_samples)
        val_metrics = game.evaluate(val_loader)

        record = {
            "epoch": epoch,
            "temperature": round(temperature, 4),
            "train_loss": round(train_loss, 5),
            "train_joint_exact_match": round(train_joint, 5),
            "val_loss": round(val_metrics["loss"], 5),
            "val_threat_acc": round(val_metrics["threat_acc"], 5),
            "val_risk_acc": round(val_metrics["risk_acc"], 5),
            "val_device_acc": round(val_metrics["device_acc"], 5),
            "val_joint_exact_match": round(val_metrics["joint_exact_match"], 5),
            "val_unique_messages": int(val_metrics["unique_messages"]),
        }
        history.append(record)

        if val_metrics["loss"] < best_val_loss - 1e-4:
            best_val_loss = val_metrics["loss"]
            best_epoch = epoch
            best_sender_state = copy.deepcopy(sender.state_dict())
            best_receiver_state = copy.deepcopy(receiver.state_dict())
            best_val_metrics = dict(val_metrics)
            epochs_without_improvement = 0
        else:
            epochs_without_improvement += 1

        if verbose and (epoch == 1 or epoch % 5 == 0 or epoch == cfg.epochs):
            print(
                f"Epoch {epoch:02d}/{cfg.epochs} (tau={temperature:.2f}) | "
                f"TrainLoss={train_loss:.4f} | ValLoss={val_metrics['loss']:.4f} | "
                f"Val(T={val_metrics['threat_acc']:.3f}, R={val_metrics['risk_acc']:.3f}, "
                f"D={val_metrics['device_acc']:.3f}, Joint={val_metrics['joint_exact_match']:.3f}) | "
                f"UniqueMsgs={val_metrics['unique_messages']}"
            )

        if epochs_without_improvement >= cfg.early_stopping_patience:
            if verbose:
                print(
                    f"Early stopping triggered at epoch {epoch} "
                    f"(best epoch={best_epoch}, best val_loss={best_val_loss:.4f})."
                )
            break

    elapsed_sec = time.perf_counter() - start_time

    # Restore best validation weights before saving
    sender.load_state_dict(best_sender_state)
    receiver.load_state_dict(best_receiver_state)
    sender.eval()
    receiver.eval()

    saved_sender = sender.save_checkpoint(sender_path) if sender_path else None
    saved_receiver = receiver.save_checkpoint(receiver_path) if receiver_path else None
    saved_curves = (
        plot_training_curves(history, curves_path) if curves_path else None
    )

    summary: Dict[str, Any] = {
        "model_version": cfg.model_version,
        "seed": cfg.seed,
        "config": {
            "vocab_size": cfg.vocab_size,
            "message_length": cfg.message_length,
            "hidden_dim": cfg.hidden_dim,
            "embedding_dim": cfg.embedding_dim,
            "epochs_configured": cfg.epochs,
            "epochs_run": len(history),
            "best_epoch": best_epoch,
            "batch_size": cfg.batch_size,
            "learning_rate": cfg.learning_rate,
            "temperature_start": cfg.temperature_start,
            "temperature_end": cfg.temperature_end,
            "corruption_rate": cfg.corruption_rate,
            "dropout_rate": cfg.dropout_rate,
        },
        "training_time_seconds": round(elapsed_sec, 2),
        "untrained_validation": untrained_val,
        "best_validation": best_val_metrics,
        "checkpoints": {
            "sender": str(saved_sender) if saved_sender else None,
            "receiver": str(saved_receiver) if saved_receiver else None,
            "curves_plot": str(saved_curves) if saved_curves else None,
        },
        "history": history,
    }

    if history_path is not None:
        history_path.parent.mkdir(parents=True, exist_ok=True)
        with history_path.open("w", encoding="utf-8") as fh:
            json.dump(summary, fh, indent=2)
        summary["history_path"] = str(history_path)

    return summary


def main() -> None:
    summary = train_communication_agents(verbose=True)
    bv = summary["best_validation"]
    uv = summary["untrained_validation"]
    print("\nSAIL Emergent Communication Training Complete!")
    print(f"  Training time: {summary['training_time_seconds']:.2f}s (best epoch {summary['config']['best_epoch']})")
    print(
        f"  Untrained Val -> Threat={uv['threat_acc']:.4f}, Risk={uv['risk_acc']:.4f}, "
        f"Device={uv['device_acc']:.4f}, Joint={uv['joint_exact_match']:.4f}"
    )
    print(
        f"  Trained Val   -> Threat={bv['threat_acc']:.4f}, Risk={bv['risk_acc']:.4f}, "
        f"Device={bv['device_acc']:.4f}, Joint={bv['joint_exact_match']:.4f} "
        f"(Unique symbols used: {bv['unique_messages']})"
    )
    print(f"  Sender ckpt:   {summary['checkpoints']['sender']}")
    print(f"  Receiver ckpt: {summary['checkpoints']['receiver']}")
    print(f"  History JSON:  {summary.get('history_path')}")
    print(f"  Curves PNG:    {summary['checkpoints']['curves_plot']}")


if __name__ == "__main__":
    main()
