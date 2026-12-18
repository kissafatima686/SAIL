"""Unit tests for Chunk 6: Isolation Forest anomaly detection."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from dataset.preprocessing import FeaturePreprocessor, encode_targets
from detection.anomaly_detector import AnomalyDetector, compute_oof_anomaly_scores
from environment.event_generator import EventGenerator


def test_anomaly_detector_trains_on_normal_and_separates_suspicious() -> None:
    gen = EventGenerator(seed=42)
    train_df = gen.generate_dataframe(600)
    test_df = gen.generate_dataframe(300)

    prep = FeaturePreprocessor().fit(train_df)
    x_train = prep.transform(train_df)
    x_test = prep.transform(test_df)
    y_train = encode_targets(train_df)["label"]
    y_test = encode_targets(test_df)["label"]

    det = AnomalyDetector(n_estimators=100, contamination=0.05, random_state=42)
    det.fit(x_train, y_train)

    assert det.is_fitted
    assert det.normal_train_count == int((y_train == 0).sum())

    metrics = det.evaluate(x_test, y_test)
    assert metrics["mean_score_suspicious"] > metrics["mean_score_normal"]
    assert metrics["recall"] > 0.75
    assert metrics["false_positive_rate"] < 0.15


def test_anomaly_detector_single_prediction_and_save_load(tmp_path: Path) -> None:
    gen = EventGenerator(seed=11)
    df = gen.generate_dataframe(250)
    prep = FeaturePreprocessor().fit(df)
    x = prep.transform(df)
    y = encode_targets(df)["label"]

    det = AnomalyDetector(n_estimators=50, random_state=11).fit(x, y)
    single = det.predict_single(x[0])
    assert set(single.keys()) == {"anomaly_score", "prediction", "is_anomaly"}
    assert single["prediction"] in (0, 1)

    ckpt = tmp_path / "anomaly.joblib"
    det.save(ckpt)
    loaded = AnomalyDetector.load(ckpt)
    assert np.allclose(det.anomaly_scores(x[:20]), loaded.anomaly_scores(x[:20]))
    assert np.array_equal(det.predict(x[:20]), loaded.predict(x[:20]))


def test_oof_anomaly_scores_shape_and_finiteness() -> None:
    gen = EventGenerator(seed=21)
    df = gen.generate_dataframe(200)
    prep = FeaturePreprocessor().fit(df)
    x = prep.transform(df)
    y = encode_targets(df)["label"]

    oof = compute_oof_anomaly_scores(x, y, n_splits=3, random_state=21)
    assert oof.shape == (200,)
    assert oof.dtype == np.float32
    assert np.all(np.isfinite(oof))
    assert oof[y == 1].mean() > oof[y == 0].mean()


def test_unfitted_anomaly_detector_raises() -> None:
    det = AnomalyDetector()
    with pytest.raises(RuntimeError):
        det.predict(np.zeros((2, 12), dtype=np.float32))
