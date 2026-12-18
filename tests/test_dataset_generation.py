"""Unit tests for Chunk 4: Event generator and synthetic dataset generation."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from config import DEVICE_LIST, DatasetConfig, RISK_LEVELS, THREAT_TYPES
from dataset.generate_data import generate_and_save_datasets
from environment.event_generator import EventGenerator, ORDERED_COLUMNS
from environment.network_simulator import NetworkSimulator


def test_event_generator_reproducibility_and_simulator_hooks() -> None:
    sim = NetworkSimulator()
    sim.start()
    gen1 = EventGenerator(seed=42, simulator=sim)
    gen2 = EventGenerator(seed=42)

    batch1 = gen1.generate_events(25)
    batch2 = gen2.generate_events(25)

    assert batch1 == batch2
    assert len({e["event_id"] for e in batch1}) == 25
    assert sim.total_events_processed == 25
    suspicious_count = sum(1 for e in batch1 if e["label"] == 1)
    assert sum(d.active_alerts for d in sim.devices.values()) == suspicious_count


def test_event_generator_respects_excluded_combinations() -> None:
    excluded = {
        ("unusual_traffic", "high", "PC-04"),
        ("login_anomaly", "critical", "SRV-01"),
    }
    gen = EventGenerator(seed=99)
    df = gen.generate_dataframe(300, excluded_combinations=excluded)
    combos = set(zip(df["threat_type"], df["risk_level"], df["device_id"]))
    assert combos.isdisjoint(excluded)


def test_generate_and_save_datasets_integrity(tmp_path: Path) -> None:
    cfg = DatasetConfig(total_records=1000, train_ratio=0.70, val_ratio=0.15, test_ratio=0.15, seed=42)
    summary = generate_and_save_datasets(cfg=cfg, output_dir=tmp_path)

    assert summary["total_records"] == 1000
    assert summary["splits"] == {"train": 700, "validation": 150, "test": 150}
    assert summary["cross_split_feature_duplicates"] == 0

    train_df = pd.read_csv(tmp_path / "train.csv")
    val_df = pd.read_csv(tmp_path / "validation.csv")
    test_df = pd.read_csv(tmp_path / "test.csv")

    for df in (train_df, val_df, test_df):
        assert tuple(df.columns) == ORDERED_COLUMNS
        assert int(df.isna().sum().sum()) == 0
        assert set(df["threat_type"].unique()) == set(THREAT_TYPES)
        assert set(df["device_id"].unique()) == set(DEVICE_LIST)
        assert set(df["risk_level"].unique()).issubset(set(RISK_LEVELS))

    # Event IDs must be strictly disjoint across splits
    all_ids = set(train_df["event_id"]) | set(val_df["event_id"]) | set(test_df["event_id"])
    assert len(all_ids) == 1000
