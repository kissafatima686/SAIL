"""Real benchmark comparing multiple ML classifiers and anomaly detectors on SAIL's
held-out test set (`dataset/test.csv`, n=1,800).

Produces:
  - `results/model_benchmark_comparison.json`
  - `results/classifier_model_comparison.png`
  - `results/anomaly_model_comparison.png`
"""

from __future__ import annotations

# === SAIL MODULE GUIDE ===
# Purpose: Benchmarks 8 supervised ML classifiers and 4 unsupervised anomaly detectors on held-out test.csv and plots comparison charts.
# Key Libraries Used:
#   - json: json (stdlib) — reading/writing structured JSON reports and append-only JSONL audit logs
#   - time: time (stdlib) — measuring training duration and communication latency
#   - pathlib: pathlib (stdlib) — cross-platform file and directory path handling
#   - matplotlib: Matplotlib — generating evaluation plots, confusion matrices, and training curves
#   - numpy: NumPy — fast numerical arrays, synthetic distributions, and pure-NumPy inference
#   - pandas: Pandas — loading, inspecting, and manipulating tabular CSV datasets
#   - sklearn: Scikit-learn — Isolation Forest, Random Forest, preprocessing (StandardScaler/OneHotEncoder), and ML metrics
# =========================


import json
import time
from pathlib import Path
from typing import Any, Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.covariance import EllipticEnvelope
from sklearn.ensemble import (
    ExtraTreesClassifier,
    GradientBoostingClassifier,
    IsolationForest,
    RandomForestClassifier,
)
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier, LocalOutlierFactor
from sklearn.svm import LinearSVC, OneClassSVM
from sklearn.tree import DecisionTreeClassifier

from config import RANDOM_SEED as SEED, RESULTS_DIR, TEST_CSV, THREAT_TYPES, TRAIN_CSV
from dataset.preprocessing import FeaturePreprocessor


def benchmark_classifiers(
    X_train: np.ndarray,
    y_train: np.ndarray,
    X_test: np.ndarray,
    y_test: np.ndarray,
) -> List[Dict[str, Any]]:
    models = [
        (
            "Random Forest (SAIL)",
            RandomForestClassifier(
                n_estimators=200,
                class_weight="balanced",
                random_state=SEED,
                n_jobs=1,
            ),
        ),
        (
            "Extra Trees",
            ExtraTreesClassifier(
                n_estimators=200,
                class_weight="balanced",
                random_state=SEED,
                n_jobs=1,
            ),
        ),
        (
            "Gradient Boosting",
            GradientBoostingClassifier(random_state=SEED),
        ),
        (
            "Decision Tree",
            DecisionTreeClassifier(random_state=SEED),
        ),
        (
            "K-Nearest Neighbors (K=5)",
            KNeighborsClassifier(n_neighbors=5),
        ),
        (
            "Linear SVM",
            LinearSVC(random_state=SEED, max_iter=3000),
        ),
        (
            "Logistic Regression",
            LogisticRegression(max_iter=1000, random_state=SEED),
        ),
        (
            "Gaussian Naive Bayes",
            GaussianNB(),
        ),
    ]

    results: List[Dict[str, Any]] = []
    for name, clf in models:
        t0 = time.perf_counter()
        clf.fit(X_train, y_train)
        train_s = time.perf_counter() - t0

        t1 = time.perf_counter()
        preds = clf.predict(X_test)
        pred_ms = (time.perf_counter() - t1) * 1000.0

        results.append(
            {
                "model": name,
                "accuracy": round(float(accuracy_score(y_test, preds)), 4),
                "precision_macro": round(
                    float(precision_score(y_test, preds, average="macro", zero_division=0)),
                    4,
                ),
                "recall_macro": round(
                    float(recall_score(y_test, preds, average="macro", zero_division=0)),
                    4,
                ),
                "f1_macro": round(
                    float(f1_score(y_test, preds, average="macro", zero_division=0)),
                    4,
                ),
                "train_seconds": round(train_s, 3),
                "test_latency_ms": round(pred_ms, 2),
            }
        )
    return results


def benchmark_anomaly_detectors(
    X_train_normal: np.ndarray,
    X_test: np.ndarray,
    y_test_bin: np.ndarray,
) -> List[Dict[str, Any]]:
    detectors = [
        (
            "Isolation Forest (SAIL)",
            IsolationForest(
                n_estimators=200,
                contamination=0.05,
                random_state=SEED,
                n_jobs=1,
            ),
        ),
        (
            "Local Outlier Factor",
            LocalOutlierFactor(n_neighbors=20, contamination=0.05, novelty=True),
        ),
        (
            "One-Class SVM (RBF)",
            OneClassSVM(kernel="rbf", nu=0.05, gamma="scale"),
        ),
        (
            "Elliptic Envelope",
            EllipticEnvelope(contamination=0.05, random_state=SEED),
        ),
    ]

    results: List[Dict[str, Any]] = []
    for name, det in detectors:
        t0 = time.perf_counter()
        det.fit(X_train_normal)
        train_s = time.perf_counter() - t0

        raw = det.predict(X_test)
        # sklearn anomaly detectors output -1 for anomaly, +1 for normal
        preds = (raw == -1).astype(int)
        tn, fp, fn, tp = confusion_matrix(y_test_bin, preds, labels=[0, 1]).ravel()
        fpr = fp / (fp + tn) if (fp + tn) > 0 else 0.0

        results.append(
            {
                "model": name,
                "accuracy": round(float(accuracy_score(y_test_bin, preds)), 4),
                "precision": round(float(precision_score(y_test_bin, preds, zero_division=0)), 4),
                "recall": round(float(recall_score(y_test_bin, preds, zero_division=0)), 4),
                "f1": round(float(f1_score(y_test_bin, preds, zero_division=0)), 4),
                "false_positive_rate": round(float(fpr), 4),
                "train_seconds": round(train_s, 3),
            }
        )
    return results


def plot_classifier_comparison(rows: List[Dict[str, Any]], out_path: Path) -> None:
    names = [r["model"] for r in rows]
    accs = [r["accuracy"] * 100 for r in rows]
    f1s = [r["f1_macro"] * 100 for r in rows]

    y = np.arange(len(names))
    h = 0.36
    fig, ax = plt.subplots(figsize=(8.6, 4.4), dpi=160)
    ax.barh(y - h / 2, accs, h, label="Accuracy (%)", color="#06b6d4")
    ax.barh(y + h / 2, f1s, h, label="Macro-F1 (%)", color="#8b5cf6")

    for i, (a, f) in enumerate(zip(accs, f1s)):
        ax.text(a + 0.4, i - h / 2, f"{a:.2f}%", va="center", fontsize=8, fontweight="bold")
        ax.text(f + 0.4, i + h / 2, f"{f:.2f}%", va="center", fontsize=8)

    ax.set_yticks(y)
    ax.set_yticklabels(names, fontsize=9)
    ax.invert_yaxis()
    ax.set_xlim(70, 106)
    ax.set_xlabel("Test Score (%)")
    ax.set_title("Supervised Threat Classification Benchmark (8 ML Models, n = 1,800)", fontsize=11, fontweight="bold")
    ax.grid(axis="x", linestyle="--", alpha=0.4)
    ax.legend(loc="lower right", fontsize=8.5)
    fig.tight_layout()
    fig.savefig(out_path)
    plt.close(fig)


def plot_anomaly_comparison(rows: List[Dict[str, Any]], out_path: Path) -> None:
    names = [r["model"] for r in rows]
    f1s = [r["f1"] * 100 for r in rows]
    recs = [r["recall"] * 100 for r in rows]
    fprs = [r["false_positive_rate"] * 100 for r in rows]

    x = np.arange(len(names))
    w = 0.25
    fig, ax = plt.subplots(figsize=(8.2, 4.2), dpi=160)
    b1 = ax.bar(x - w, f1s, w, label="F1-Score (%)", color="#10b981")
    b2 = ax.bar(x, recs, w, label="Recall (%)", color="#06b6d4")
    b3 = ax.bar(x + w, fprs, w, label="False Positive Rate (%)", color="#ef4444")

    for bars in (b1, b2, b3):
        for bar in bars:
            val = bar.get_height()
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                val + 1.2,
                f"{val:.1f}%",
                ha="center",
                va="bottom",
                fontsize=7.5,
                fontweight="bold",
            )

    ax.set_xticks(x)
    ax.set_xticklabels(names, fontsize=8.5)
    ax.set_ylim(0, 112)
    ax.set_ylabel("Percentage (%)")
    ax.set_title("Unsupervised Anomaly Detection Benchmark (4 Models, n = 1,800)", fontsize=11, fontweight="bold")
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.legend(loc="upper right", fontsize=8.5)
    fig.tight_layout()
    fig.savefig(out_path)
    plt.close(fig)


def main() -> None:
    train_df = pd.read_csv(TRAIN_CSV)
    test_df = pd.read_csv(TEST_CSV)

    prep = FeaturePreprocessor.load()
    X_train = prep.transform(train_df)
    X_test = prep.transform(test_df)

    threat_to_idx = {t: i for i, t in enumerate(THREAT_TYPES)}
    y_train = train_df["threat_type"].map(threat_to_idx).to_numpy()
    y_test = test_df["threat_type"].map(threat_to_idx).to_numpy()

    X_train_normal = X_train[train_df["label"].to_numpy() == 0]
    y_test_bin = test_df["label"].to_numpy()

    clf_rows = benchmark_classifiers(X_train, y_train, X_test, y_test)
    anom_rows = benchmark_anomaly_detectors(X_train_normal, X_test, y_test_bin)

    report = {
        "test_samples": int(len(test_df)),
        "classifiers": clf_rows,
        "anomaly_detectors": anom_rows,
    }
    out_json = RESULTS_DIR / "model_benchmark_comparison.json"
    out_json.write_text(json.dumps(report, indent=2), encoding="utf-8")

    plot_classifier_comparison(clf_rows, RESULTS_DIR / "classifier_model_comparison.png")
    plot_anomaly_comparison(anom_rows, RESULTS_DIR / "anomaly_model_comparison.png")

    print("Saved:", out_json)
    print("\n--- CLASSIFIERS ---")
    for r in clf_rows:
        print(f"{r['model']:26s} Acc={r['accuracy']*100:.2f}%  F1={r['f1_macro']*100:.2f}%  Train={r['train_seconds']}s")
    print("\n--- ANOMALY DETECTORS ---")
    for r in anom_rows:
        print(f"{r['model']:26s} F1={r['f1']*100:.2f}%  Rec={r['recall']*100:.2f}%  FPR={r['false_positive_rate']*100:.2f}%")


if __name__ == "__main__":
    main()
