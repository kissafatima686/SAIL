"""Random Forest threat classification module for SAIL.

Classifies preprocessed network events into the 6 unified threat categories:
  0: normal
  1: login_anomaly
  2: unusual_traffic
  3: unusual_data_transfer
  4: suspicious_access
  5: suspicious_connection

Also trains a companion Random Forest risk-level model (low/medium/high/critical)
so downstream baseline communication methods (Natural Language & Manual Codebook)
can predict risk levels realistically without ever accessing ground-truth labels.

Usage:
    python -m detection.threat_classifier
"""

from __future__ import annotations

# === SAIL MODULE GUIDE ===
# Purpose: Supervised Random Forest 6-class threat classifier (99.78% Test Accuracy, 99.77% Macro-F1) + companion risk estimator.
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
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import StratifiedKFold

from config import (
    IDX_TO_RISK,
    IDX_TO_THREAT,
    MODELS_DIR,
    RANDOM_SEED,
    RISK_LEVELS,
    THREAT_TYPES,
    ensure_directories,
)
from dataset.preprocessing import FeaturePreprocessor, encode_targets, load_splits

DEFAULT_CLASSIFIER_MODEL_PATH: Path = MODELS_DIR / "threat_classifier.joblib"


class ThreatClassifier:
    """Multi-class Random Forest threat classifier with optional companion risk model."""

    def __init__(
        self,
        n_estimators: int = 200,
        max_depth: Optional[int] = 16,
        min_samples_leaf: int = 2,
        random_state: int = RANDOM_SEED,
    ) -> None:
        self.n_estimators = n_estimators
        self.max_depth = max_depth
        self.min_samples_leaf = min_samples_leaf
        self.random_state = random_state

        self.threat_model = RandomForestClassifier(
            n_estimators=n_estimators,
            max_depth=max_depth,
            min_samples_leaf=min_samples_leaf,
            class_weight="balanced_subsample",
            random_state=random_state,
            n_jobs=1,
        )
        self.risk_model = RandomForestClassifier(
            n_estimators=max(100, n_estimators - 50),
            max_depth=max_depth,
            min_samples_leaf=min_samples_leaf,
            class_weight="balanced_subsample",
            random_state=random_state + 1,
            n_jobs=1,
        )
        self.is_fitted: bool = False
        self.has_risk_model: bool = False

    def fit(
        self,
        x_train: np.ndarray,
        y_threat: np.ndarray,
        y_risk: Optional[np.ndarray] = None,
    ) -> "ThreatClassifier":
        """Fit the 6-class threat classifier (and companion risk model if provided)."""
        self.threat_model.fit(x_train, y_threat)
        self.is_fitted = True
        if y_risk is not None:
            self.risk_model.fit(x_train, y_risk)
            self.has_risk_model = True
        return self

    def predict(self, x: np.ndarray) -> np.ndarray:
        """Predict integer threat class indices (0..5)."""
        if not self.is_fitted:
            raise RuntimeError("ThreatClassifier must be fitted before predict().")
        return self.threat_model.predict(x).astype(np.int64)

    def predict_proba(self, x: np.ndarray) -> np.ndarray:
        """Predict threat class probabilities aligned with config.THREAT_TYPES (N, 6)."""
        if not self.is_fitted:
            raise RuntimeError("ThreatClassifier must be fitted before predict_proba().")
        raw_probs = self.threat_model.predict_proba(x)
        full_probs = np.zeros((len(x), len(THREAT_TYPES)), dtype=np.float32)
        for col_idx, cls_label in enumerate(self.threat_model.classes_):
            full_probs[:, int(cls_label)] = raw_probs[:, col_idx]
        return full_probs

    def predict_risk(self, x: np.ndarray) -> np.ndarray:
        """Predict integer risk level indices (0..3) using the companion model."""
        if not self.has_risk_model:
            raise RuntimeError("Companion risk model was not fitted.")
        return self.risk_model.predict(x).astype(np.int64)

    def predict_risk_proba(self, x: np.ndarray) -> np.ndarray:
        """Predict risk level probabilities aligned with config.RISK_LEVELS (N, 4)."""
        if not self.has_risk_model:
            raise RuntimeError("Companion risk model was not fitted.")
        raw_probs = self.risk_model.predict_proba(x)
        full_probs = np.zeros((len(x), len(RISK_LEVELS)), dtype=np.float32)
        for col_idx, cls_label in enumerate(self.risk_model.classes_):
            full_probs[:, int(cls_label)] = raw_probs[:, col_idx]
        return full_probs

    def predict_single(self, x_row: np.ndarray) -> Dict[str, Any]:
        """Predict threat (and risk if fitted) for a single preprocessed event."""
        arr = np.asarray(x_row, dtype=np.float32)
        if arr.ndim == 1:
            arr = arr.reshape(1, -1)

        probs = self.predict_proba(arr)[0]
        threat_idx = int(np.argmax(probs))
        result: Dict[str, Any] = {
            "threat_idx": threat_idx,
            "threat_type": IDX_TO_THREAT[threat_idx],
            "threat_confidence": float(probs[threat_idx]),
            "threat_probabilities": probs.tolist(),
        }

        if self.has_risk_model:
            r_probs = self.predict_risk_proba(arr)[0]
            risk_idx = int(np.argmax(r_probs))
            result.update(
                {
                    "risk_idx": risk_idx,
                    "risk_level": IDX_TO_RISK[risk_idx],
                    "risk_confidence": float(r_probs[risk_idx]),
                    "risk_probabilities": r_probs.tolist(),
                }
            )
        return result

    def evaluate(
        self,
        x: np.ndarray,
        y_true_threat: np.ndarray,
        y_true_risk: Optional[np.ndarray] = None,
    ) -> Dict[str, Any]:
        """Evaluate threat classification (and optional risk model) with macro metrics."""
        y_pred = self.predict(x)
        labels = list(range(len(THREAT_TYPES)))

        cm = confusion_matrix(y_true_threat, y_pred, labels=labels)
        report_dict = classification_report(
            y_true_threat,
            y_pred,
            labels=labels,
            target_names=list(THREAT_TYPES),
            output_dict=True,
            zero_division=0,
        )
        report_text = classification_report(
            y_true_threat,
            y_pred,
            labels=labels,
            target_names=list(THREAT_TYPES),
            zero_division=0,
        )

        metrics: Dict[str, Any] = {
            "accuracy": float(accuracy_score(y_true_threat, y_pred)),
            "precision_macro": float(
                precision_score(y_true_threat, y_pred, average="macro", zero_division=0)
            ),
            "recall_macro": float(
                recall_score(y_true_threat, y_pred, average="macro", zero_division=0)
            ),
            "f1_macro": float(
                f1_score(y_true_threat, y_pred, average="macro", zero_division=0)
            ),
            "f1_weighted": float(
                f1_score(y_true_threat, y_pred, average="weighted", zero_division=0)
            ),
            "confusion_matrix": cm.tolist(),
            "classification_report": report_dict,
            "classification_report_text": report_text,
        }

        if y_true_risk is not None and self.has_risk_model:
            y_pred_risk = self.predict_risk(x)
            metrics["risk_accuracy"] = float(accuracy_score(y_true_risk, y_pred_risk))
            metrics["risk_f1_macro"] = float(
                f1_score(y_true_risk, y_pred_risk, average="macro", zero_division=0)
            )

        return metrics

    def save(self, path: Optional[Path] = None) -> Path:
        if not self.is_fitted:
            raise RuntimeError("Cannot save an unfitted ThreatClassifier.")
        target = path or DEFAULT_CLASSIFIER_MODEL_PATH
        target.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "threat_model": self.threat_model,
            "risk_model": self.risk_model if self.has_risk_model else None,
            "n_estimators": self.n_estimators,
            "max_depth": self.max_depth,
            "min_samples_leaf": self.min_samples_leaf,
            "random_state": self.random_state,
            "is_fitted": self.is_fitted,
            "has_risk_model": self.has_risk_model,
        }
        joblib.dump(payload, target)
        return target

    @classmethod
    def load(cls, path: Optional[Path] = None) -> "ThreatClassifier":
        target = path or DEFAULT_CLASSIFIER_MODEL_PATH
        if not target.is_file():
            raise FileNotFoundError(
                f"Threat classifier checkpoint not found at {target}. "
                "Run `python -m detection.threat_classifier` first."
            )
        payload = joblib.load(target)
        if isinstance(payload, cls):
            return payload
        if not isinstance(payload, dict) or "threat_model" not in payload:
            raise TypeError(f"Invalid threat classifier checkpoint format in {target}.")
        obj = cls(
            n_estimators=int(payload["n_estimators"]),
            max_depth=payload["max_depth"],
            min_samples_leaf=int(payload["min_samples_leaf"]),
            random_state=int(payload["random_state"]),
        )
        obj.threat_model = payload["threat_model"]
        obj.threat_model.n_jobs = 1
        if payload.get("risk_model") is not None:
            obj.risk_model = payload["risk_model"]
            obj.risk_model.n_jobs = 1
        obj.is_fitted = bool(payload.get("is_fitted", True))
        obj.has_risk_model = bool(payload.get("has_risk_model", False))
        return obj


def compute_oof_threat_probabilities(
    x_train: np.ndarray,
    y_train_threat: np.ndarray,
    n_splits: int = 5,
    random_state: int = RANDOM_SEED,
) -> np.ndarray:
    """Compute leak-free 5-fold out-of-fold threat probabilities on train.csv for Agent A."""
    skf = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=random_state)
    oof_probs = np.zeros((len(x_train), len(THREAT_TYPES)), dtype=np.float32)

    for fold_idx, (tr_idx, va_idx) in enumerate(skf.split(x_train, y_train_threat)):
        clf = ThreatClassifier(
            n_estimators=120,
            max_depth=16,
            random_state=random_state + fold_idx,
        )
        clf.fit(x_train[tr_idx], y_train_threat[tr_idx])
        oof_probs[va_idx] = clf.predict_proba(x_train[va_idx])

    return oof_probs


def train_and_save_threat_classifier(
    save_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Load splits + preprocessor, train Random Forest classifier, evaluate, and save."""
    ensure_directories()
    train_df, val_df, test_df = load_splits()
    preprocessor = FeaturePreprocessor.load()

    x_train = preprocessor.transform(train_df)
    x_val = preprocessor.transform(val_df)
    x_test = preprocessor.transform(test_df)

    t_train = encode_targets(train_df)
    t_val = encode_targets(val_df)
    t_test = encode_targets(test_df)

    classifier = ThreatClassifier(n_estimators=200, max_depth=16, random_state=RANDOM_SEED)
    classifier.fit(x_train, t_train["threat"], t_train["risk"])
    saved_to = classifier.save(save_path)

    return {
        "saved_path": str(saved_to),
        "validation": classifier.evaluate(x_val, t_val["threat"], t_val["risk"]),
        "test": classifier.evaluate(x_test, t_test["threat"], t_test["risk"]),
    }


def main() -> None:
    report = train_and_save_threat_classifier()
    print("SAIL Random Forest Threat Classifier Trained & Saved")
    print(f"  Saved to: {report['saved_path']}")
    for split in ("validation", "test"):
        m = report[split]
        print(f"\n  [{split.upper()}]")
        print(
            f"    Accuracy={m['accuracy']:.4f} | Macro-Precision={m['precision_macro']:.4f} | "
            f"Macro-Recall={m['recall_macro']:.4f} | Macro-F1={m['f1_macro']:.4f}"
        )
        if "risk_accuracy" in m:
            print(
                f"    Companion Risk Model -> Accuracy={m['risk_accuracy']:.4f} | "
                f"Macro-F1={m['risk_f1_macro']:.4f}"
            )
        print(m["classification_report_text"])


if __name__ == "__main__":
    main()
