"""Unified evaluation script for SAIL's Isolation Forest and Random Forest models.

Generates:
  - results/detection_evaluation.json
  - results/anomaly_confusion_matrix.png
  - results/anomaly_score_distribution.png
  - results/threat_confusion_matrix.png

Usage:
    python -m detection.evaluate_detection
"""

from __future__ import annotations

# === SAIL MODULE GUIDE ===
# Purpose: Evaluates Isolation Forest and Random Forest on held-out test.csv and generates confusion matrices & score distribution plots.
# Key Libraries Used:
#   - json: json (stdlib) — reading/writing structured JSON reports and append-only JSONL audit logs
#   - pathlib: pathlib (stdlib) — cross-platform file and directory path handling
# =========================


import json
from pathlib import Path
from typing import Any, Dict, Optional

from config import RESULTS_DIR, RISK_LEVELS, THREAT_TYPES, ensure_directories
from dataset.preprocessing import FeaturePreprocessor, encode_targets, load_splits
from detection.anomaly_detector import AnomalyDetector
from detection.threat_classifier import ThreatClassifier
from evaluation.detection_metrics import (
    compute_binary_detection_metrics,
    compute_multiclass_detection_metrics,
    plot_anomaly_score_distribution,
    plot_confusion_matrix,
)


def evaluate_all_detection_models(
    output_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """Evaluate saved Isolation Forest and Random Forest models on val & test splits."""
    ensure_directories()
    out_dir = output_dir or RESULTS_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    _, val_df, test_df = load_splits()
    preprocessor = FeaturePreprocessor.load()
    anomaly_detector = AnomalyDetector.load()
    threat_classifier = ThreatClassifier.load()

    x_val = preprocessor.transform(val_df)
    x_test = preprocessor.transform(test_df)
    t_val = encode_targets(val_df)
    t_test = encode_targets(test_df)

    # Anomaly detection evaluation
    anom_val_pred = anomaly_detector.predict(x_val)
    anom_val_scores = anomaly_detector.anomaly_scores(x_val)
    anom_test_pred = anomaly_detector.predict(x_test)
    anom_test_scores = anomaly_detector.anomaly_scores(x_test)

    anom_val_metrics = compute_binary_detection_metrics(
        t_val["label"], anom_val_pred, anom_val_scores
    )
    anom_test_metrics = compute_binary_detection_metrics(
        t_test["label"], anom_test_pred, anom_test_scores
    )

    # Threat classification evaluation
    clf_val_pred = threat_classifier.predict(x_val)
    clf_test_pred = threat_classifier.predict(x_test)
    clf_val_metrics = compute_multiclass_detection_metrics(
        t_val["threat"], clf_val_pred, THREAT_TYPES
    )
    clf_test_metrics = compute_multiclass_detection_metrics(
        t_test["threat"], clf_test_pred, THREAT_TYPES
    )

    # Companion risk model evaluation (if fitted)
    risk_metrics: Dict[str, Any] = {}
    if threat_classifier.has_risk_model:
        risk_val_pred = threat_classifier.predict_risk(x_val)
        risk_test_pred = threat_classifier.predict_risk(x_test)
        risk_metrics = {
            "validation": compute_multiclass_detection_metrics(
                t_val["risk"], risk_val_pred, RISK_LEVELS
            ),
            "test": compute_multiclass_detection_metrics(
                t_test["risk"], risk_test_pred, RISK_LEVELS
            ),
        }

    # Generate plots from held-out TEST split
    anom_cm_path = plot_confusion_matrix(
        anom_test_metrics["confusion_matrix"],
        labels=["Normal", "Suspicious"],
        title="Isolation Forest Confusion Matrix (Test Set)",
        save_path=out_dir / "anomaly_confusion_matrix.png",
    )
    anom_dist_path = plot_anomaly_score_distribution(
        scores=anom_test_scores,
        y_true_label=t_test["label"],
        save_path=out_dir / "anomaly_score_distribution.png",
    )
    threat_cm_path = plot_confusion_matrix(
        clf_test_metrics["confusion_matrix"],
        labels=list(THREAT_TYPES),
        title="Random Forest Threat Classifier Confusion Matrix (Test Set)",
        save_path=out_dir / "threat_confusion_matrix.png",
    )

    report: Dict[str, Any] = {
        "anomaly_detection": {
            "validation": anom_val_metrics,
            "test": anom_test_metrics,
        },
        "threat_classification": {
            "validation": {
                k: v for k, v in clf_val_metrics.items() if k != "classification_report_text"
            },
            "test": {
                k: v for k, v in clf_test_metrics.items() if k != "classification_report_text"
            },
        },
        "risk_classification_baseline": {
            split: {k: v for k, v in m.items() if k != "classification_report_text"}
            for split, m in risk_metrics.items()
        },
        "plots": {
            "anomaly_confusion_matrix": str(anom_cm_path),
            "anomaly_score_distribution": str(anom_dist_path),
            "threat_confusion_matrix": str(threat_cm_path),
        },
    }

    report_path = out_dir / "detection_evaluation.json"
    with report_path.open("w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)
    report["report_path"] = str(report_path)
    return report


def main() -> None:
    report = evaluate_all_detection_models()
    print("SAIL Detection Evaluation Complete")
    print(f"  JSON Report: {report['report_path']}")
    anom_t = report["anomaly_detection"]["test"]
    clf_t = report["threat_classification"]["test"]
    print(
        f"  [Test] Isolation Forest -> Acc={anom_t['accuracy']:.4f} | "
        f"Prec={anom_t['precision']:.4f} | Rec={anom_t['recall']:.4f} | "
        f"F1={anom_t['f1']:.4f} | FPR={anom_t['false_positive_rate']:.4f}"
    )
    print(
        f"  [Test] Random Forest    -> Acc={clf_t['accuracy']:.4f} | "
        f"Macro-P={clf_t['precision_macro']:.4f} | Macro-R={clf_t['recall_macro']:.4f} | "
        f"Macro-F1={clf_t['f1_macro']:.4f}"
    )
    print("  Saved plots:")
    for name, path in report["plots"].items():
        print(f"    - {name}: {path}")


if __name__ == "__main__":
    main()
