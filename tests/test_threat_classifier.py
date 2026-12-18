"""Unit tests for Chunk 7: Random Forest threat classification."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from config import RISK_LEVELS, THREAT_TYPES
from dataset.preprocessing import FeaturePreprocessor, encode_targets
from detection.threat_classifier import ThreatClassifier, compute_oof_threat_probabilities
from environment.event_generator import EventGenerator


def test_threat_classifier_trains_and_predicts_all_six_classes() -> None:
    gen = EventGenerator(seed=42)
    train_df = gen.generate_dataframe(900)
    test_df = gen.generate_dataframe(300)

    prep = FeaturePreprocessor().fit(train_df)
    x_train = prep.transform(train_df)
    x_test = prep.transform(test_df)
    t_train = encode_targets(train_df)
    t_test = encode_targets(test_df)

    clf = ThreatClassifier(n_estimators=80, random_state=42)
    clf.fit(x_train, t_train["threat"], t_train["risk"])

    probs = clf.predict_proba(x_test)
    assert probs.shape == (300, len(THREAT_TYPES))
    assert np.allclose(probs.sum(axis=1), 1.0, atol=1e-5)

    metrics = clf.evaluate(x_test, t_test["threat"], t_test["risk"])
    assert metrics["f1_macro"] > 0.85
    assert metrics["risk_accuracy"] > 0.75
    assert len(metrics["confusion_matrix"]) == len(THREAT_TYPES)


def test_threat_classifier_single_prediction_and_save_load(tmp_path: Path) -> None:
    gen = EventGenerator(seed=15)
    df = gen.generate_dataframe(300)
    prep = FeaturePreprocessor().fit(df)
    x = prep.transform(df)
    t = encode_targets(df)

    clf = ThreatClassifier(n_estimators=50, random_state=15).fit(x, t["threat"], t["risk"])
    single = clf.predict_single(x[0])
    assert single["threat_type"] in THREAT_TYPES
    assert single["risk_level"] in RISK_LEVELS
    assert 0.0 <= single["threat_confidence"] <= 1.0
    assert len(single["threat_probabilities"]) == len(THREAT_TYPES)

    ckpt = tmp_path / "classifier.joblib"
    clf.save(ckpt)
    loaded = ThreatClassifier.load(ckpt)
    assert np.array_equal(clf.predict(x[:20]), loaded.predict(x[:20]))
    assert np.allclose(clf.predict_proba(x[:20]), loaded.predict_proba(x[:20]))


def test_oof_threat_probabilities_shape_and_normalization() -> None:
    gen = EventGenerator(seed=33)
    df = gen.generate_dataframe(240)
    prep = FeaturePreprocessor().fit(df)
    x = prep.transform(df)
    y = encode_targets(df)["threat"]

    oof = compute_oof_threat_probabilities(x, y, n_splits=3, random_state=33)
    assert oof.shape == (240, len(THREAT_TYPES))
    assert np.allclose(oof.sum(axis=1), 1.0, atol=1e-5)


def test_unfitted_classifier_raises() -> None:
    clf = ThreatClassifier()
    with pytest.raises(RuntimeError):
        clf.predict(np.zeros((2, 12), dtype=np.float32))
