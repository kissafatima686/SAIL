"""Leak-free feature preprocessing and target encoding for SAIL.

CRITICAL DATA-LEAKAGE RULES:
1. Fit FeaturePreprocessor strictly on train.csv ONLY.
2. Transform validation.csv, test.csv, and live events using the train-fitted object.
3. Never include event_id or target columns (label, threat_type, risk_level) in
   the input feature matrix.

Usage:
    python -m dataset.preprocessing
"""

from __future__ import annotations

# === SAIL MODULE GUIDE ===
# Purpose: Leakage-free feature preprocessor fitting StandardScaler + OneHotEncoder strictly on train.csv (12 output dimensions).
# Key Libraries Used:
#   - pathlib: pathlib (stdlib) — cross-platform file and directory path handling
#   - joblib: Joblib — saving and loading trained Scikit-learn models & preprocessors to disk
#   - numpy: NumPy — fast numerical arrays, synthetic distributions, and pure-NumPy inference
#   - pandas: Pandas — loading, inspecting, and manipulating tabular CSV datasets
#   - sklearn: Scikit-learn — Isolation Forest, Random Forest, preprocessing (StandardScaler/OneHotEncoder), and ML metrics
# =========================


from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from config import (
    CATEGORICAL_FEATURES,
    DEVICE_LIST,
    DEVICE_TO_IDX,
    MODELS_DIR,
    NUMERICAL_FEATURES,
    RISK_TO_IDX,
    TEST_CSV,
    THREAT_TO_IDX,
    TRAIN_CSV,
    VAL_CSV,
    ensure_directories,
)

DEFAULT_PREPROCESSOR_PATH: Path = MODELS_DIR / "preprocessor.joblib"
INPUT_FEATURE_COLUMNS: Tuple[str, ...] = NUMERICAL_FEATURES + CATEGORICAL_FEATURES


class FeaturePreprocessor:
    """Scales numerical features and one-hot encodes device_id without leakage."""

    def __init__(self) -> None:
        self.transformer = ColumnTransformer(
            transformers=[
                ("num", StandardScaler(), list(NUMERICAL_FEATURES)),
                (
                    "cat",
                    OneHotEncoder(
                        categories=[list(DEVICE_LIST)],
                        sparse_output=False,
                        handle_unknown="error",
                    ),
                    list(CATEGORICAL_FEATURES),
                ),
            ],
            remainder="drop",
            verbose_feature_names_out=True,
        )
        self.is_fitted: bool = False

    def _select_inputs(self, df: pd.DataFrame) -> pd.DataFrame:
        missing = [col for col in INPUT_FEATURE_COLUMNS if col not in df.columns]
        if missing:
            raise ValueError(f"Missing required input feature columns: {missing}")
        return df.loc[:, list(INPUT_FEATURE_COLUMNS)].copy()

    def fit(self, train_df: pd.DataFrame) -> "FeaturePreprocessor":
        """Fit scalers and encoders on training data ONLY."""
        x_in = self._select_inputs(train_df)
        self.transformer.fit(x_in)
        self.is_fitted = True
        return self

    def transform(self, df: pd.DataFrame) -> np.ndarray:
        """Transform a DataFrame into a float32 feature matrix of shape (N, 12)."""
        if not self.is_fitted:
            raise RuntimeError("FeaturePreprocessor must be fitted on training data before transform().")
        x_in = self._select_inputs(df)
        transformed = self.transformer.transform(x_in)
        return np.asarray(transformed, dtype=np.float32)

    def fit_transform(self, train_df: pd.DataFrame) -> np.ndarray:
        """Fit on training data and return transformed training features."""
        return self.fit(train_df).transform(train_df)

    def transform_single_event(self, event: Dict[str, Any]) -> np.ndarray:
        """Transform a single event dictionary into shape (1, 12) float32 array."""
        row = {col: event[col] for col in INPUT_FEATURE_COLUMNS}
        return self.transform(pd.DataFrame([row]))

    def get_feature_names(self) -> List[str]:
        """Return ordered output feature names after transformation."""
        if not self.is_fitted:
            raise RuntimeError("Call fit() before get_feature_names().")
        return [str(name) for name in self.transformer.get_feature_names_out()]

    @property
    def output_dim(self) -> int:
        return len(NUMERICAL_FEATURES) + len(DEVICE_LIST)

    def save(self, path: Optional[Path] = None) -> Path:
        """Save fitted preprocessor state dict to disk using joblib."""
        if not self.is_fitted:
            raise RuntimeError("Cannot save an unfitted FeaturePreprocessor.")
        target = path or DEFAULT_PREPROCESSOR_PATH
        target.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "transformer": self.transformer,
            "is_fitted": self.is_fitted,
        }
        joblib.dump(payload, target)
        return target

    @classmethod
    def load(cls, path: Optional[Path] = None) -> "FeaturePreprocessor":
        """Load a previously saved FeaturePreprocessor from disk."""
        target = path or DEFAULT_PREPROCESSOR_PATH
        if not target.is_file():
            raise FileNotFoundError(
                f"Preprocessor checkpoint not found at {target}. "
                "Run `python -m dataset.preprocessing` first."
            )
        payload = joblib.load(target)
        if isinstance(payload, cls):
            return payload
        if not isinstance(payload, dict) or "transformer" not in payload:
            raise TypeError(f"Invalid preprocessor checkpoint format in {target}.")
        obj = cls()
        obj.transformer = payload["transformer"]
        obj.is_fitted = bool(payload.get("is_fitted", True))
        return obj


def encode_targets(df: pd.DataFrame) -> Dict[str, np.ndarray]:
    """Convert string/binary target columns into integer class index arrays."""
    unknown_threats = set(df["threat_type"].unique()) - set(THREAT_TO_IDX.keys())
    if unknown_threats:
        raise ValueError(f"Unknown threat_type values: {unknown_threats}")

    unknown_risks = set(df["risk_level"].unique()) - set(RISK_TO_IDX.keys())
    if unknown_risks:
        raise ValueError(f"Unknown risk_level values: {unknown_risks}")

    unknown_devices = set(df["device_id"].unique()) - set(DEVICE_TO_IDX.keys())
    if unknown_devices:
        raise ValueError(f"Unknown device_id values: {unknown_devices}")

    return {
        "label": df["label"].to_numpy(dtype=np.int64),
        "threat": df["threat_type"].map(THREAT_TO_IDX).to_numpy(dtype=np.int64),
        "risk": df["risk_level"].map(RISK_TO_IDX).to_numpy(dtype=np.int64),
        "device": df["device_id"].map(DEVICE_TO_IDX).to_numpy(dtype=np.int64),
    }


def load_splits(
    train_path: Path = TRAIN_CSV,
    val_path: Path = VAL_CSV,
    test_path: Path = TEST_CSV,
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Load train, validation, and test CSV splits from disk."""
    for split_name, path in (("train", train_path), ("validation", val_path), ("test", test_path)):
        if not path.is_file():
            raise FileNotFoundError(
                f"Missing {split_name} split at {path}. "
                "Run `python -m dataset.generate_data` first."
            )
    return pd.read_csv(train_path), pd.read_csv(val_path), pd.read_csv(test_path)


def fit_and_save_preprocessor(
    save_path: Optional[Path] = None,
) -> Tuple[FeaturePreprocessor, Dict[str, Tuple[int, int]]]:
    """Fit preprocessor on train.csv only, verify all splits, and persist to disk."""
    ensure_directories()
    train_df, val_df, test_df = load_splits()

    preprocessor = FeaturePreprocessor()
    x_train = preprocessor.fit_transform(train_df)
    x_val = preprocessor.transform(val_df)
    x_test = preprocessor.transform(test_df)

    for name, arr in (("train", x_train), ("validation", x_val), ("test", x_test)):
        if not np.all(np.isfinite(arr)):
            raise ValueError(f"Non-finite values detected in transformed {name} features.")

    saved_to = preprocessor.save(save_path)
    shapes = {
        "train": tuple(x_train.shape),
        "validation": tuple(x_val.shape),
        "test": tuple(x_test.shape),
        "saved_path": str(saved_to),
    }
    return preprocessor, shapes


def main() -> None:
    preprocessor, info = fit_and_save_preprocessor()
    print("SAIL Preprocessor Fitted (Train-Only) and Saved Successfully")
    print(f"  Saved to:      {info['saved_path']}")
    print(f"  Output dim:    {preprocessor.output_dim}")
    print(f"  Feature names: {preprocessor.get_feature_names()}")
    print(f"  Train shape:   {info['train']}")
    print(f"  Val shape:     {info['validation']}")
    print(f"  Test shape:    {info['test']}")


if __name__ == "__main__":
    main()
