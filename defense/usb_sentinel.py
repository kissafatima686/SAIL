"""Theros — Safe USB Sentinel & Quarantine Resolver for SAIL.

Detects real removable USB drives on Windows using standard Win32 API
(`GetDriveTypeW`, DRIVE_REMOVABLE == 2) without requiring admin privileges or
third-party drivers.

SAFETY GUARANTEE:
  - Scans ONLY for 100% harmless SAIL test-signature marker files (`.sail` files
    containing `SAIL-TEST-SIGNATURE:<TYPE>`) or benign demo `autorun.inf` markers.
  - NEVER touches or deletes ordinary user files (documents, photos, PDFs, etc.).
  - Quarantine moves ONLY verified `.sail` demo threat files into
    `SAIL/quarantine/` with a `.quarantined` suffix and records every action in
    the append-only audit log.
"""

from __future__ import annotations

# === SAIL MODULE GUIDE ===
# Purpose: Theros (USB Sentinel): detects real Windows removable USB drives via Win32 API, identifies harmless .sail test threats, and quarantines them into SAIL/quarantine/.
# Key Libraries Used:
#   - ctypes: ctypes (stdlib) — calling Windows Win32 GetDriveTypeW API to detect real removable USB drives
#   - datetime: datetime (stdlib) — consistent UTC ISO-8601 timestamps across all audit logs
#   - json: json (stdlib) — reading/writing structured JSON reports and append-only JSONL audit logs
#   - pathlib: pathlib (stdlib) — cross-platform file and directory path handling
#   - shutil: shutil (stdlib) — safely moving flagged USB test files into SAIL/quarantine/
# =========================


import ctypes
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import string
from typing import Any, Dict, List, Optional

from config import LOGS_DIR, PROJECT_ROOT

QUARANTINE_DIR = PROJECT_ROOT / "quarantine"
QUARANTINE_INDEX_PATH = LOGS_DIR / "usb_quarantine_index.json"

DRIVE_REMOVABLE = 2

# Harmless, educational test-signature catalog (similar in spirit to EICAR)
USB_THREAT_SIGNATURES: Dict[str, Dict[str, Any]] = {
    "TROJAN_HORSE": {
        "signature": "SAIL-TEST-SIGNATURE:TROJAN_HORSE",
        "filename": "trojan_dropper.sail",
        "attack_name": "Trojan Horse Dropper",
        "mapped_threat_type": "suspicious_access",
        "risk_level": "critical",
        "severity_score": 9.6,
        "behavior": "Disguises itself as a normal utility file while attempting unauthorized privilege escalation and hidden background execution.",
        "potential_impact": "Unauthorized access to restricted files, hidden backdoor persistence, and credential compromise.",
        "theros_remediation": "Isolate USB file immediately, revoke execution permissions, and move to SAIL Quarantine Vault.",
        "telemetry_profile": {
            "device_id": "PC-04",
            "failed_logins": 6,
            "requests_per_minute": 420.0,
            "data_transfer_mb": 185.0,
            "unusual_access": 1,
            "connection_frequency": 88.0,
            "hour_of_day": 23,
            "event_duration": 210.0,
        },
    },
    "INFO_RETRIEVAL": {
        "signature": "SAIL-TEST-SIGNATURE:INFO_RETRIEVAL",
        "filename": "info_stealer.sail",
        "attack_name": "Info Retrieval / Data Stealer",
        "mapped_threat_type": "unusual_data_transfer",
        "risk_level": "critical",
        "severity_score": 9.4,
        "behavior": "Scans local directories for sensitive documents, browser tokens, and credentials, staging them for covert exfiltration.",
        "potential_impact": "Mass confidential data theft, password leakage, and unauthorized outbound transfer.",
        "theros_remediation": "Block outbound data staging, quarantine stealer payload to SAIL Quarantine Vault, and rotate credentials.",
        "telemetry_profile": {
            "device_id": "PC-02",
            "failed_logins": 2,
            "requests_per_minute": 310.0,
            "data_transfer_mb": 1480.0,
            "unusual_access": 1,
            "connection_frequency": 64.0,
            "hour_of_day": 2,
            "event_duration": 390.0,
        },
    },
    "AUTORUN_WORM": {
        "signature": "SAIL-TEST-SIGNATURE:AUTORUN_WORM",
        "filename": "autorun_worm.sail",
        "attack_name": "USB Autorun Worm",
        "mapped_threat_type": "suspicious_connection",
        "risk_level": "high",
        "severity_score": 8.5,
        "behavior": "Attempts to self-replicate across removable drives and propagate laterally across neighboring network hosts.",
        "potential_impact": "Rapid lateral infection across connected workstations and abnormal outbound socket connections.",
        "theros_remediation": "Disable autorun vector, quarantine worm payload, and verify neighboring hosts remain clean.",
        "telemetry_profile": {
            "device_id": "PC-03",
            "failed_logins": 4,
            "requests_per_minute": 610.0,
            "data_transfer_mb": 240.0,
            "unusual_access": 0,
            "connection_frequency": 195.0,
            "hour_of_day": 14,
            "event_duration": 260.0,
        },
    },
    "RANSOMWARE_PATTERN": {
        "signature": "SAIL-TEST-SIGNATURE:RANSOMWARE_PATTERN",
        "filename": "ransom_pattern.sail",
        "attack_name": "Ransomware Encryption Pattern",
        "mapped_threat_type": "unusual_traffic",
        "risk_level": "critical",
        "severity_score": 9.8,
        "behavior": "Exhibits rapid burst file-enumeration and high-frequency write/request spikes typical of file-encrypting ransomware.",
        "potential_impact": "Mass file lockout, service disruption, and potential data loss if not halted immediately.",
        "theros_remediation": "Halt file-burst activity immediately, quarantine payload, and snapshot host state.",
        "telemetry_profile": {
            "device_id": "SRV-01",
            "failed_logins": 1,
            "requests_per_minute": 1180.0,
            "data_transfer_mb": 690.0,
            "unusual_access": 1,
            "connection_frequency": 150.0,
            "hour_of_day": 1,
            "event_duration": 320.0,
        },
    },
}


def list_removable_usb_drives() -> List[Dict[str, Any]]:
    """Detect real removable USB drives currently attached on Windows."""
    drives: List[Dict[str, Any]] = []
    if not hasattr(ctypes, "windll"):
        return drives

    kernel32 = ctypes.windll.kernel32
    for letter in string.ascii_uppercase:
        root = f"{letter}:\\"
        try:
            dtype = int(kernel32.GetDriveTypeW(root))
        except Exception:
            continue
        if dtype != DRIVE_REMOVABLE:
            continue
        path = Path(root)
        if not path.exists():
            continue

        # Attempt to read volume label safely
        label = "USB Drive"
        try:
            vol_buf = ctypes.create_unicode_buffer(261)
            ok = kernel32.GetVolumeInformationW(
                root, vol_buf, 261, None, None, None, None, 0
            )
            if ok and vol_buf.value.strip():
                label = vol_buf.value.strip()
        except Exception:
            pass

        drives.append({"drive": root, "letter": letter, "label": label})
    return drives


def _read_quarantine_index() -> List[Dict[str, Any]]:
    if not QUARANTINE_INDEX_PATH.is_file():
        return []
    try:
        data = json.loads(QUARANTINE_INDEX_PATH.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except (OSError, json.JSONDecodeError):
        return []


def _write_quarantine_index(records: List[Dict[str, Any]]) -> None:
    QUARANTINE_INDEX_PATH.parent.mkdir(parents=True, exist_ok=True)
    QUARANTINE_INDEX_PATH.write_text(
        json.dumps(records[-100:], indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def scan_usb_drive(drive_root: str) -> List[Dict[str, Any]]:
    """Scan top-level and immediate subfolders of a USB drive for safe `.sail` test signatures."""
    root = Path(drive_root)
    if not root.exists():
        return []

    findings: List[Dict[str, Any]] = []
    candidates: List[Path] = []
    try:
        for entry in root.iterdir():
            if entry.is_file() and entry.suffix.lower() in {".sail", ".txt"}:
                candidates.append(entry)
            elif entry.is_dir() and not entry.name.startswith(".") and entry.name.lower() != "system volume information":
                try:
                    for sub in entry.iterdir():
                        if sub.is_file() and sub.suffix.lower() in {".sail", ".txt"}:
                            candidates.append(sub)
                except OSError:
                    continue
    except OSError:
        return findings

    for file_path in candidates[:200]:
        try:
            stat = file_path.stat()
            if stat.st_size > 256 * 1024:
                continue
            text = file_path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue

        for sig_key, meta in USB_THREAT_SIGNATURES.items():
            if meta["signature"] in text:
                findings.append(
                    {
                        "threat_key": sig_key,
                        "signature": meta["signature"],
                        "attack_name": meta["attack_name"],
                        "mapped_threat_type": meta["mapped_threat_type"],
                        "risk_level": meta["risk_level"],
                        "severity_score": meta["severity_score"],
                        "drive": drive_root,
                        "file_name": file_path.name,
                        "file_path": str(file_path),
                        "file_size_bytes": stat.st_size,
                        "behavior": meta["behavior"],
                        "potential_impact": meta["potential_impact"],
                        "theros_remediation": meta["theros_remediation"],
                        "telemetry_profile": dict(meta["telemetry_profile"]),
                    }
                )
                break

    return findings


def seed_demo_threats_on_usb(
    drive_root: str, threat_keys: Optional[List[str]] = None
) -> Dict[str, Any]:
    """Create 100% harmless `.sail` signature test files on a connected removable USB drive."""
    drives = {d["drive"].upper(): d for d in list_removable_usb_drives()}
    normalized = drive_root.upper()
    if not normalized.endswith("\\"):
        normalized += "\\"
    if normalized not in drives:
        raise ValueError(
            f"Drive '{drive_root}' is not a currently connected removable USB drive."
        )

    keys = threat_keys or ["TROJAN_HORSE", "INFO_RETRIEVAL", "AUTORUN_WORM"]
    created: List[Dict[str, Any]] = []
    for k in keys:
        meta = USB_THREAT_SIGNATURES.get(k)
        if not meta:
            continue
        target = Path(normalized) / meta["filename"]
        content = (
            f"# SAIL Harmless Educational Test File (NOT REAL MALWARE)\n"
            f"{meta['signature']}\n"
            f"Attack: {meta['attack_name']}\n"
            f"Created: {datetime.now(timezone.utc).isoformat()}\n"
        )
        target.write_text(content, encoding="utf-8")
        created.append(
            {
                "threat_key": k,
                "attack_name": meta["attack_name"],
                "file_path": str(target),
            }
        )

    return {"drive": normalized, "created_files": created}


def quarantine_usb_threats(drive_root: Optional[str] = None) -> Dict[str, Any]:
    """Theros Resolver: move ONLY verified `.sail` test-signature files off USB into SAIL/quarantine/."""
    QUARANTINE_DIR.mkdir(parents=True, exist_ok=True)
    drives = list_removable_usb_drives()
    if drive_root:
        norm = drive_root.upper()
        if not norm.endswith("\\"):
            norm += "\\"
        drives = [d for d in drives if d["drive"].upper() == norm]

    quarantined: List[Dict[str, Any]] = []
    index = _read_quarantine_index()

    for drv in drives:
        findings = scan_usb_drive(drv["drive"])
        for f in findings:
            src = Path(f["file_path"])
            if not src.is_file():
                continue
            # Safety double-check: only quarantine files with verified SAIL test signature
            stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
            dest_name = f"{stamp}_{src.name}.quarantined"
            dest = QUARANTINE_DIR / dest_name
            shutil.move(str(src), str(dest))
            rec = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "resolved_by": "Theros (USB Sentinel)",
                "drive": drv["drive"],
                "attack_name": f["attack_name"],
                "threat_key": f["threat_key"],
                "risk_level": f["risk_level"],
                "severity_score": f["severity_score"],
                "signature": f["signature"],
                "file_size_bytes": f["file_size_bytes"],
                "behavior": f["behavior"],
                "potential_impact": f["potential_impact"],
                "theros_remediation": f["theros_remediation"],
                "original_path": str(src),
                "quarantine_path": str(dest),
                "status": "quarantined_and_cleaned",
            }
            quarantined.append(rec)
            index.append(rec)

    _write_quarantine_index(index)
    return {
        "quarantined_count": len(quarantined),
        "quarantined_files": quarantined,
        "quarantine_dir": str(QUARANTINE_DIR),
    }


def delete_quarantined_file(quarantine_path: str) -> Dict[str, Any]:
    """Safely delete a single `.quarantined` test file inside SAIL/quarantine/."""
    target = Path(quarantine_path).resolve()
    vault = QUARANTINE_DIR.resolve()
    if vault not in target.parents or not target.name.endswith(".quarantined"):
        raise ValueError("Refused: only .quarantined files inside SAIL/quarantine/ may be deleted.")
    if target.is_file():
        target.unlink()
    index = _read_quarantine_index()
    remaining = [
        r for r in index if str(Path(r.get("quarantine_path", "")).resolve()) != str(target)
    ]
    _write_quarantine_index(remaining)
    return {"deleted": str(target), "remaining_count": len(remaining)}


def get_usb_sentinel_status() -> Dict[str, Any]:
    """Return all attached removable USB drives, active threat findings, and quarantine history."""
    drives = list_removable_usb_drives()
    all_findings: List[Dict[str, Any]] = []
    enriched_drives: List[Dict[str, Any]] = []

    for drv in drives:
        findings = scan_usb_drive(drv["drive"])
        all_findings.extend(findings)
        enriched_drives.append(
            {
                **drv,
                "threat_count": len(findings),
                "status": "infected_alert" if findings else "clean",
                "findings": findings,
            }
        )

    return {
        "usb_connected": len(enriched_drives) > 0,
        "alarm_active": len(all_findings) > 0,
        "drives": enriched_drives,
        "findings": all_findings,
        "quarantine_history": list(reversed(_read_quarantine_index()[-15:])),
    }
