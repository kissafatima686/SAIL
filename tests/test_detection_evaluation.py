"""Unit tests for Chunk 8: Detection evaluation metrics and plot generation."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from detection.evaluate_detection import evaluate_all_detection_models
from evaluation.detection_metrics import (
    compute_binary_detection_metrics,
    compute_multiclass_detection_metrics,
)


def test_binary_and_multiclass_metric_helpers() -> None:
    y_true = np.array([0, 0, 0, 1, 1, 1])
    y_pred = np.array([0, 0, 1, 1, 1, 0])
    m = compute_binary_detection_metrics(y_true, y_pred)
    assert m["false_positives"] == 1
    assert m["false_negatives"] == 1
    assert abs(m["false_positive_rate"] - (1 / 3)) < 1e-6

    mc = compute_multiclass_detection_metrics(
        np.array([0, 1, 2, 0, 1, 2]),
        np.array([0, 1, 2, 0, 1, 1]),
        class_names=["a", "b", "c"],
    )
    assert 0.0 < mc["f1_macro"] < 1.0
    assert len(mc["confusion_matrix"]) == 3


def test_evaluate_all_detection_models_generates_report_and_plots(tmp_path: Path) -> None:
    report = evaluate_all_detection_models(output_dir=tmp_path)

    report_path = Path(report["report_path"])
    assert report_path.is_file()
    loaded = json.loads(report_path.read_text(encoding="utf-8"))
    assert "anomaly_detection" in loaded
    assert "threat_classification" in loaded

    for plot_path_str in report["plots"].values():
        p = Path(plot_path_str)
        assert p.is_file() and p.stat().st_size > 1000
