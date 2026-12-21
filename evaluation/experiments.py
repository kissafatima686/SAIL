"""Master research evaluation & plotting suite for SAIL (Chunks 18 & 19).

Runs:
  1. 3-Way Protocol Comparison on held-out test.csv (Methods A, B, C)
  2. Noise Robustness Sweeps (Symbol Corruption & Symbol Dropout)
  3. Unseen-Combination Generalization Experiment (Seen vs. Unseen Zero-Shot)
  4. Message-Length Ablation (L = 2, 3, 4)

Saves:
  - results/experiments_report.json
  - results/protocol_comparison.png
  - results/noise_robustness.png
  - results/generalization_seen_vs_unseen.png
  - results/message_length_ablation.png

Usage:
    python -m evaluation.experiments
"""

from __future__ import annotations

# === SAIL MODULE GUIDE ===
# Purpose: Runs 3-way protocol comparison, channel noise robustness sweeps (0-50%), and message-length ablation (L=2,3,4).
# Key Libraries Used:
#   - json: json (stdlib) — reading/writing structured JSON reports and append-only JSONL audit logs
#   - pathlib: pathlib (stdlib) — cross-platform file and directory path handling
#   - matplotlib: Matplotlib — generating evaluation plots, confusion matrices, and training curves
#   - numpy: NumPy — fast numerical arrays, synthetic distributions, and pure-NumPy inference
# =========================


import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

from config import PROJECT_ROOT, RANDOM_SEED, RESULTS_DIR, ensure_directories

os.environ.setdefault("MPLCONFIGDIR", str(PROJECT_ROOT / ".mplconfig"))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from agents.receiver import ReceiverAgent
from agents.sender import SenderAgent
from dataset.preprocessing import FeaturePreprocessor, encode_targets, load_splits
from detection.anomaly_detector import AnomalyDetector
from detection.threat_classifier import ThreatClassifier
from evaluation.communication_metrics import (
    evaluate_emergent_protocol,
    evaluate_manual_codebook_baseline,
    evaluate_natural_language_baseline,
)
from evaluation.generalization import (
    run_message_length_ablation,
    run_noise_robustness_sweep,
    run_unseen_combination_generalization,
)
from training.communication_game import build_agent_a_features
from training.train_agents import DEFAULT_TRAINING_HISTORY_PATH

DEFAULT_EXPERIMENTS_REPORT_PATH: Path = RESULTS_DIR / "experiments_report.json"


def plot_protocol_comparison(
    comparison: Dict[str, Dict[str, Any]],
    save_path: Path,
) -> Path:
    """Plot accuracy/coordination metrics and message byte size across Methods A, B, C."""
    save_path.parent.mkdir(parents=True, exist_ok=True)
    methods = ["Method A\n(English)", "Method B\n(Manual Code)", "Method C\n(SAIL Emergent)"]
    keys = ["method_a_natural_language", "method_b_manual_codebook", "method_c_emergent"]

    threat_vals = [comparison[k]["threat_accuracy"] for k in keys]
    risk_vals = [comparison[k]["risk_accuracy"] for k in keys]
    device_vals = [comparison[k]["device_accuracy"] for k in keys]
    rec_vals = [comparison[k]["correct_recommendation_rate"] for k in keys]
    byte_vals = [comparison[k]["avg_message_bytes"] for k in keys]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5), dpi=150)

    x = np.arange(len(methods))
    w = 0.2
    ax1.bar(x - 1.5 * w, threat_vals, w, label="Threat Acc")
    ax1.bar(x - 0.5 * w, risk_vals, w, label="Risk Acc")
    ax1.bar(x + 0.5 * w, device_vals, w, label="Device Acc")
    ax1.bar(x + 1.5 * w, rec_vals, w, label="Correct Rec Rate")
    ax1.set_xticks(x)
    ax1.set_xticklabels(methods)
    ax1.set_ylim(0.0, 1.12)
    ax1.set_ylabel("Score")
    ax1.set_title("Communication & Coordination Accuracy (Test Set)")
    ax1.legend(loc="lower right", fontsize=8)
    ax1.grid(axis="y", alpha=0.3)

    colors = ["#4c78a8", "#f58518", "#54a24b"]
    bars = ax2.bar(methods, byte_vals, color=colors, width=0.5)
    for bar, val in zip(bars, byte_vals):
        ax2.text(
            bar.get_x() + bar.get_width() / 2.0,
            val + max(byte_vals) * 0.03,
            f"{val:.1f} B",
            ha="center",
            fontsize=9,
            fontweight="bold",
        )
    ax2.set_ylabel("Average Message Size (Bytes)")
    ax2.set_title("Communication Efficiency (Lower = More Compact)")
    ax2.set_ylim(0.0, max(byte_vals) * 1.2)
    ax2.grid(axis="y", alpha=0.3)

    plt.tight_layout()
    fig.savefig(save_path)
    plt.close(fig)
    return save_path


def plot_noise_robustness(
    noise_results: Dict[str, Any],
    save_path: Path,
) -> Path:
    """Plot Joint Exact Match and Recommendation Rate under corruption & dropout."""
    save_path.parent.mkdir(parents=True, exist_ok=True)
    rates_pct = [r * 100.0 for r in noise_results["rates"]]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.8), dpi=150)

    em_c = [m["joint_exact_match"] for m in noise_results["corruption"]["emergent"]]
    mb_c = [m["joint_exact_match"] for m in noise_results["corruption"]["manual_codebook"]]
    em_c_rec = [m["correct_recommendation_rate"] for m in noise_results["corruption"]["emergent"]]

    ax1.plot(rates_pct, em_c, marker="o", linewidth=2, label="Emergent — Joint Match")
    ax1.plot(rates_pct, em_c_rec, marker="s", linestyle="--", linewidth=1.8, label="Emergent — Rec Rate")
    ax1.plot(rates_pct, mb_c, marker="^", linewidth=2, label="Manual Codebook — Joint Match")
    ax1.set_xlabel("Symbol Corruption Rate (%)")
    ax1.set_ylabel("Accuracy")
    ax1.set_ylim(0.0, 1.05)
    ax1.set_title("Robustness Under Random Symbol Corruption")
    ax1.legend(fontsize=8)
    ax1.grid(alpha=0.3)

    em_d = [m["joint_exact_match"] for m in noise_results["dropout"]["emergent"]]
    mb_d = [m["joint_exact_match"] for m in noise_results["dropout"]["manual_codebook"]]
    em_d_rec = [m["correct_recommendation_rate"] for m in noise_results["dropout"]["emergent"]]

    ax2.plot(rates_pct, em_d, marker="o", linewidth=2, label="Emergent — Joint Match")
    ax2.plot(rates_pct, em_d_rec, marker="s", linestyle="--", linewidth=1.8, label="Emergent — Rec Rate")
    ax2.plot(rates_pct, mb_d, marker="^", linewidth=2, label="Manual Codebook — Joint Match")
    ax2.set_xlabel("Symbol Dropout Rate (%)")
    ax2.set_ylabel("Accuracy")
    ax2.set_ylim(0.0, 1.05)
    ax2.set_title("Robustness Under Random Symbol Dropout")
    ax2.legend(fontsize=8)
    ax2.grid(alpha=0.3)

    plt.tight_layout()
    fig.savefig(save_path)
    plt.close(fig)
    return save_path


def plot_generalization(
    gen_results: Dict[str, Any],
    save_path: Path,
) -> Path:
    """Plot Seen vs. Unseen combination zero-shot performance."""
    save_path.parent.mkdir(parents=True, exist_ok=True)
    seen = gen_results["seen_test_metrics"]
    unseen = gen_results["unseen_test_metrics"]

    metrics = ["Threat Acc", "Risk Acc", "Device Acc", "Joint Match", "Correct Rec"]
    seen_vals = [
        seen["threat_accuracy"],
        seen["risk_accuracy"],
        seen["device_accuracy"],
        seen["joint_exact_match"],
        seen["correct_recommendation_rate"],
    ]
    unseen_vals = [
        unseen["threat_accuracy"],
        unseen["risk_accuracy"],
        unseen["device_accuracy"],
        unseen["joint_exact_match"],
        unseen["correct_recommendation_rate"],
    ]

    x = np.arange(len(metrics))
    w = 0.35
    fig, ax = plt.subplots(figsize=(9, 4.8), dpi=150)
    ax.bar(x - w / 2, seen_vals, w, label=f"Seen Combos (n={seen['samples']})", color="#2b8cbe")
    ax.bar(x + w / 2, unseen_vals, w, label=f"Unseen Holdout Combos (n={unseen['samples']})", color="#e34a33")
    ax.set_xticks(x)
    ax.set_xticklabels(metrics)
    ax.set_ylim(0.0, 1.12)
    ax.set_ylabel("Score")
    ax.set_title("Generalization to Unseen (Threat, Risk, Device) Combinations")
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    fig.savefig(save_path)
    plt.close(fig)
    return save_path


def plot_message_length_ablation(
    ablation_results: List[Dict[str, Any]],
    save_path: Path,
) -> Path:
    """Plot performance vs. message length (L = 2, 3, 4)."""
    save_path.parent.mkdir(parents=True, exist_ok=True)
    lengths = [r["message_length"] for r in ablation_results]
    joint = [r["joint_exact_match"] for r in ablation_results]
    threat = [r["threat_accuracy"] for r in ablation_results]
    risk = [r["risk_accuracy"] for r in ablation_results]
    device = [r["device_accuracy"] for r in ablation_results]

    fig, ax = plt.subplots(figsize=(7.5, 4.8), dpi=150)
    ax.plot(lengths, threat, marker="o", linewidth=2, label="Threat Acc")
    ax.plot(lengths, risk, marker="s", linewidth=2, label="Risk Acc")
    ax.plot(lengths, device, marker="^", linewidth=2, label="Device Acc")
    ax.plot(lengths, joint, marker="D", linewidth=2.4, linestyle="--", color="black", label="Joint Exact Match")
    ax.set_xticks(lengths)
    ax.set_xlabel("Message Length (Symbols, Vocab=16)")
    ax.set_ylabel("Test Accuracy")
    ax.set_ylim(0.0, 1.08)
    ax.set_title("Emergent Communication Performance vs. Message Length")
    ax.legend()
    ax.grid(alpha=0.3)
    plt.tight_layout()
    fig.savefig(save_path)
    plt.close(fig)
    return save_path


def run_all_experiments(
    output_dir: Optional[Path] = None,
    run_ablations: bool = True,
    verbose: bool = True,
) -> Dict[str, Any]:
    """Execute all SAIL research evaluations and save JSON report + PNG charts."""
    ensure_directories()
    out_dir = output_dir or RESULTS_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    train_df, val_df, test_df = load_splits()
    preprocessor = FeaturePreprocessor.load()
    anomaly_detector = AnomalyDetector.load()
    threat_classifier = ThreatClassifier.load()
    sender = SenderAgent.load_checkpoint()
    receiver = ReceiverAgent.load_checkpoint()

    x_train_base = preprocessor.transform(train_df)
    x_test_base = preprocessor.transform(test_df)
    t_train = encode_targets(train_df)
    t_test = encode_targets(test_df)

    # Upstream detector predictions for fair Methods A & B (no ground-truth leakage!)
    train_pred_t = threat_classifier.predict(x_train_base)
    train_pred_r = threat_classifier.predict_risk(x_train_base)
    test_pred_t = threat_classifier.predict(x_test_base)
    test_pred_r = threat_classifier.predict_risk(x_test_base)

    # Build Agent A features on test.csv
    x_test_agent_a, _ = build_agent_a_features(
        test_df, preprocessor, anomaly_detector, threat_classifier, use_oof=False, seed=RANDOM_SEED
    )

    if verbose:
        print("1/4 Running 3-way protocol comparison (Methods A, B, C) on test.csv...")
    method_a = evaluate_natural_language_baseline(
        train_pred_t=train_pred_t,
        train_pred_r=train_pred_r,
        train_device=t_train["device"],
        train_true_t=t_train["threat"],
        train_true_r=t_train["risk"],
        test_pred_t=test_pred_t,
        test_pred_r=test_pred_r,
        test_device=t_test["device"],
        test_true_t=t_test["threat"],
        test_true_r=t_test["risk"],
    )
    method_b = evaluate_manual_codebook_baseline(
        test_pred_t=test_pred_t,
        test_pred_r=test_pred_r,
        test_device=t_test["device"],
        test_true_t=t_test["threat"],
        test_true_r=t_test["risk"],
    )
    method_c = evaluate_emergent_protocol(
        sender=sender,
        receiver=receiver,
        x_agent_a=x_test_agent_a,
        targets=t_test,
        seed=RANDOM_SEED,
    )
    if DEFAULT_TRAINING_HISTORY_PATH.is_file():
        hist = json.loads(DEFAULT_TRAINING_HISTORY_PATH.read_text(encoding="utf-8"))
        method_c["training_time_seconds"] = hist.get("training_time_seconds")

    protocol_comparison = {
        "method_a_natural_language": method_a,
        "method_b_manual_codebook": method_b,
        "method_c_emergent": method_c,
    }

    if verbose:
        print("2/4 Running symbol corruption and symbol dropout robustness sweeps...")
    noise_results = run_noise_robustness_sweep(
        sender=sender,
        receiver=receiver,
        x_test_agent_a=x_test_agent_a,
        test_targets=t_test,
        test_pred_t=test_pred_t,
        test_pred_r=test_pred_r,
        rates=(0.0, 0.10, 0.25, 0.50),
        seed=RANDOM_SEED,
    )

    plots: Dict[str, str] = {
        "protocol_comparison": str(
            plot_protocol_comparison(protocol_comparison, out_dir / "protocol_comparison.png")
        ),
        "noise_robustness": str(
            plot_noise_robustness(noise_results, out_dir / "noise_robustness.png")
        ),
    }

    gen_results: Dict[str, Any] = {}
    ablation_results: List[Dict[str, Any]] = []

    if run_ablations:
        if verbose:
            print("3/4 Running unseen-combination generalization experiment (6 holdout combos)...")
        gen_results = run_unseen_combination_generalization(
            train_df=train_df,
            val_df=val_df,
            test_df=test_df,
            preprocessor=preprocessor,
            anomaly_detector=anomaly_detector,
            threat_classifier=threat_classifier,
            epochs=35,
            seed=RANDOM_SEED,
        )
        plots["generalization"] = str(
            plot_generalization(gen_results, out_dir / "generalization_seen_vs_unseen.png")
        )

        if verbose:
            print("4/4 Running message-length ablation (L = 2, 3, 4)...")
        x_train_agent_a, _ = build_agent_a_features(
            train_df, preprocessor, anomaly_detector, threat_classifier, use_oof=False, seed=RANDOM_SEED
        )
        x_val_agent_a, t_val = build_agent_a_features(
            val_df, preprocessor, anomaly_detector, threat_classifier, use_oof=False, seed=RANDOM_SEED
        )
        ablation_results = run_message_length_ablation(
            x_train=x_train_agent_a,
            t_train=t_train,
            x_val=x_val_agent_a,
            t_val=t_val,
            x_test=x_test_agent_a,
            t_test=t_test,
            lengths=(2, 3, 4),
            epochs=25,
            seed=RANDOM_SEED,
        )
        plots["message_length_ablation"] = str(
            plot_message_length_ablation(ablation_results, out_dir / "message_length_ablation.png")
        )

    report: Dict[str, Any] = {
        "protocol_comparison": protocol_comparison,
        "noise_robustness": noise_results,
        "unseen_combination_generalization": gen_results,
        "message_length_ablation": ablation_results,
        "plots": plots,
    }

    report_path = out_dir / "experiments_report.json"
    with report_path.open("w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)
    report["report_path"] = str(report_path)
    return report


def main() -> None:
    report = run_all_experiments(run_ablations=True, verbose=True)
    pc = report["protocol_comparison"]
    print("\n=== SAIL 3-Way Protocol Comparison (Held-Out Test Set, n=1,800) ===")
    for key in ("method_a_natural_language", "method_b_manual_codebook", "method_c_emergent"):
        m = pc[key]
        print(
            f"  {m['method']:<42} | Threat={m['threat_accuracy']:.4f} | "
            f"Risk={m['risk_accuracy']:.4f} | Dev={m['device_accuracy']:.4f} | "
            f"Joint={m['joint_exact_match']:.4f} | RecRate={m['correct_recommendation_rate']:.4f} | "
            f"Size={m['avg_message_bytes']:.1f}B | Msg={m['sample_message']}"
        )
    print(f"  Method C Topographic Similarity (TopSim): {pc['method_c_emergent']['topographic_similarity']:.4f}")

    gen = report["unseen_combination_generalization"]
    if gen:
        s = gen["seen_test_metrics"]
        u = gen["unseen_test_metrics"]
        print("\n=== Unseen-Combination Generalization ===")
        print(
            f"  Seen Combos   (n={s['samples']:4d}): Threat={s['threat_accuracy']:.4f}, "
            f"Risk={s['risk_accuracy']:.4f}, Dev={s['device_accuracy']:.4f}, "
            f"Joint={s['joint_exact_match']:.4f}, Rec={s['correct_recommendation_rate']:.4f}"
        )
        print(
            f"  Unseen Combos (n={u['samples']:4d}): Threat={u['threat_accuracy']:.4f}, "
            f"Risk={u['risk_accuracy']:.4f}, Dev={u['device_accuracy']:.4f}, "
            f"Joint={u['joint_exact_match']:.4f}, Rec={u['correct_recommendation_rate']:.4f}"
        )

    ab = report["message_length_ablation"]
    if ab:
        print("\n=== Message-Length Ablation (Vocab=16) ===")
        for r in ab:
            print(
                f"  L={r['message_length']} ({r['avg_message_bytes']:.1f}B) -> "
                f"Threat={r['threat_accuracy']:.4f}, Risk={r['risk_accuracy']:.4f}, "
                f"Dev={r['device_accuracy']:.4f}, Joint={r['joint_exact_match']:.4f}, "
                f"TopSim={r['topographic_similarity']:.4f}"
            )

    print(f"\nSaved full report to: {report['report_path']}")
    for name, p in report["plots"].items():
        print(f"  Plot [{name}]: {p}")


if __name__ == "__main__":
    main()
