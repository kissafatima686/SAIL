"""Communication metrics, TopSim, and Methods A/B/C evaluators for SAIL.

Compares three communication protocols under identical information boundaries
(no sender ever accesses ground-truth labels at test time):
  - Method A: Natural Language Baseline (English alert + lightweight TF-IDF/LogReg receiver)
  - Method B: Manually Designed Symbolic Protocol (fixed human-designed codebook)
  - Method C: Learned Emergent Communication (trained PyTorch Sender & Receiver)
"""

from __future__ import annotations

# === SAIL MODULE GUIDE ===
# Purpose: Computes receiver reconstruction accuracy, joint exact match, recommendation rate, message bytes, and Topographic Similarity (TopSim).
# Key Libraries Used:
#   - time: time (stdlib) — measuring training duration and communication latency
#   - numpy: NumPy — fast numerical arrays, synthetic distributions, and pure-NumPy inference
#   - pandas: Pandas — loading, inspecting, and manipulating tabular CSV datasets
#   - sklearn: Scikit-learn — Isolation Forest, Random Forest, preprocessing (StandardScaler/OneHotEncoder), and ML metrics
#   - torch: PyTorch — deep learning framework for building & training Oona (Sender) and Dos (Receiver) MLPs from scratch
# =========================


import time
from typing import TYPE_CHECKING, Any, Dict, List, Sequence, Tuple

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

if TYPE_CHECKING:
    from agents.receiver import ReceiverAgent
    from agents.sender import SenderAgent
from config import (
    DEVICE_LIST,
    DEVICE_TO_IDX,
    IDX_TO_DEVICE,
    IDX_TO_RISK,
    IDX_TO_THREAT,
    RANDOM_SEED,
    RISK_DISPLAY_NAMES,
    RISK_LEVELS,
    THREAT_DISPLAY_NAMES,
    THREAT_TYPES,
)
from defense.action_recommender import expected_action_for_ground_truth, recommend_action


def compute_communication_metrics(
    y_true_threat: np.ndarray,
    y_true_risk: np.ndarray,
    y_true_device: np.ndarray,
    y_pred_threat: np.ndarray,
    y_pred_risk: np.ndarray,
    y_pred_device: np.ndarray,
    avg_message_bytes: float,
    avg_message_length: float,
    latency_ms_per_msg: float,
) -> Dict[str, Any]:
    """Compute reconstruction, coordination, and efficiency metrics."""
    n = max(1, len(y_true_threat))
    t_ok = y_pred_threat == y_true_threat
    r_ok = y_pred_risk == y_true_risk
    d_ok = y_pred_device == y_true_device
    j_ok = t_ok & r_ok & d_ok

    rec_ok_count = 0
    task_ok_count = 0
    for i in range(len(y_true_threat)):
        true_action = expected_action_for_ground_truth(
            IDX_TO_THREAT[int(y_true_threat[i])],
            IDX_TO_RISK[int(y_true_risk[i])],
            IDX_TO_DEVICE[int(y_true_device[i])],
        )
        pred_action = recommend_action(
            IDX_TO_THREAT[int(y_pred_threat[i])],
            IDX_TO_RISK[int(y_pred_risk[i])],
            IDX_TO_DEVICE[int(y_pred_device[i])],
            confidence=1.0,
        ).recommended_action
        action_match = pred_action == true_action
        rec_ok_count += int(action_match)
        task_ok_count += int(action_match and bool(d_ok[i]))

    rec_rate = rec_ok_count / n
    return {
        "samples": int(len(y_true_threat)),
        "threat_accuracy": round(float(t_ok.mean()), 4),
        "risk_accuracy": round(float(r_ok.mean()), 4),
        "device_accuracy": round(float(d_ok.mean()), 4),
        "joint_exact_match": round(float(j_ok.mean()), 4),
        "correct_recommendation_rate": round(float(rec_rate), 4),
        "incorrect_recommendation_rate": round(float(1.0 - rec_rate), 4),
        "overall_task_success_rate": round(float(task_ok_count / n), 4),
        "avg_message_bytes": round(float(avg_message_bytes), 2),
        "avg_message_length": round(float(avg_message_length), 2),
        "latency_ms_per_msg": round(float(latency_ms_per_msg), 5),
    }


def compute_topographic_similarity(
    meanings: np.ndarray,
    messages: np.ndarray,
    max_pairs: int = 2000,
    seed: int = RANDOM_SEED,
) -> float:
    """Compute Topographic Similarity (TopSim) via Spearman rank correlation.

    Measures whether similar (threat, risk, device) situations map to similar
    learned discrete symbol sequences (higher positive value = more compositional).
    """
    n = len(meanings)
    if n < 4:
        return 0.0
    rng = np.random.default_rng(seed)
    idx_a = rng.integers(0, n, size=max_pairs)
    idx_b = rng.integers(0, n, size=max_pairs)
    valid = idx_a != idx_b
    idx_a, idx_b = idx_a[valid], idx_b[valid]

    meaning_dist = (meanings[idx_a] != meanings[idx_b]).mean(axis=1)
    msg_dist = (messages[idx_a] != messages[idx_b]).mean(axis=1)

    if np.std(meaning_dist) < 1e-12 or np.std(msg_dist) < 1e-12:
        return 0.0
    corr, _ = spearmanr(meaning_dist, msg_dist)
    return 0.0 if np.isnan(corr) else round(float(corr), 4)


# ---------------------------------------------------------------------------
# Method A: Natural Language Baseline (Non-LLM)
# ---------------------------------------------------------------------------
def _format_english_alert(threat_idx: int, risk_idx: int, device_idx: int) -> str:
    threat_text = THREAT_DISPLAY_NAMES[IDX_TO_THREAT[int(threat_idx)]].lower()
    risk_text = RISK_DISPLAY_NAMES[IDX_TO_RISK[int(risk_idx)]]
    device_text = IDX_TO_DEVICE[int(device_idx)]
    return f"{risk_text}-risk {threat_text} detected on {device_text}."


def evaluate_natural_language_baseline(
    train_pred_t: np.ndarray,
    train_pred_r: np.ndarray,
    train_device: np.ndarray,
    train_true_t: np.ndarray,
    train_true_r: np.ndarray,
    test_pred_t: np.ndarray,
    test_pred_r: np.ndarray,
    test_device: np.ndarray,
    test_true_t: np.ndarray,
    test_true_r: np.ndarray,
) -> Dict[str, Any]:
    """Evaluate Method A: English alerts decoded by a lightweight TF-IDF + LogReg receiver."""
    t_train_start = time.perf_counter()
    train_msgs = [
        _format_english_alert(t, r, d)
        for t, r, d in zip(train_pred_t, train_pred_r, train_device)
    ]
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), lowercase=True)
    x_tr_txt = vectorizer.fit_transform(train_msgs)

    clf_t = LogisticRegression(max_iter=500, random_state=RANDOM_SEED).fit(x_tr_txt, train_true_t)
    clf_r = LogisticRegression(max_iter=500, random_state=RANDOM_SEED).fit(x_tr_txt, train_true_r)
    clf_d = LogisticRegression(max_iter=500, random_state=RANDOM_SEED).fit(x_tr_txt, train_device)
    train_time_sec = time.perf_counter() - t_train_start

    t0 = time.perf_counter()
    test_msgs = [
        _format_english_alert(t, r, d)
        for t, r, d in zip(test_pred_t, test_pred_r, test_device)
    ]
    x_te_txt = vectorizer.transform(test_msgs)
    pred_t = clf_t.predict(x_te_txt)
    pred_r = clf_r.predict(x_te_txt)
    pred_d = clf_d.predict(x_te_txt)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    avg_bytes = float(np.mean([len(m.encode("utf-8")) for m in test_msgs]))
    avg_tokens = float(np.mean([len(m.split()) for m in test_msgs]))

    metrics = compute_communication_metrics(
        y_true_threat=test_true_t,
        y_true_risk=test_true_r,
        y_true_device=test_device,
        y_pred_threat=pred_t,
        y_pred_risk=pred_r,
        y_pred_device=pred_d,
        avg_message_bytes=avg_bytes,
        avg_message_length=avg_tokens,
        latency_ms_per_msg=elapsed_ms / max(1, len(test_msgs)),
    )
    metrics["method"] = "Method A: Natural Language Baseline"
    metrics["training_time_seconds"] = round(train_time_sec, 3)
    metrics["sample_message"] = test_msgs[0] if test_msgs else ""
    return metrics


# ---------------------------------------------------------------------------
# Method B: Manually Designed Symbolic Protocol
# ---------------------------------------------------------------------------
def evaluate_manual_codebook_baseline(
    test_pred_t: np.ndarray,
    test_pred_r: np.ndarray,
    test_device: np.ndarray,
    test_true_t: np.ndarray,
    test_true_r: np.ndarray,
    corruption_rate: float = 0.0,
    dropout_rate: float = 0.0,
    seed: int = RANDOM_SEED,
) -> Dict[str, Any]:
    """Evaluate Method B: Predefined 3-slot codebook [threat_code, risk_code, device_code]."""
    rng = np.random.default_rng(seed)
    n = len(test_pred_t)

    t0 = time.perf_counter()
    # Sender encodes upstream predictions into fixed 3-token codebook
    codes = np.stack([test_pred_t, test_pred_r, test_device], axis=1).copy()
    cardinalities = [len(THREAT_TYPES), len(RISK_LEVELS), len(DEVICE_LIST)]

    if corruption_rate > 0.0:
        for slot, card in enumerate(cardinalities):
            mask = rng.random(n) < corruption_rate
            offsets = rng.integers(1, card, size=n)
            codes[mask, slot] = (codes[mask, slot] + offsets[mask]) % card

    if dropout_rate > 0.0:
        # Dropped slot falls back to majority/default index 0
        for slot in range(3):
            mask = rng.random(n) < dropout_rate
            codes[mask, slot] = 0

    pred_t, pred_r, pred_d = codes[:, 0], codes[:, 1], codes[:, 2]
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    # Codebook format e.g. "T2_R2_D3" = 8 ASCII bytes (3 fixed symbolic tokens)
    sample_code = f"T{int(test_pred_t[0])}_R{int(test_pred_r[0])}_D{int(test_device[0])}"
    metrics = compute_communication_metrics(
        y_true_threat=test_true_t,
        y_true_risk=test_true_r,
        y_true_device=test_device,
        y_pred_threat=pred_t,
        y_pred_risk=pred_r,
        y_pred_device=pred_d,
        avg_message_bytes=float(len(sample_code.encode("utf-8"))),
        avg_message_length=3.0,
        latency_ms_per_msg=elapsed_ms / max(1, n),
    )
    metrics["method"] = "Method B: Manual Symbolic Protocol"
    metrics["training_time_seconds"] = 0.0
    metrics["sample_message"] = sample_code
    return metrics


# ---------------------------------------------------------------------------
# Method C: Learned Emergent Communication (SAIL)
# ---------------------------------------------------------------------------
def evaluate_emergent_protocol(
    sender: "SenderAgent",
    receiver: "ReceiverAgent",
    x_agent_a: np.ndarray,
    targets: Dict[str, np.ndarray],
    corruption_rate: float = 0.0,
    dropout_rate: float = 0.0,
    seed: int = RANDOM_SEED,
) -> Dict[str, Any]:
    """Evaluate Method C: Trained PyTorch Sender -> Channel -> Receiver."""
    import torch

    from communication.channel import CommunicationChannel
    from communication.noise import ChannelNoiseConfig
    from communication.vocabulary import SymbolicVocabulary

    sender.eval()
    receiver.eval()

    vocab = SymbolicVocabulary(
        vocab_size=sender.vocab_size,
        message_length=sender.message_length,
    )
    channel = CommunicationChannel(
        vocabulary=vocab,
        noise_config=ChannelNoiseConfig(
            corruption_rate=corruption_rate,
            dropout_rate=dropout_rate,
            seed=seed,
        ),
    )

    x_tensor = torch.from_numpy(np.array(x_agent_a, dtype=np.float32, copy=True))

    t0 = time.perf_counter()
    with torch.no_grad():
        sent = sender(x_tensor, deterministic=True)
        packet = channel.transmit(sent.message_one_hot, sent.symbols)
        rec = receiver(packet.message_one_hot)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    pred_t = rec.threat_logits.argmax(dim=-1).cpu().numpy()
    pred_r = rec.risk_logits.argmax(dim=-1).cpu().numpy()
    pred_d = rec.device_logits.argmax(dim=-1).cpu().numpy()

    sent_syms = packet.transmitted_symbols.cpu().numpy()
    meanings = np.stack([targets["threat"], targets["risk"], targets["device"]], axis=1)
    topsim = compute_topographic_similarity(meanings, sent_syms, seed=seed)
    unique_msgs = len({tuple(row.tolist()) for row in sent_syms})

    metrics = compute_communication_metrics(
        y_true_threat=targets["threat"],
        y_true_risk=targets["risk"],
        y_true_device=targets["device"],
        y_pred_threat=pred_t,
        y_pred_risk=pred_r,
        y_pred_device=pred_d,
        avg_message_bytes=vocab.message_bytes,
        avg_message_length=float(vocab.message_length),
        latency_ms_per_msg=elapsed_ms / max(1, len(x_agent_a)),
    )
    metrics["method"] = "Method C: Learned Emergent Protocol (SAIL)"
    metrics["topographic_similarity"] = topsim
    metrics["unique_messages"] = unique_msgs
    metrics["sample_message"] = vocab.format_message(sent_syms[0].tolist()) if len(sent_syms) > 0 else "[]"
    return metrics
