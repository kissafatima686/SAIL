"""Central configuration for SAIL (Secure Agent Interaction Language).

This module serves as the single source of truth for paths, random seeds,
simulated network inventory, unified threat/risk/action taxonomies, dataset
splits, and emergent communication hyperparameters.
"""

from __future__ import annotations

# === SAIL MODULE GUIDE ===
# Purpose: Central project configuration: paths, 5 simulated hosts, 6 threat classes, 4 risk levels, seed=42, and communication hyperparameters (V=16, L=4).
# Key Libraries Used:
#   - dataclasses: dataclasses (stdlib) — clean typed configuration and result containers
#   - pathlib: pathlib (stdlib) — cross-platform file and directory path handling
# =========================


from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Tuple

# ---------------------------------------------------------------------------
# Project Paths
# ---------------------------------------------------------------------------
PROJECT_ROOT: Path = Path(__file__).resolve().parent

DATASET_DIR: Path = PROJECT_ROOT / "dataset"
MODELS_DIR: Path = PROJECT_ROOT / "models"
LOGS_DIR: Path = PROJECT_ROOT / "logs"
RESULTS_DIR: Path = PROJECT_ROOT / "results"

TRAIN_CSV: Path = DATASET_DIR / "train.csv"
VAL_CSV: Path = DATASET_DIR / "validation.csv"
TEST_CSV: Path = DATASET_DIR / "test.csv"

AUDIT_LOG_PATH: Path = LOGS_DIR / "audit_log.jsonl"
PENDING_ACTIONS_PATH: Path = LOGS_DIR / "pending_actions.jsonl"
SIMULATION_STATE_PATH: Path = LOGS_DIR / "simulation_state.json"

# ---------------------------------------------------------------------------
# Reproducibility
# ---------------------------------------------------------------------------
RANDOM_SEED: int = 42

# ---------------------------------------------------------------------------
# Simulated Network Inventory (Strictly Local / Synthetic)
# ---------------------------------------------------------------------------
DEVICES: Dict[str, Dict[str, str]] = {
    "PC-01": {
        "role": "employee_workstation",
        "description": "Employee computer (Engineering)",
        "criticality": "standard",
    },
    "PC-02": {
        "role": "employee_workstation",
        "description": "Employee computer (Operations)",
        "criticality": "standard",
    },
    "PC-03": {
        "role": "employee_workstation",
        "description": "Employee computer (Finance)",
        "criticality": "standard",
    },
    "PC-04": {
        "role": "employee_workstation",
        "description": "Employee computer (IT Administration)",
        "criticality": "elevated",
    },
    "SRV-01": {
        "role": "internal_server",
        "description": "Internal application & data server",
        "criticality": "critical",
    },
}

DEVICE_LIST: Tuple[str, ...] = tuple(DEVICES.keys())
DEVICE_TO_IDX: Dict[str, int] = {d: i for i, d in enumerate(DEVICE_LIST)}
IDX_TO_DEVICE: Dict[int, str] = {i: d for i, d in enumerate(DEVICE_LIST)}

# ---------------------------------------------------------------------------
# Unified Threat, Risk, and Defensive Action Taxonomies
# ---------------------------------------------------------------------------
THREAT_TYPES: Tuple[str, ...] = (
    "normal",
    "login_anomaly",
    "unusual_traffic",
    "unusual_data_transfer",
    "suspicious_access",
    "suspicious_connection",
)

THREAT_DISPLAY_NAMES: Dict[str, str] = {
    "normal": "Normal",
    "login_anomaly": "Login anomaly",
    "unusual_traffic": "Unusual traffic",
    "unusual_data_transfer": "Unusual data transfer",
    "suspicious_access": "Suspicious access",
    "suspicious_connection": "Suspicious connection",
}

THREAT_TO_IDX: Dict[str, int] = {t: i for i, t in enumerate(THREAT_TYPES)}
IDX_TO_THREAT: Dict[int, str] = {i: t for i, t in enumerate(THREAT_TYPES)}

RISK_LEVELS: Tuple[str, ...] = ("low", "medium", "high", "critical")

RISK_DISPLAY_NAMES: Dict[str, str] = {
    "low": "Low",
    "medium": "Medium",
    "high": "High",
    "critical": "Critical",
}

RISK_TO_IDX: Dict[str, int] = {r: i for i, r in enumerate(RISK_LEVELS)}
IDX_TO_RISK: Dict[int, str] = {i: r for i, r in enumerate(RISK_LEVELS)}

DEFENSIVE_ACTIONS: Tuple[str, ...] = (
    "no_action",
    "increase_monitoring",
    "flag_device",
    "isolate_device",
    "request_investigation",
)

ACTION_DISPLAY_NAMES: Dict[str, str] = {
    "no_action": "No action",
    "increase_monitoring": "Increase monitoring",
    "flag_device": "Flag simulated device",
    "isolate_device": "Temporarily isolate simulated device",
    "request_investigation": "Request human investigation",
}

# Actions that require explicit human supervisor approval before simulated execution
CONSEQUENTIAL_ACTIONS = frozenset(
    {
        "increase_monitoring",
        "flag_device",
        "isolate_device",
        "request_investigation",
    }
)

# ---------------------------------------------------------------------------
# Feature Schema (Explicit Separation to Prevent Target Leakage)
# ---------------------------------------------------------------------------
NUMERICAL_FEATURES: Tuple[str, ...] = (
    "failed_logins",
    "requests_per_minute",
    "data_transfer_mb",
    "unusual_access",
    "connection_frequency",
    "hour_of_day",
    "event_duration",
)

CATEGORICAL_FEATURES: Tuple[str, ...] = ("device_id",)
METADATA_COLUMNS: Tuple[str, ...] = ("event_id",)
TARGET_COLUMNS: Tuple[str, ...] = ("label", "threat_type", "risk_level")


# ---------------------------------------------------------------------------
# Dataclass Configurations
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class DatasetConfig:
    """Configuration for synthetic dataset generation and stratified splits."""

    total_records: int = 12_000
    train_ratio: float = 0.70
    val_ratio: float = 0.15
    test_ratio: float = 0.15
    seed: int = RANDOM_SEED

    @property
    def train_size(self) -> int:
        return int(round(self.total_records * self.train_ratio))

    @property
    def val_size(self) -> int:
        return int(round(self.total_records * self.val_ratio))

    @property
    def test_size(self) -> int:
        return self.total_records - self.train_size - self.val_size


@dataclass(frozen=True)
class CommunicationConfig:
    """Configuration for the emergent communication neural agents and channel."""

    vocab_size: int = 16
    message_length: int = 4
    hidden_dim: int = 64
    embedding_dim: int = 32
    dropout: float = 0.1
    temperature_start: float = 2.0
    temperature_end: float = 0.5
    temperature_decay: float = 0.94
    batch_size: int = 128
    learning_rate: float = 1e-3
    weight_decay: float = 1e-4
    epochs: int = 60
    early_stopping_patience: int = 10
    length_reg_weight: float = 0.0
    corruption_rate: float = 0.0
    dropout_rate: float = 0.0
    confidence_threshold: float = 0.60
    model_version: str = "sail-comm-v1.0"
    seed: int = RANDOM_SEED


DEFAULT_DATASET_CONFIG = DatasetConfig()
DEFAULT_COMM_CONFIG = CommunicationConfig()


def ensure_directories() -> None:
    """Create all runtime output directories if they do not exist."""
    for directory in (DATASET_DIR, MODELS_DIR, LOGS_DIR, RESULTS_DIR):
        directory.mkdir(parents=True, exist_ok=True)
