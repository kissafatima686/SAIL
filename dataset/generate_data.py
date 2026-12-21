"""Reproducible synthetic dataset generation and stratified splitting for SAIL.

Generates 12,000 synthetic network events and splits them 70% / 15% / 15% into:
  - dataset/train.csv      (8,400 rows)
  - dataset/validation.csv (1,800 rows)
  - dataset/test.csv       (1,800 rows)

IMPORTANT:
- Splitting happens BEFORE any preprocessing (scaling/encoding) is fitted.
- Feature deduplication prevents duplicate leakage across splits.
- Synthetic data is for controlled ML research and does NOT represent real-world
  enterprise network traffic.

Usage:
    python -m dataset.generate_data
"""

from __future__ import annotations

# === SAIL MODULE GUIDE ===
# Purpose: Reproducible synthetic cybersecurity dataset generator (12,000 events, stratified 70/15/15 split, seed=42, zero cross-split duplicates).
# Key Libraries Used:
#   - json: json (stdlib) — reading/writing structured JSON reports and append-only JSONL audit logs
#   - pathlib: pathlib (stdlib) — cross-platform file and directory path handling
#   - pandas: Pandas — loading, inspecting, and manipulating tabular CSV datasets
#   - sklearn: Scikit-learn — Isolation Forest, Random Forest, preprocessing (StandardScaler/OneHotEncoder), and ML metrics
# =========================


import json
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import pandas as pd
from sklearn.model_selection import train_test_split

from config import (
    DATASET_DIR,
    DEFAULT_DATASET_CONFIG,
    DatasetConfig,
    TEST_CSV,
    TRAIN_CSV,
    VAL_CSV,
    ensure_directories,
)
from environment.event_generator import EventGenerator, FEATURE_KEY_COLUMNS


def _build_stratify_key(df: pd.DataFrame) -> pd.Series:
    """Build a stratification key balancing threat_type, risk_level, and device_id."""
    full_key = (
        df["threat_type"].astype(str)
        + "__"
        + df["risk_level"].astype(str)
        + "__"
        + df["device_id"].astype(str)
    )
    # train_test_split requires at least 2 samples per stratum in both split stages
    if int(full_key.value_counts().min()) >= 4:
        return full_key

    fallback_key = df["threat_type"].astype(str) + "__" + df["risk_level"].astype(str)
    if int(fallback_key.value_counts().min()) >= 4:
        return fallback_key

    return df["threat_type"].astype(str)


def generate_splits(
    cfg: DatasetConfig = DEFAULT_DATASET_CONFIG,
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Generate the full synthetic dataset and return (train_df, val_df, test_df)."""
    generator = EventGenerator(seed=cfg.seed)
    full_df = generator.generate_dataframe(n_events=cfg.total_records, avoid_duplicates=True)

    strat_key = _build_stratify_key(full_df)
    holdout_ratio = cfg.val_ratio + cfg.test_ratio

    train_df, temp_df = train_test_split(
        full_df,
        test_size=holdout_ratio,
        random_state=cfg.seed,
        stratify=strat_key,
    )

    temp_strat_key = _build_stratify_key(temp_df)
    relative_test_ratio = cfg.test_ratio / holdout_ratio

    val_df, test_df = train_test_split(
        temp_df,
        test_size=relative_test_ratio,
        random_state=cfg.seed,
        stratify=temp_strat_key,
    )

    train_df = train_df.reset_index(drop=True)
    val_df = val_df.reset_index(drop=True)
    test_df = test_df.reset_index(drop=True)
    return train_df, val_df, test_df


def _count_cross_split_duplicates(
    train_df: pd.DataFrame, val_df: pd.DataFrame, test_df: pd.DataFrame
) -> int:
    """Count exact feature-row overlaps across train, validation, and test splits."""
    cols = list(FEATURE_KEY_COLUMNS)
    train_set = set(train_df[cols].itertuples(index=False, name=None))
    val_set = set(val_df[cols].itertuples(index=False, name=None))
    test_set = set(test_df[cols].itertuples(index=False, name=None))
    return (
        len(train_set & val_set)
        + len(train_set & test_set)
        + len(val_set & test_set)
    )


def generate_and_save_datasets(
    cfg: DatasetConfig = DEFAULT_DATASET_CONFIG,
    output_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """Generate train/validation/test CSVs and save a JSON summary report."""
    ensure_directories()
    target_dir = output_dir or DATASET_DIR
    target_dir.mkdir(parents=True, exist_ok=True)

    train_path = target_dir / TRAIN_CSV.name
    val_path = target_dir / VAL_CSV.name
    test_path = target_dir / TEST_CSV.name
    summary_path = target_dir / "dataset_summary.json"

    train_df, val_df, test_df = generate_splits(cfg=cfg)
    cross_dups = _count_cross_split_duplicates(train_df, val_df, test_df)

    train_df.to_csv(train_path, index=False)
    val_df.to_csv(val_path, index=False)
    test_df.to_csv(test_path, index=False)

    summary: Dict[str, Any] = {
        "disclaimer": (
            "Synthetic dataset generated from documented scenario distributions "
            "for controlled ML research. Does NOT represent real-world network traffic."
        ),
        "seed": cfg.seed,
        "total_records": len(train_df) + len(val_df) + len(test_df),
        "splits": {
            "train": len(train_df),
            "validation": len(val_df),
            "test": len(test_df),
        },
        "cross_split_feature_duplicates": cross_dups,
        "threat_distribution_train": train_df["threat_type"].value_counts().to_dict(),
        "risk_distribution_train": train_df["risk_level"].value_counts().to_dict(),
        "device_distribution_train": train_df["device_id"].value_counts().to_dict(),
        "paths": {
            "train": str(train_path),
            "validation": str(val_path),
            "test": str(test_path),
        },
    }

    with summary_path.open("w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)

    return summary


def main() -> None:
    summary = generate_and_save_datasets()
    print("SAIL Synthetic Dataset Generated Successfully")
    print(f"  Seed:  {summary['seed']}")
    print(f"  Total: {summary['total_records']} records")
    print(
        f"  Splits: train={summary['splits']['train']}, "
        f"val={summary['splits']['validation']}, "
        f"test={summary['splits']['test']}"
    )
    print(f"  Cross-split feature duplicates: {summary['cross_split_feature_duplicates']}")
    print("  Train threat counts:", summary["threat_distribution_train"])
    print("  Train risk counts:  ", summary["risk_distribution_train"])


if __name__ == "__main__":
    main()
