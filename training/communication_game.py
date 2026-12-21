"""Emergent communication game connecting Agent A, Channel, and Agent B.

Also provides leak-free feature assembly for Agent A:
  12 preprocessed event features
  + 1 Isolation Forest anomaly score (out-of-fold on train; fitted on val/test)
  + 6 Random Forest threat probabilities (out-of-fold on train; fitted on val/test)
  = 19 float32 features.
"""

from __future__ import annotations

# === SAIL MODULE GUIDE ===
# Purpose: Prepares 5-fold out-of-fold (OOF) detector signals and runs the joint Oona <-> Dos communication game episodes.
# Key Libraries Used:
#   - numpy: NumPy — fast numerical arrays, synthetic distributions, and pure-NumPy inference
#   - pandas: Pandas — loading, inspecting, and manipulating tabular CSV datasets
#   - torch: PyTorch — deep learning framework for building & training Oona (Sender) and Dos (Receiver) MLPs from scratch
# =========================


from typing import Any, Dict, Optional, Tuple

import numpy as np
import pandas as pd
import torch
from torch.utils.data import DataLoader, TensorDataset

from agents.receiver import ReceiverAgent
from agents.sender import SenderAgent
from communication.channel import CommunicationChannel
from config import RANDOM_SEED
from dataset.preprocessing import FeaturePreprocessor, encode_targets
from detection.anomaly_detector import AnomalyDetector, compute_oof_anomaly_scores
from detection.threat_classifier import (
    ThreatClassifier,
    compute_oof_threat_probabilities,
)
from training.loss import CommunicationLoss
from training.rewards import compute_batch_rewards


def build_agent_a_features(
    df: pd.DataFrame,
    preprocessor: FeaturePreprocessor,
    anomaly_detector: AnomalyDetector,
    threat_classifier: ThreatClassifier,
    use_oof: bool = False,
    n_splits: int = 5,
    seed: int = RANDOM_SEED,
) -> Tuple[np.ndarray, Dict[str, np.ndarray]]:
    """Construct Agent A's 19-dim input matrix and integer target arrays.

    When `use_oof=True` (recommended for train.csv), anomaly scores and threat
    probabilities are computed via 5-fold out-of-fold CV so Agent A never
    overfits to overconfident in-sample Random Forest training predictions.
    """
    x_base = preprocessor.transform(df)
    targets = encode_targets(df)

    if use_oof:
        anom_scores = compute_oof_anomaly_scores(
            x_base, targets["label"], n_splits=n_splits, random_state=seed
        )
        threat_probs = compute_oof_threat_probabilities(
            x_base, targets["threat"], n_splits=n_splits, random_state=seed
        )
    else:
        anom_scores = anomaly_detector.anomaly_scores(x_base)
        threat_probs = threat_classifier.predict_proba(x_base)

    x_agent_a = np.concatenate(
        [x_base, anom_scores.reshape(-1, 1), threat_probs], axis=1
    ).astype(np.float32)
    return x_agent_a, targets


def build_single_event_agent_a_features(
    event: Dict[str, Any],
    preprocessor: FeaturePreprocessor,
    anomaly_detector: AnomalyDetector,
    threat_classifier: ThreatClassifier,
) -> Tuple[np.ndarray, Dict[str, Any], Dict[str, Any]]:
    """Build Agent A's 19-dim feature vector for a single live simulated event."""
    x_base = preprocessor.transform_single_event(event)  # (1, 12)
    anom_info = anomaly_detector.predict_single(x_base)
    clf_info = threat_classifier.predict_single(x_base)

    score_col = np.array([[anom_info["anomaly_score"]]], dtype=np.float32)
    probs_col = np.array([clf_info["threat_probabilities"]], dtype=np.float32)
    x_agent_a = np.concatenate([x_base, score_col, probs_col], axis=1).astype(np.float32)
    return x_agent_a, anom_info, clf_info


def make_dataloader(
    x: np.ndarray,
    targets: Dict[str, np.ndarray],
    batch_size: int = 128,
    shuffle: bool = False,
    seed: int = RANDOM_SEED,
) -> DataLoader:
    """Create a reproducible PyTorch DataLoader for communication training/eval."""
    dataset = TensorDataset(
        torch.from_numpy(np.array(x, dtype=np.float32, copy=True)),
        torch.from_numpy(np.array(targets["threat"], dtype=np.int64, copy=True)),
        torch.from_numpy(np.array(targets["risk"], dtype=np.int64, copy=True)),
        torch.from_numpy(np.array(targets["device"], dtype=np.int64, copy=True)),
    )
    generator = torch.Generator()
    generator.manual_seed(seed)
    return DataLoader(
        dataset,
        batch_size=batch_size,
        shuffle=shuffle,
        generator=generator if shuffle else None,
    )


class CommunicationGame:
    """Orchestrates forward/backward passes and evaluation for Agent A <-> Agent B."""

    def __init__(
        self,
        sender: SenderAgent,
        receiver: ReceiverAgent,
        channel: Optional[CommunicationChannel] = None,
        criterion: Optional[CommunicationLoss] = None,
    ) -> None:
        self.sender = sender
        self.receiver = receiver
        self.channel = channel or CommunicationChannel()
        self.criterion = criterion or CommunicationLoss()

    def play_training_batch(
        self,
        x: torch.Tensor,
        y_threat: torch.Tensor,
        y_risk: torch.Tensor,
        y_device: torch.Tensor,
        temperature: float,
    ) -> Tuple[Dict[str, torch.Tensor], Dict[str, float]]:
        """Run one differentiable Straight-Through Gumbel-Softmax communication step."""
        self.sender.train()
        self.receiver.train()

        sent = self.sender(x, temperature=temperature, hard=True, deterministic=False)
        packet = self.channel.transmit(sent.message_one_hot, sent.symbols)
        rec = self.receiver(packet.message_one_hot)

        losses = self.criterion(
            receiver_out=rec,
            y_threat=y_threat,
            y_risk=y_risk,
            y_device=y_device,
            sender_logits=sent.logits,
        )
        rewards = compute_batch_rewards(rec, y_threat, y_risk, y_device)
        return losses, rewards

    @torch.no_grad()
    def evaluate(self, loader: DataLoader) -> Dict[str, Any]:
        """Evaluate Agent A -> Channel -> Agent B using exact discrete argmax symbols."""
        self.sender.eval()
        self.receiver.eval()

        total_samples = 0
        sum_loss = 0.0
        sum_threat_loss = 0.0
        sum_risk_loss = 0.0
        sum_device_loss = 0.0
        sum_threat_ok = 0.0
        sum_risk_ok = 0.0
        sum_device_ok = 0.0
        sum_joint_ok = 0.0
        unique_messages = set()

        for x, y_t, y_r, y_d in loader:
            bs = int(x.shape[0])
            sent = self.sender(x, deterministic=True)
            packet = self.channel.transmit(sent.message_one_hot, sent.symbols)
            rec = self.receiver(packet.message_one_hot)

            losses = self.criterion(
                receiver_out=rec,
                y_threat=y_t,
                y_risk=y_r,
                y_device=y_d,
                sender_logits=sent.logits,
            )
            rewards = compute_batch_rewards(rec, y_t, y_r, y_d)

            total_samples += bs
            sum_loss += float(losses["total"].item()) * bs
            sum_threat_loss += float(losses["threat"].item()) * bs
            sum_risk_loss += float(losses["risk"].item()) * bs
            sum_device_loss += float(losses["device"].item()) * bs

            sum_threat_ok += rewards["threat_acc"] * bs
            sum_risk_ok += rewards["risk_acc"] * bs
            sum_device_ok += rewards["device_acc"] * bs
            sum_joint_ok += rewards["joint_exact_match"] * bs

            for seq in packet.transmitted_symbols.cpu().tolist():
                unique_messages.add(tuple(seq))

        denom = max(1, total_samples)
        threat_acc = sum_threat_ok / denom
        risk_acc = sum_risk_ok / denom
        device_acc = sum_device_ok / denom
        joint_acc = sum_joint_ok / denom

        return {
            "loss": sum_loss / denom,
            "threat_loss": sum_threat_loss / denom,
            "risk_loss": sum_risk_loss / denom,
            "device_loss": sum_device_loss / denom,
            "threat_acc": threat_acc,
            "risk_acc": risk_acc,
            "device_acc": device_acc,
            "joint_exact_match": joint_acc,
            "mean_accuracy": (threat_acc + risk_acc + device_acc) / 3.0,
            "unique_messages": len(unique_messages),
            "samples": total_samples,
        }
