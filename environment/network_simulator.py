"""Controlled local simulated organization network for SAIL.

SAFETY NOTICE:
This simulator operates exclusively on in-memory Python objects and local JSON
state files. It NEVER scans networks, opens sockets, modifies OS firewalls, or
interacts with real computers.
"""

from __future__ import annotations

# === SAIL MODULE GUIDE ===
# Purpose: Controlled local 5-host virtual organization network (PC-01..PC-04, SRV-01) with persistent JSON state.
# Key Libraries Used:
#   - dataclasses: dataclasses (stdlib) — clean typed configuration and result containers
#   - datetime: datetime (stdlib) — consistent UTC ISO-8601 timestamps across all audit logs
#   - json: json (stdlib) — reading/writing structured JSON reports and append-only JSONL audit logs
#   - pathlib: pathlib (stdlib) — cross-platform file and directory path handling
# =========================


from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from config import DEVICES, DEVICE_LIST, SIMULATION_STATE_PATH

VALID_DEVICE_STATUSES = frozenset(
    {
        "normal",
        "monitored",
        "flagged",
        "isolated",
        "under_investigation",
    }
)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class SimulatedDevice:
    """Represents one simulated host in the organization's local sandbox."""

    device_id: str
    role: str
    description: str
    criticality: str
    status: str = "normal"
    active_alerts: int = 0
    last_updated: str = field(default_factory=_utc_now_iso)
    history: List[Dict[str, str]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SimulatedDevice":
        return cls(
            device_id=data["device_id"],
            role=data["role"],
            description=data["description"],
            criticality=data["criticality"],
            status=data.get("status", "normal"),
            active_alerts=int(data.get("active_alerts", 0)),
            last_updated=data.get("last_updated", _utc_now_iso()),
            history=list(data.get("history", [])),
        )


class NetworkSimulator:
    """Stateful simulated organization network containing 5 virtual hosts."""

    def __init__(self, state_path: Optional[Path] = None) -> None:
        self.state_path: Path = state_path or SIMULATION_STATE_PATH
        self.is_running: bool = False
        self.started_at: Optional[str] = None
        self.total_events_processed: int = 0
        self.devices: Dict[str, SimulatedDevice] = self._build_default_devices()

    @staticmethod
    def _build_default_devices() -> Dict[str, SimulatedDevice]:
        return {
            device_id: SimulatedDevice(
                device_id=device_id,
                role=meta["role"],
                description=meta["description"],
                criticality=meta["criticality"],
            )
            for device_id, meta in DEVICES.items()
        }

    def start(self) -> Dict[str, Any]:
        """Start the simulated network environment."""
        self.is_running = True
        self.started_at = _utc_now_iso()
        return self.get_network_status()

    def stop(self) -> Dict[str, Any]:
        """Stop the simulated network environment."""
        self.is_running = False
        return self.get_network_status()

    def reset(self) -> Dict[str, Any]:
        """Reset all simulated hosts back to clean normal state."""
        self.devices = self._build_default_devices()
        self.total_events_processed = 0
        self.started_at = _utc_now_iso() if self.is_running else None
        return self.get_network_status()

    def get_device(self, device_id: str) -> SimulatedDevice:
        """Return a simulated host by ID, raising KeyError if unknown."""
        if device_id not in self.devices:
            raise KeyError(
                f"Unknown simulated device '{device_id}'. Valid devices: {DEVICE_LIST}"
            )
        return self.devices[device_id]

    def record_event_on_device(self, device_id: str, is_suspicious: bool = False) -> None:
        """Update simulated counters when an event is observed on a host."""
        device = self.get_device(device_id)
        self.total_events_processed += 1
        if is_suspicious:
            device.active_alerts += 1
            device.last_updated = _utc_now_iso()

    def apply_simulated_state_change(
        self,
        device_id: str,
        new_status: str,
        reason: str,
        approved_by: str = "human_supervisor",
    ) -> Dict[str, Any]:
        """Apply a simulated defensive state change to a single virtual host.

        NOTE: In the full workflow, this method should ONLY be called by
        defense/simulated_actions.py after explicit approval from
        defense/approval_gateway.py.
        """
        if new_status not in VALID_DEVICE_STATUSES:
            raise ValueError(
                f"Invalid simulated status '{new_status}'. "
                f"Expected one of {sorted(VALID_DEVICE_STATUSES)}."
            )

        device = self.get_device(device_id)
        previous_status = device.status
        timestamp = _utc_now_iso()

        device.status = new_status
        device.last_updated = timestamp
        transition = {
            "timestamp": timestamp,
            "previous_status": previous_status,
            "new_status": new_status,
            "reason": reason,
            "approved_by": approved_by,
        }
        device.history.append(transition)
        return {
            "device_id": device_id,
            "previous_status": previous_status,
            "new_status": new_status,
            "timestamp": timestamp,
            "reason": reason,
            "approved_by": approved_by,
        }

    def get_network_status(self) -> Dict[str, Any]:
        """Return a structured snapshot of the entire simulated network."""
        return {
            "is_running": self.is_running,
            "started_at": self.started_at,
            "total_events_processed": self.total_events_processed,
            "device_count": len(self.devices),
            "devices": {
                device_id: device.to_dict() for device_id, device in self.devices.items()
            },
        }

    def save_state(self, path: Optional[Path] = None) -> Path:
        """Persist current simulated network state to a local JSON file."""
        target = path or self.state_path
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("w", encoding="utf-8") as fh:
            json.dump(self.get_network_status(), fh, indent=2)
        return target

    def load_state(self, path: Optional[Path] = None) -> bool:
        """Load simulated network state from JSON if it exists."""
        target = path or self.state_path
        if not target.is_file():
            return False
        with target.open("r", encoding="utf-8") as fh:
            payload = json.load(fh)
        self.is_running = bool(payload.get("is_running", False))
        self.started_at = payload.get("started_at")
        self.total_events_processed = int(payload.get("total_events_processed", 0))
        loaded_devices = payload.get("devices", {})
        self.devices = {
            device_id: SimulatedDevice.from_dict(dev_data)
            for device_id, dev_data in loaded_devices.items()
            if device_id in DEVICES
        }
        # Ensure all configured devices exist even if file was partial
        for device_id, meta in DEVICES.items():
            if device_id not in self.devices:
                self.devices[device_id] = SimulatedDevice(
                    device_id=device_id,
                    role=meta["role"],
                    description=meta["description"],
                    criticality=meta["criticality"],
                )
        return True
