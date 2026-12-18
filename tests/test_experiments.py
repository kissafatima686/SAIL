"""Unit tests for Chunks 18 & 19: Protocol comparison, metrics, and TopSim."""

from __future__ import annotations

import numpy as np

from evaluation.communication_metrics import (
    compute_communication_metrics,
    compute_topographic_similarity,
    evaluate_manual_codebook_baseline,
    evaluate_natural_language_baseline,
)


def test_communication_and_coordination_metrics() -> None:
    y_t = np.array([0, 1, 2, 3])
    y_r = np.array([0, 1, 2, 3])
    y_d = np.array([0, 1, 2, 3])

    m_perfect = compute_communication_metrics(
        y_t, y_r, y_d, y_t, y_r, y_d,
        avg_message_bytes=2.0, avg_message_length=4.0, latency_ms_per_msg=0.01,
    )
    assert m_perfect["joint_exact_match"] == 1.0
    assert m_perfect["correct_recommendation_rate"] == 1.0
    assert m_perfect["incorrect_recommendation_rate"] == 0.0
    assert m_perfect["overall_task_success_rate"] == 1.0


def test_topographic_similarity_detects_compositional_vs_random() -> None:
    rng = np.random.default_rng(42)
    meanings = np.column_stack([
        rng.integers(0, 6, size=200),
        rng.integers(0, 4, size=200),
        rng.integers(0, 5, size=200),
    ])
    # Perfectly compositional code: each slot copies one meaning attribute
    compositional_msgs = np.column_stack([meanings, meanings[:, 0]])
    random_msgs = rng.integers(0, 16, size=(200, 4))

    topsim_comp = compute_topographic_similarity(meanings, compositional_msgs, seed=42)
    topsim_rand = compute_topographic_similarity(meanings, random_msgs, seed=42)

    assert topsim_comp > 0.70
    assert abs(topsim_rand) < 0.20


def test_natural_language_and_manual_codebook_baselines() -> None:
    rng = np.random.default_rng(7)
    n_tr, n_te = 200, 80
    tr_t = rng.integers(0, 6, size=n_tr)
    tr_r = rng.integers(0, 4, size=n_tr)
    tr_d = rng.integers(0, 5, size=n_tr)
    te_t = rng.integers(0, 6, size=n_te)
    te_r = rng.integers(0, 4, size=n_te)
    te_d = rng.integers(0, 5, size=n_te)

    res_a = evaluate_natural_language_baseline(
        tr_t, tr_r, tr_d, tr_t, tr_r, te_t, te_r, te_d, te_t, te_r
    )
    res_b = evaluate_manual_codebook_baseline(
        te_t, te_r, te_d, te_t, te_r, corruption_rate=0.0, dropout_rate=0.0
    )
    res_b_noisy = evaluate_manual_codebook_baseline(
        te_t, te_r, te_d, te_t, te_r, corruption_rate=0.50, dropout_rate=0.0
    )

    assert res_a["joint_exact_match"] > 0.90
    assert res_a["avg_message_bytes"] > res_b["avg_message_bytes"]
    assert res_b["joint_exact_match"] == 1.0
    assert res_b_noisy["joint_exact_match"] < res_b["joint_exact_match"]
