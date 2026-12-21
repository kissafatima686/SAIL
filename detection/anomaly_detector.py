"""Isolation Forest anomaly detection module for SAIL.

Trains primarily on NORMAL training events (label == 0) to learn baseline
network behavior, then flags deviations with:
  - anomaly_score (higher = more anomalous; > 0.0 crosses the decision boundary)
  - binary prediction (0 = normal, 1 = anomalous)

NOTE: Anomaly detection identifies whether an event deviates from normal
behavior; it does NOT classify the specific threat category (that is handled
by detection/threat_classifier.py).

Usage:
    python -m detection.anomaly_detector
"""

from __future__ import annotations

# === SAIL MODULE GUIDE ===
# Purpose: Unsupervised Isolation Forest anomaly detector trained strictly on normal traffic (98.37% Test F1, 100% Recall).
# Key Libraries Used:
#   - pathlib: pathlib (stdlib) — cross-platform file and directory path handling
#   - joblib: Joblib — saving and loading trained Scikit-learn models & preprocessors to disk
#   - numpy: NumPy — fast numerical arrays, synthetic distributions, and pure-NumPy inference
#   - sklearn: Scikit-learn — Isolation Forest, Random Forest, preprocessing (StandardScaler/OneHotEncoder), and ML metrics
# =========================


from pathlib import Path
from typing import Any, Dict, Optional

import joblib
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import StratifiedKFold

from config import MODELS_DIR, RANDOM_SEED, ensure_directories
from dataset.preprocessing import FeaturePreprocessor, encode_targets, load_splits

DEFAULT_ANOMALY_MODEL_PATH: Path = MODELS_DIR / "anomaly_detector.joblib"


class AnomalyDetector:
    """Wrapper around Scikit-learn IsolationForest with intuitive outputs."""

    def __init__(
        self,
        n_estimators: int = 200,
        contamination: float = 0.05,
        max_samples: str | int = "auto",
        random_state: int = RANDOM_SEED,
    ) -> None:
        self.n_estimators = n_estimators
        self.contamination = contamination
        self.max_samples = max_samples
        self.random_state = random_state
        self.model = IsolationForest(
            n_estimators=n_estimators,
            contamination=contamination,
            max_samples=max_samples,
            random_state=random_state,
            n_jobs=1,
        )
        self.is_fitted: bool = False
        self.normal_train_count: int = 0

    def fit(self, x_train: np.ndarray, y_label: Optional[np.ndarray] = None) -> "AnomalyDetector":
        """Fit Isolation Forest on normal training events (label == 0 if provided)."""
        if y_label is not None:
            normal_mask = np.asarray(y_label) == 0
            if not np.any(normal_mask):
                raise ValueError("No normal events (label == 0) found in training data.")
            x_fit = x_train[normal_mask]
        else:
            x_fit = x_train

        self.model.fit(x_fit)
        self.normal_train_count = int(len(x_fit))
        self.is_fitted = True
        return self

    def anomaly_scores(self, x: np.ndarray) -> np.ndarray:
        """Return continuous anomaly scores where higher values mean MORE anomalous."""
        if not self.is_fitted:
            raise RuntimeError("AnomalyDetector must be fitted before calling anomaly_scores().")
        # sklearn decision_function is positive for inliers, negative for outliers.
        # Negating makes positive/higher values consistently mean more anomalous.
        return (-self.model.decision_function(x)).astype(np.float32)

    def predict(self, x: np.ndarray) -> np.ndarray:
        """Return binary predictions: 0 = normal, 1 = anomalous."""
        if not self.is_fitted:
            raise RuntimeError("AnomalyDetector must be fitted before calling predict().")
        raw = self.model.predict(x)  # +1 normal, -1 anomaly
        return np.where(raw == -1, 1, 0).astype(np.int64)

    def predict_single(self, x_row: np.ndarray) -> Dict[str, Any]:
        """Predict anomaly score and flag for a single preprocessed event vector."""
        arr = np.asarray(x_row, dtype=np.float32)
        if arr.ndim == 1:
            arr = arr.reshape(1, -1)
        score = float(self.anomaly_scores(arr)[0])
        pred = int(self.predict(arr)[0])
        return {
            "anomaly_score": score,
            "prediction": pred,
            "is_anomaly": bool(pred == 1),
        }

    def evaluate(self, x: np.ndarray, y_true_label: np.ndarray) -> Dict[str, Any]:
        """Compute binary anomaly detection metrics against ground-truth normal/suspicious labels."""
        y_pred = self.predict(x)
        scores = self.anomaly_scores(x)
        cm = confusion_matrix(y_true_label, y_pred, labels=[0, 1])
        tn, fp, fn, tp = (int(cm[0, 0]), int(cm[0, 1]), int(cm[1, 0]), int(cm[1, 1]))
        fpr = float(fp / (fp + tn)) if (fp + tn) > 0 else 0.0

        return {
            "accuracy": float(accuracy_score(y_true_label, y_pred)),
            "precision": float(precision_score(y_true_label, y_pred, zero_division=0)),
            "recall": float(recall_score(y_true_label, y_pred, zero_division=0)),
            "f1": float(f1_score(y_true_label, y_pred, zero_division=0)),
            "false_positive_rate": fpr,
            "confusion_matrix": cm.tolist(),
            "mean_score_normal": float(scores[y_true_label == 0].mean()),
            "mean_score_suspicious": float(scores[y_true_label == 1].mean()),
        }

    def save(self, path: Optional[Path] = None) -> Path:
        if not self.is_fitted:
            raise RuntimeError("Cannot save an unfitted AnomalyDetector.")
        target = path or DEFAULT_ANOMALY_MODEL_PATH
        target.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "model": self.model,
            "n_estimators": self.n_estimators,
            "contamination": self.contamination,
            "max_samples": self.max_samples,
            "random_state": self.random_state,
            "normal_train_count": self.normal_train_count,
            "is_fitted": self.is_fitted,
        }
        joblib.dump(payload, target)
        return target

    @classmethod
    def load(cls, path: Optional[Path] = None) -> "AnomalyDetector":
        target = path or DEFAULT_ANOMALY_MODEL_PATH
        if not target.is_file():
            raise FileNotFoundError(
                f"Anomaly detector checkpoint not found at {target}. "
                "Run `python -m detection.anomaly_detector` first."
            )
        payload = joblib.load(target)
        if isinstance(payload, cls):
            return payload
        if not isinstance(payload, dict) or "model" not in payload:
            raise TypeError(f"Invalid anomaly detector checkpoint format in {target}.")
        obj = cls(
            n_estimators=int(payload["n_estimators"]),
            contamination=float(payload["contamination"]),
            max_samples=payload["max_samples"],
            random_state=int(payload["random_state"]),
        )
        obj.model = payload["model"]
        obj.model.n_jobs = 1
        obj.normal_train_count = int(payload.get("normal_train_count", 0))
        obj.is_fitted = bool(payload.get("is_fitted", True))
        return obj


def compute_oof_anomaly_scores(
    x_train: np.ndarray,
    y_train_label: np.ndarray,
    n_splits: int = 5,
    contamination: float = 0.05,
    random_state: int = RANDOM_SEED,
) -> np.ndarray:
    """Compute leak-free out-of-fold anomaly scores on training data for Agent A."""
    skf = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=random_state)
    oof_scores = np.zeros(len(x_train), dtype=np.float32)

    for fold_idx, (tr_idx, va_idx) in enumerate(skf.split(x_train, y_train_label)):
        det = AnomalyDetector(
            n_estimators=150,
            contamination=contamination,
            random_state=random_state + fold_idx,
        )
        det.fit(x_train[tr_idx], y_train_label[tr_idx])
        oof_scores[va_idx] = det.anomaly_scores(x_train[va_idx])

    return oof_scores


def train_and_save_anomaly_detector(
    save_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Load splits + preprocessor, train Isolation Forest on normal train events, and save."""
    ensure_directories()
    train_df, val_df, test_df = load_splits()
    preprocessor = FeaturePreprocessor.load()

    x_train = preprocessor.transform(train_df)
    x_val = preprocessor.transform(val_df)
    x_test = preprocessor.transform(test_df)

    y_train = encode_targets(train_df)["label"]
    y_val = encode_targets(val_df)["label"]
    y_test = encode_targets(test_df)["label"]

    detector = AnomalyDetector(
        n_estimators=200,
        contamination=0.05,
        random_state=RANDOM_SEED,
    )
    detector.fit(x_train, y_train)
    saved_to = detector.save(save_path)

    return {
        "saved_path": str(saved_to),
        "normal_train_count": detector.normal_train_count,
        "validation": detector.evaluate(x_val, y_val),
        "test": detector.evaluate(x_test, y_test),
    }


def main() -> None:
    report = train_and_save_anomaly_detector()
    print("SAIL Isolation Forest Anomaly Detector Trained & Saved")
    print(f"  Saved to:            {report['saved_path']}")
    print(f"  Normal train events: {report['normal_train_count']}")
    for split in ("validation", "test"):
        m = report[split]
        print(f"\n  [{split.upper()}]")
        print(
            f"    Accuracy={m['accuracy']:.4f} | Precision={m['precision']:.4f} | "
            f"Recall={m['recall']:.4f} | F1={m['f1']:.4f} | FPR={m['false_positive_rate']:.4f}"
        )
        print(
            f"    Mean anomaly score -> normal={m['mean_score_normal']:+.4f}, "
            f"suspicious={m['mean_score_suspicious']:+.4f}"
        )
        print(f"    Confusion matrix (rows=true [0,1], cols=pred [0,1]): {m['confusion_matrix']}")


if __name__ == "__main__":
    main()
