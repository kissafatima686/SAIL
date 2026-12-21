"""Evaluation metric helpers and Matplotlib/Seaborn plotters for SAIL detection models."""

from __future__ import annotations

# === SAIL MODULE GUIDE ===
# Purpose: Computes Accuracy, Precision, Recall, Macro-F1, FPR, and confusion matrices for detection models.
# Key Libraries Used:
#   - pathlib: pathlib (stdlib) — cross-platform file and directory path handling
#   - matplotlib: Matplotlib — generating evaluation plots, confusion matrices, and training curves
#   - numpy: NumPy — fast numerical arrays, synthetic distributions, and pure-NumPy inference
#   - seaborn: Seaborn — rendering clean statistical heatmaps and distribution charts
#   - sklearn: Scikit-learn — Isolation Forest, Random Forest, preprocessing (StandardScaler/OneHotEncoder), and ML metrics
# =========================


import os
from pathlib import Path
from typing import Any, Dict, Sequence

from config import PROJECT_ROOT

# Ensure Matplotlib uses a writable cache directory and non-interactive backend
os.environ.setdefault("MPLCONFIGDIR", str(PROJECT_ROOT / ".mplconfig"))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)


def compute_binary_detection_metrics(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    scores: np.ndarray | None = None,
) -> Dict[str, Any]:
    """Compute binary anomaly detection metrics including false-positive rate."""
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
    tn, fp, fn, tp = (int(cm[0, 0]), int(cm[0, 1]), int(cm[1, 0]), int(cm[1, 1]))
    fpr = float(fp / (fp + tn)) if (fp + tn) > 0 else 0.0

    result: Dict[str, Any] = {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision": float(precision_score(y_true, y_pred, zero_division=0)),
        "recall": float(recall_score(y_true, y_pred, zero_division=0)),
        "f1": float(f1_score(y_true, y_pred, zero_division=0)),
        "false_positive_rate": fpr,
        "true_negatives": tn,
        "false_positives": fp,
        "false_negatives": fn,
        "true_positives": tp,
        "confusion_matrix": cm.tolist(),
    }
    if scores is not None:
        result["mean_score_normal"] = float(scores[y_true == 0].mean())
        result["mean_score_suspicious"] = float(scores[y_true == 1].mean())
    return result


def compute_multiclass_detection_metrics(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    class_names: Sequence[str],
) -> Dict[str, Any]:
    """Compute multi-class classification metrics with macro-F1 and per-class report."""
    labels = list(range(len(class_names)))
    cm = confusion_matrix(y_true, y_pred, labels=labels)
    report_dict = classification_report(
        y_true,
        y_pred,
        labels=labels,
        target_names=list(class_names),
        output_dict=True,
        zero_division=0,
    )
    report_text = classification_report(
        y_true,
        y_pred,
        labels=labels,
        target_names=list(class_names),
        zero_division=0,
    )

    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision_macro": float(
            precision_score(y_true, y_pred, average="macro", zero_division=0)
        ),
        "recall_macro": float(
            recall_score(y_true, y_pred, average="macro", zero_division=0)
        ),
        "f1_macro": float(
            f1_score(y_true, y_pred, average="macro", zero_division=0)
        ),
        "f1_weighted": float(
            f1_score(y_true, y_pred, average="weighted", zero_division=0)
        ),
        "confusion_matrix": cm.tolist(),
        "classification_report": report_dict,
        "classification_report_text": report_text,
    }


def plot_confusion_matrix(
    cm: np.ndarray | Sequence[Sequence[int]],
    labels: Sequence[str],
    title: str,
    save_path: Path,
) -> Path:
    """Save a publication-ready Seaborn confusion matrix heatmap as a PNG."""
    save_path.parent.mkdir(parents=True, exist_ok=True)
    cm_arr = np.asarray(cm)

    fig_size = (6, 5) if len(labels) <= 3 else (9, 7)
    fig, ax = plt.subplots(figsize=fig_size, dpi=150)
    sns.heatmap(
        cm_arr,
        annot=True,
        fmt="d",
        cmap="Blues",
        xticklabels=labels,
        yticklabels=labels,
        ax=ax,
        cbar=True,
    )
    ax.set_xlabel("Predicted Label")
    ax.set_ylabel("True Label")
    ax.set_title(title)
    plt.xticks(rotation=30, ha="right")
    plt.yticks(rotation=0)
    plt.tight_layout()
    fig.savefig(save_path)
    plt.close(fig)
    return save_path


def plot_anomaly_score_distribution(
    scores: np.ndarray,
    y_true_label: np.ndarray,
    save_path: Path,
    title: str = "Isolation Forest Anomaly Score Distribution (Test Set)",
) -> Path:
    """Plot normal vs suspicious anomaly score histograms with the 0.0 threshold."""
    save_path.parent.mkdir(parents=True, exist_ok=True)
    normal_scores = scores[y_true_label == 0]
    suspicious_scores = scores[y_true_label == 1]

    fig, ax = plt.subplots(figsize=(8, 4.8), dpi=150)
    ax.hist(normal_scores, bins=40, alpha=0.65, label="Normal (label=0)", color="#2b8cbe")
    ax.hist(
        suspicious_scores,
        bins=40,
        alpha=0.65,
        label="Suspicious (label=1)",
        color="#e34a33",
    )
    ax.axvline(0.0, color="black", linestyle="--", linewidth=1.4, label="Decision Threshold (0.0)")
    ax.set_xlabel("Anomaly Score (Higher = More Anomalous)")
    ax.set_ylabel("Event Count")
    ax.set_title(title)
    ax.legend()
    ax.grid(alpha=0.25)
    plt.tight_layout()
    fig.savefig(save_path)
    plt.close(fig)
    return save_path
