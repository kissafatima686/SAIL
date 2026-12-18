"""Tests for Chunk 2: Project structure, package imports, and central config."""

from __future__ import annotations

import importlib
import math
from pathlib import Path

import config


def test_required_directories_exist() -> None:
    """All core SAIL packages and output folders must exist."""
    expected_dirs = [
        "dataset",
        "environment",
        "detection",
        "agents",
        "communication",
        "training",
        "defense",
        "monitoring",
        "evaluation",
        "models",
        "logs",
        "results",
        "tests",
    ]
    for dirname in expected_dirs:
        path = config.PROJECT_ROOT / dirname
        assert path.is_dir(), f"Missing directory: {path}"


def test_gitkeep_files_exist() -> None:
    """Runtime artifact folders should include .gitkeep files."""
    for folder in (config.MODELS_DIR, config.LOGS_DIR, config.RESULTS_DIR):
        assert (folder / ".gitkeep").is_file()


def test_packages_are_importable() -> None:
    """Every SAIL subpackage must be importable."""
    packages = [
        "dataset",
        "environment",
        "detection",
        "agents",
        "communication",
        "training",
        "defense",
        "monitoring",
        "evaluation",
    ]
    for pkg in packages:
        mod = importlib.import_module(pkg)
        assert mod is not None


def test_taxonomy_consistency() -> None:
    """Unified devices, threats, risk levels, and actions must stay aligned."""
    assert len(config.DEVICE_LIST) == 5
    assert "SRV-01" in config.DEVICES
    assert len(config.THREAT_TYPES) == 6
    assert set(config.THREAT_TYPES) == set(config.THREAT_DISPLAY_NAMES.keys())
    assert len(config.RISK_LEVELS) == 4
    assert set(config.RISK_LEVELS) == set(config.RISK_DISPLAY_NAMES.keys())
    assert len(config.DEFENSIVE_ACTIONS) == 5
    assert "no_action" not in config.CONSEQUENTIAL_ACTIONS
    assert config.CONSEQUENTIAL_ACTIONS.issubset(set(config.DEFENSIVE_ACTIONS))


def test_no_target_or_id_leakage_in_feature_lists() -> None:
    """Metadata IDs and target labels must be disjoint from model input features."""
    input_features = set(config.NUMERICAL_FEATURES) | set(config.CATEGORICAL_FEATURES)
    assert input_features.isdisjoint(set(config.METADATA_COLUMNS))
    assert input_features.isdisjoint(set(config.TARGET_COLUMNS))


def test_dataset_split_ratios_sum_to_one() -> None:
    """Train/validation/test split ratios must sum to 1.0 and preserve total count."""
    ds = config.DEFAULT_DATASET_CONFIG
    assert math.isclose(ds.train_ratio + ds.val_ratio + ds.test_ratio, 1.0, rel_tol=1e-9)
    assert ds.train_size + ds.val_size + ds.test_size == ds.total_records
    assert ds.train_size == 8400
    assert ds.val_size == 1800
    assert ds.test_size == 1800


def test_ensure_directories_creates_runtime_paths() -> None:
    """ensure_directories should succeed without error and verify paths exist."""
    config.ensure_directories()
    for p in (config.DATASET_DIR, config.MODELS_DIR, config.LOGS_DIR, config.RESULTS_DIR):
        assert isinstance(p, Path) and p.is_dir()
