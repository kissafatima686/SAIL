"""Synthetic network event generator for SAIL.

Generates individual live simulated events (for the terminal workflow) and
reproducible batches of events (for dataset creation and experiments).
"""

from __future__ import annotations

# === SAIL MODULE GUIDE ===
# Purpose: Generates individual or batch simulated network telemetry events from documented scenario distributions.
# Key Libraries Used:
#   - numpy: NumPy — fast numerical arrays, synthetic distributions, and pure-NumPy inference
#   - pandas: Pandas — loading, inspecting, and manipulating tabular CSV datasets
# =========================


from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

import numpy as np
import pandas as pd

from config import (
    CATEGORICAL_FEATURES,
    DEVICE_LIST,
    METADATA_COLUMNS,
    NUMERICAL_FEATURES,
    RANDOM_SEED,
    TARGET_COLUMNS,
    THREAT_TYPES,
)
from environment.network_simulator import NetworkSimulator
from environment.scenarios import SCENARIO_SPECS, sample_scenario_features

ORDERED_COLUMNS: Tuple[str, ...] = (
    METADATA_COLUMNS + CATEGORICAL_FEATURES + NUMERICAL_FEATURES + TARGET_COLUMNS
)

FEATURE_KEY_COLUMNS: Tuple[str, ...] = CATEGORICAL_FEATURES + NUMERICAL_FEATURES


class EventGenerator:
    """Reproducible generator of synthetic cybersecurity network events."""

    def __init__(
        self,
        seed: int = RANDOM_SEED,
        simulator: Optional[NetworkSimulator] = None,
        start_id: int = 1,
    ) -> None:
        self.seed = seed
        self.rng = np.random.default_rng(seed)
        self.simulator = simulator
        self._next_id = start_id
        self._seen_feature_keys: Set[Tuple[Any, ...]] = set()

    def _allocate_event_id(self) -> str:
        event_id = f"EVT-{self._next_id:06d}"
        self._next_id += 1
        return event_id

    @staticmethod
    def _feature_signature(event: Dict[str, Any]) -> Tuple[Any, ...]:
        return tuple(event[col] for col in FEATURE_KEY_COLUMNS)

    def _choose_threat_type(self, weights: Optional[Sequence[float]] = None) -> str:
        if weights is None:
            probs = np.array(
                [SCENARIO_SPECS[t].default_weight for t in THREAT_TYPES], dtype=float
            )
        else:
            probs = np.array(weights, dtype=float)
        probs = probs / probs.sum()
        return str(self.rng.choice(THREAT_TYPES, p=probs))

    def _choose_device_id(self) -> str:
        return str(self.rng.choice(DEVICE_LIST))

    def generate_single_event(
        self,
        threat_type: Optional[str] = None,
        device_id: Optional[str] = None,
        target_risk: Optional[str] = None,
        weights: Optional[Sequence[float]] = None,
        avoid_duplicates: bool = True,
        excluded_combinations: Optional[Set[Tuple[str, str, str]]] = None,
        max_attempts: int = 50,
    ) -> Dict[str, Any]:
        """Generate a single synthetic network event.

        Args:
            threat_type: Specific threat class or None to sample by scenario weights.
            device_id: Specific simulated host or None to sample uniformly.
            target_risk: Optional desired risk level.
            weights: Optional sampling weights aligned with config.THREAT_TYPES.
            avoid_duplicates: Resample if an exact feature-tuple match was already seen.
            excluded_combinations: Optional set of (threat_type, risk_level, device_id)
                tuples to exclude (used in generalization holdout experiments).
            max_attempts: Maximum resampling attempts before raising RuntimeError.
        """
        for _ in range(max_attempts):
            chosen_threat = threat_type or self._choose_threat_type(weights)
            chosen_device = device_id or self._choose_device_id()

            event = sample_scenario_features(
                threat_type=chosen_threat,
                device_id=chosen_device,
                rng=self.rng,
                target_risk=target_risk,
            )

            combo = (event["threat_type"], event["risk_level"], event["device_id"])
            if excluded_combinations and combo in excluded_combinations:
                continue

            sig = self._feature_signature(event)
            if avoid_duplicates and sig in self._seen_feature_keys:
                continue

            if avoid_duplicates:
                self._seen_feature_keys.add(sig)

            event["event_id"] = self._allocate_event_id()
            ordered_event = {col: event[col] for col in ORDERED_COLUMNS}

            if self.simulator is not None:
                self.simulator.record_event_on_device(
                    device_id=ordered_event["device_id"],
                    is_suspicious=bool(ordered_event["label"] == 1),
                )

            return ordered_event

        raise RuntimeError(
            "Unable to sample a valid non-duplicate event within max_attempts. "
            "Check excluded_combinations or requested constraints."
        )

    def generate_events(
        self,
        n_events: int,
        weights: Optional[Sequence[float]] = None,
        avoid_duplicates: bool = True,
        excluded_combinations: Optional[Set[Tuple[str, str, str]]] = None,
    ) -> List[Dict[str, Any]]:
        """Generate a list of n_events synthetic network events."""
        if n_events <= 0:
            raise ValueError(f"n_events must be positive, got {n_events}.")
        return [
            self.generate_single_event(
                weights=weights,
                avoid_duplicates=avoid_duplicates,
                excluded_combinations=excluded_combinations,
            )
            for _ in range(n_events)
        ]

    def generate_dataframe(
        self,
        n_events: int,
        weights: Optional[Sequence[float]] = None,
        avoid_duplicates: bool = True,
        excluded_combinations: Optional[Set[Tuple[str, str, str]]] = None,
    ) -> pd.DataFrame:
        """Generate a pandas DataFrame of n_events synthetic network events."""
        records = self.generate_events(
            n_events=n_events,
            weights=weights,
            avoid_duplicates=avoid_duplicates,
            excluded_combinations=excluded_combinations,
        )
        return pd.DataFrame(records, columns=list(ORDERED_COLUMNS))
