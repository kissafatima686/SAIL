"""Robustness and unseen-combination generalization experiments for SAIL.

Implements Section 13 of the Master Specification:
  1. Symbol corruption robustness sweep (0%, 10%, 25%, 50%)
  2. Symbol dropout robustness sweep (0%, 10%, 25%, 50%)
  3. Unseen-combination generalization experiment (holding out 6 specific
     (threat_type, risk_level, device_id) tuples from training & validation,
     then testing zero-shot accuracy on those unseen combinations)
  4. Message-length ablation (L = 2, 3, 4)
"""

from __future__ import annotations

# === SAIL MODULE GUIDE ===
# Purpose: Tests zero-shot generalization by excluding 6 (threat, risk, device) combinations from training and evaluating on unseen tuples.
# Key Libraries Used:
#   - numpy: NumPy — fast numerical arrays, synthetic distributions, and pure-NumPy inference
#   - pandas: Pandas — loading, inspecting, and manipulating tabular CSV datasets
#   - pathlib: pathlib (stdlib) — cross-platform file and directory path handling
# =========================


from typing import Any, Dict, List, Sequence, Set, Tuple

import numpy as np
import pandas as pd

from agents.receiver import ReceiverAgent
from agents.sender import SenderAgent
from config import CommunicationConfig, RANDOM_SEED
from dataset.preprocessing import FeaturePreprocessor
from detection.anomaly_detector import AnomalyDetector
from detection.threat_classifier import ThreatClassifier
from evaluation.communication_metrics import (
    evaluate_emergent_protocol,
    evaluate_manual_codebook_baseline,
)
from training.communication_game import build_agent_a_features
from training.train_agents import train_agents_from_arrays

# 6 held-out (threat_type, risk_level, device_id) combinations excluded during
# the generalization experiment to test compositional vs. memorized protocols.
HOLDOUT_COMBINATIONS: Set[Tuple[str, str, str]] = {
    ("unusual_traffic", "high", "PC-04"),
    ("login_anomaly", "critical", "SRV-01"),
    ("unusual_data_transfer", "high", "PC-02"),
    ("suspicious_access", "medium", "PC-03"),
    ("suspicious_connection", "critical", "PC-01"),
    ("unusual_traffic", "medium", "SRV-01"),
}


def run_noise_robustness_sweep(
    sender: SenderAgent,
    receiver: ReceiverAgent,
    x_test_agent_a: np.ndarray,
    test_targets: Dict[str, np.ndarray],
    test_pred_t: np.ndarray,
    test_pred_r: np.ndarray,
    rates: Sequence[float] = (0.0, 0.10, 0.25, 0.50),
    seed: int = RANDOM_SEED,
) -> Dict[str, Any]:
    """Compare emergent and manual symbolic protocols under symbol corruption & dropout."""
    corruption_emergent: List[Dict[str, Any]] = []
    corruption_manual: List[Dict[str, Any]] = []
    dropout_emergent: List[Dict[str, Any]] = []
    dropout_manual: List[Dict[str, Any]] = []

    for rate in rates:
        em_c = evaluate_emergent_protocol(
            sender, receiver, x_test_agent_a, test_targets,
            corruption_rate=rate, dropout_rate=0.0, seed=seed,
        )
        em_c["noise_rate"] = rate
        corruption_emergent.append(em_c)

        mb_c = evaluate_manual_codebook_baseline(
            test_pred_t, test_pred_r, test_targets["device"],
            test_targets["threat"], test_targets["risk"],
            corruption_rate=rate, dropout_rate=0.0, seed=seed,
        )
        mb_c["noise_rate"] = rate
        corruption_manual.append(mb_c)

        em_d = evaluate_emergent_protocol(
            sender, receiver, x_test_agent_a, test_targets,
            corruption_rate=0.0, dropout_rate=rate, seed=seed,
        )
        em_d["noise_rate"] = rate
        dropout_emergent.append(em_d)

        mb_d = evaluate_manual_codebook_baseline(
            test_pred_t, test_pred_r, test_targets["device"],
            test_targets["threat"], test_targets["risk"],
            corruption_rate=0.0, dropout_rate=rate, seed=seed,
        )
        mb_d["noise_rate"] = rate
        dropout_manual.append(mb_d)

    return {
        "rates": list(rates),
        "corruption": {
            "emergent": corruption_emergent,
            "manual_codebook": corruption_manual,
        },
        "dropout": {
            "emergent": dropout_emergent,
            "manual_codebook": dropout_manual,
        },
    }


def _combo_mask(df: pd.DataFrame, holdout: Set[Tuple[str, str, str]]) -> np.ndarray:
    combos = list(zip(df["threat_type"], df["risk_level"], df["device_id"]))
    return np.array([c in holdout for c in combos], dtype=bool)


def run_unseen_combination_generalization(
    train_df: pd.DataFrame,
    val_df: pd.DataFrame,
    test_df: pd.DataFrame,
    preprocessor: FeaturePreprocessor,
    anomaly_detector: AnomalyDetector,
    threat_classifier: ThreatClassifier,
    holdout: Set[Tuple[str, str, str]] = HOLDOUT_COMBINATIONS,
    epochs: int = 35,
    seed: int = RANDOM_SEED,
) -> Dict[str, Any]:
    """Train fresh agents excluding `holdout` combinations, then test seen vs. unseen."""
    train_seen_df = train_df.loc[~_combo_mask(train_df, holdout)].reset_index(drop=True)
    val_seen_df = val_df.loc[~_combo_mask(val_df, holdout)].reset_index(drop=True)

    test_unseen_mask = _combo_mask(test_df, holdout)
    test_seen_df = test_df.loc[~test_unseen_mask].reset_index(drop=True)
    test_unseen_df = test_df.loc[test_unseen_mask].reset_index(drop=True)

    x_tr, t_tr = build_agent_a_features(
        train_seen_df, preprocessor, anomaly_detector, threat_classifier, use_oof=False, seed=seed
    )
    x_va, t_va = build_agent_a_features(
        val_seen_df, preprocessor, anomaly_detector, threat_classifier, use_oof=False, seed=seed
    )
    x_te_seen, t_te_seen = build_agent_a_features(
        test_seen_df, preprocessor, anomaly_detector, threat_classifier, use_oof=False, seed=seed
    )
    x_te_unseen, t_te_unseen = build_agent_a_features(
        test_unseen_df, preprocessor, anomaly_detector, threat_classifier, use_oof=False, seed=seed
    )

    cfg = CommunicationConfig(
        vocab_size=16,
        message_length=4,
        hidden_dim=64,
        embedding_dim=32,
        epochs=epochs,
        early_stopping_patience=10,
        seed=seed,
        model_version="sail-generalization-holdout",
    )

    # Train in-memory by passing None for checkpoint paths, then load best weights directly
    import tempfile
    from pathlib import Path

    with tempfile.TemporaryDirectory() as tmpdir:
        s_path = Path(tmpdir) / "gen_sender.pt"
        r_path = Path(tmpdir) / "gen_receiver.pt"
        train_summary = train_agents_from_arrays(
            x_train=x_tr,
            t_train=t_tr,
            x_val=x_va,
            t_val=t_va,
            cfg=cfg,
            sender_path=s_path,
            receiver_path=r_path,
            verbose=False,
        )
        gen_sender = SenderAgent.load_checkpoint(s_path)
        gen_receiver = ReceiverAgent.load_checkpoint(r_path)

    seen_metrics = evaluate_emergent_protocol(
        gen_sender, gen_receiver, x_te_seen, t_te_seen, seed=seed
    )
    unseen_metrics = evaluate_emergent_protocol(
        gen_sender, gen_receiver, x_te_unseen, t_te_unseen, seed=seed
    )

    return {
        "holdout_combinations": [list(c) for c in sorted(holdout)],
        "train_seen_count": len(train_seen_df),
        "test_seen_count": len(test_seen_df),
        "test_unseen_count": len(test_unseen_df),
        "training_time_seconds": train_summary["training_time_seconds"],
        "seen_test_metrics": seen_metrics,
        "unseen_test_metrics": unseen_metrics,
        "limitation_note": (
            "Generalization to unseen (threat, risk, device) combinations tests "
            "whether the emergent language is compositional rather than memorized. "
            "A gap between seen and unseen joint accuracy is expected in vanilla "
            "Gumbel-Softmax agents without compositional bottlenecks."
        ),
    }


def run_message_length_ablation(
    x_train: np.ndarray,
    t_train: Dict[str, np.ndarray],
    x_val: np.ndarray,
    t_val: Dict[str, np.ndarray],
    x_test: np.ndarray,
    t_test: Dict[str, np.ndarray],
    lengths: Sequence[int] = (2, 3, 4),
    epochs: int = 25,
    seed: int = RANDOM_SEED,
) -> List[Dict[str, Any]]:
    """Train and evaluate emergent agents across different message lengths (L=2, 3, 4)."""
    import tempfile
    from pathlib import Path

    results: List[Dict[str, Any]] = []
    for msg_len in lengths:
        cfg = CommunicationConfig(
            vocab_size=16,
            message_length=msg_len,
            hidden_dim=64,
            embedding_dim=32,
            epochs=epochs,
            early_stopping_patience=8,
            seed=seed,
            model_version=f"sail-ablation-L{msg_len}",
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            s_path = Path(tmpdir) / f"sender_L{msg_len}.pt"
            r_path = Path(tmpdir) / f"receiver_L{msg_len}.pt"
            tr_summary = train_agents_from_arrays(
                x_train=x_train,
                t_train=t_train,
                x_val=x_val,
                t_val=t_val,
                cfg=cfg,
                sender_path=s_path,
                receiver_path=r_path,
                verbose=False,
            )
            s_mod = SenderAgent.load_checkpoint(s_path)
            r_mod = ReceiverAgent.load_checkpoint(r_path)

        te_metrics = evaluate_emergent_protocol(s_mod, r_mod, x_test, t_test, seed=seed)
        te_metrics["message_length"] = msg_len
        te_metrics["training_time_seconds"] = tr_summary["training_time_seconds"]
        results.append(te_metrics)

    return results
