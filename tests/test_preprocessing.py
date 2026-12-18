"""Unit tests for Chunk 5: Leak-free preprocessing and target encoding."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from config import DEVICE_LIST, RISK_LEVELS, THREAT_TYPES
from dataset.preprocessing import FeaturePreprocessor, encode_targets, load_splits
from environment.event_generator import EventGenerator


def test_preprocessor_fits_only_on_train_without_leakage() -> None:
    gen = EventGenerator(seed=123)
    train_df = gen.generate_dataframe(200)
    val_df = gen.generate_dataframe(50)

    # Fit on train_df only
    prep = FeaturePreprocessor().fit(train_df)
    x_train = prep.transform(train_df)
    x_val = prep.transform(val_df)

    assert x_train.shape == (200, 12)
    assert x_val.shape == (50, 12)
    assert x_train.dtype == np.float32
    assert np.all(np.isfinite(x_train))
    assert np.all(np.isfinite(x_val))

    # Numerical columns on train should have ~0 mean and ~1 std
    num_means = x_train[:, :7].mean(axis=0)
    num_stds = x_train[:, :7].std(axis=0)
    assert np.allclose(num_means, 0.0, atol=1e-5)
    assert np.allclose(num_stds, 1.0, atol=1e-5)

    # Device one-hot block (last 5 columns) should sum to 1 per row
    assert np.allclose(x_train[:, 7:].sum(axis=1), 1.0)
    assert np.allclose(x_val[:, 7:].sum(axis=1), 1.0)


def test_preprocessor_ignores_ids_and_targets() -> None:
    gen = EventGenerator(seed=7)
    df = gen.generate_dataframe(40)
    prep = FeaturePreprocessor().fit(df)

    # Drop metadata & target columns completely — transform must produce identical results
    stripped = df.drop(columns=["event_id", "label", "threat_type", "risk_level"])
    assert np.allclose(prep.transform(df), prep.transform(stripped))


def test_transform_single_event_matches_batch() -> None:
    gen = EventGenerator(seed=19)
    df = gen.generate_dataframe(30)
    prep = FeaturePreprocessor().fit(df)

    batch_out = prep.transform(df)
    single_out = prep.transform_single_event(df.iloc[5].to_dict())
    assert single_out.shape == (1, 12)
    assert np.allclose(single_out[0], batch_out[5])


def test_preprocessor_save_and_load_roundtrip(tmp_path: Path) -> None:
    gen = EventGenerator(seed=5)
    df = gen.generate_dataframe(60)
    prep = FeaturePreprocessor().fit(df)
    before = prep.transform(df)

    ckpt = tmp_path / "preprocessor.joblib"
    prep.save(ckpt)
    loaded = FeaturePreprocessor.load(ckpt)
    after = loaded.transform(df)

    assert np.array_equal(before, after)
    assert loaded.get_feature_names() == prep.get_feature_names()


def test_unfitted_preprocessor_raises() -> None:
    gen = EventGenerator(seed=1)
    df = gen.generate_dataframe(10)
    prep = FeaturePreprocessor()
    with pytest.raises(RuntimeError):
        prep.transform(df)


def test_encode_targets_on_real_splits() -> None:
    train_df, val_df, test_df = load_splits()
    for df in (train_df, val_df, test_df):
        targets = encode_targets(df)
        assert set(targets.keys()) == {"label", "threat", "risk", "device"}
        assert targets["threat"].min() >= 0 and targets["threat"].max() < len(THREAT_TYPES)
        assert targets["risk"].min() >= 0 and targets["risk"].max() < len(RISK_LEVELS)
        assert targets["device"].min() >= 0 and targets["device"].max() < len(DEVICE_LIST)
        assert set(np.unique(targets["label"])).issubset({0, 1})
