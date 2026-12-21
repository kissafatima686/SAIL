"""Local HTTP REST API bridge for SAIL (Secure Agent Interaction Language).

Aligns the React SOC Dashboard (`SAIL/frontend`, port 5173) directly with the
real Python SAIL backend (`SAIL/`, port 8000) without modifying `main.py` and
without requiring extra third-party web server downloads.

Endpoints:
  GET  /api/health                       - Live backend, checkpoint & dataset status
  GET  /api/overview                     - Aggregated SOC overview & real metrics
  GET  /api/network                      - Simulated 5-host network status
  POST /api/network/start                - Start simulated network
  POST /api/network/reset                - Reset simulated hosts to normal
  POST /api/analyze                      - Run event/incident through Detector + Agent A/B + Gateway + Audit
  POST /api/decode                       - Decode a 4-symbol sequence via Agent B
  GET  /api/threats                      - Recent threats & simulated events
  GET  /api/logs                         - Append-only audit logs (supports ?event_id=...&record_type=...)
  GET  /api/approvals                    - Pending & decided defensive action requests
  POST /api/approvals/<id>/decision      - Approve (executes in simulation), reject, or request review
  GET  /api/reports                      - Measured detection, training & 3-way protocol experiment JSONs

Usage:
    python -m api.server
"""

from __future__ import annotations

# === SAIL MODULE GUIDE ===
# Purpose: Local REST API bridge (port 8000) connecting the React SOC Web Dashboard to SAIL models, Theros USB Sentinel, approval gateway, and audit logs.
# Key Libraries Used:
#   - datetime: datetime (stdlib) — consistent UTC ISO-8601 timestamps across all audit logs
#   - http: http.server (stdlib) — running SAIL local multi-threaded REST API bridge on port 8000
#   - json: json (stdlib) — reading/writing structured JSON reports and append-only JSONL audit logs
#   - pathlib: pathlib (stdlib) — cross-platform file and directory path handling
#   - threading: threading (stdlib) — thread-safe locks for concurrent REST API requests
#   - time: time (stdlib) — measuring training duration and communication latency
#   - uuid: uuid (stdlib) — generating unique MSG- and ACT- identifiers for audit logging
#   - numpy: NumPy — fast numerical arrays, synthetic distributions, and pure-NumPy inference
# =========================


from datetime import datetime, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import platform
import sys
import threading
import time
from types import SimpleNamespace
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import parse_qs, urlparse
import uuid

import numpy as np

from agents.numpy_inference import NumpyReceiverAgent, NumpySenderAgent
from config import (
    DEFAULT_COMM_CONFIG,
    DEVICE_LIST,
    LOGS_DIR,
    MODELS_DIR,
    RESULTS_DIR,
    TEST_CSV,
    THREAT_TYPES,
    TRAIN_CSV,
    VAL_CSV,
    ensure_directories,
)
from dataset.preprocessing import DEFAULT_PREPROCESSOR_PATH, FeaturePreprocessor
from defense.action_recommender import recommend_from_prediction
from defense.approval_gateway import ApprovalGateway, UnauthorizedActionError
from defense.simulated_actions import SimulatedDefenseExecutor
from defense.usb_sentinel import (
    delete_quarantined_file,
    get_usb_sentinel_status,
    quarantine_usb_threats,
    seed_demo_threats_on_usb,
)
from detection.anomaly_detector import AnomalyDetector, DEFAULT_ANOMALY_MODEL_PATH
from detection.threat_classifier import DEFAULT_CLASSIFIER_MODEL_PATH, ThreatClassifier
from environment.event_generator import EventGenerator
from environment.network_simulator import NetworkSimulator
from monitoring.audit_logger import AuditLogger
from monitoring.message_monitor import MessageMonitor


LEARNED_MEASURES_PATH = LOGS_DIR / "learned_measures.json"

BASELINE_PRECAUTIONS: Dict[str, List[str]] = {
    "login_anomaly": [
        "Rate-limit or temporarily lock repeated failed login attempts.",
        "Reset targeted passwords and enable MFA immediately.",
        "Audit auth logs to identify the brute-force source.",
    ],
    "unusual_traffic": [
        "Apply rate-limiting and filter abnormal traffic sources.",
        "Inspect host services for floods or request loops.",
        "Isolate the simulated host if traffic spikes persist.",
    ],
    "unusual_data_transfer": [
        "Verify whether the large outbound transfer was authorized.",
        "Restrict external egress permissions until reviewed.",
        "Audit recently accessed files for potential data leaks.",
    ],
    "suspicious_access": [
        "Revoke unauthorized privileges to restricted resources.",
        "Verify off-hours access against approved schedules.",
        "Flag the host and monitor resource access closely.",
    ],
    "suspicious_connection": [
        "Terminate unrecognized outbound/inbound connections.",
        "Check neighboring hosts for lateral movement patterns.",
        "Increase network telemetry monitoring on this host.",
    ],
    "normal": [
        "Telemetry looks normal — no isolation required.",
        "Continue standard passive monitoring and logging.",
    ],
}


def _read_json_if_exists(path: Path) -> Optional[Dict[str, Any]]:
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None


def _extract_threat_headline(text: str, fallback_threat: str) -> str:
    """Extract the concise main phrase from a user's incident message."""
    cleaned = " ".join(text.strip().split())
    if not cleaned:
        return fallback_threat.replace("_", " ").title()
    # Take the first sentence/clause and keep it crisp for table display
    for sep in (".", "!", "?", ";", "\n"):
        if sep in cleaned:
            first = cleaned.split(sep, 1)[0].strip()
            if len(first) >= 8:
                cleaned = first
                break
    return cleaned if len(cleaned) <= 58 else f"{cleaned[:55].rstrip()}..."


def _parse_incident_text_to_scenario(text: str) -> Tuple[str, str, Optional[str]]:
    """Transparent keyword mapper from a UI incident description to a simulated scenario.

    IMPORTANT: SAIL's neural agents operate on structured numerical telemetry,
    NOT raw English text. This helper strictly maps a user's demo description
    to a simulated scenario & host so the event generator produces realistic
    numerical features for the ML pipeline (and is clearly labeled in responses).
    """
    low = text.lower()
    device_id = "PC-04"
    for dev in DEVICE_LIST:
        if dev.lower() in low:
            device_id = dev
            break
    else:
        if "server" in low or "srv" in low or "database" in low:
            device_id = "SRV-01"
        elif "finance" in low:
            device_id = "PC-03"
        elif "operations" in low:
            device_id = "PC-02"
        elif "engineering" in low:
            device_id = "PC-01"

    if any(
        k in low
        for k in (
            "login",
            "password",
            "pass",
            "auth",
            "brute",
            "credential",
            "sign in",
            "signin",
            "account",
            "galat",
            "bar bar",
            "failed",
        )
    ):
        threat = "login_anomaly"
    elif any(
        k in low
        for k in (
            "data",
            "transfer",
            "exfil",
            "upload",
            "download",
            "gb",
            "mb",
            "leak",
            "steal",
            "chori",
            "backup",
            "export",
            "send",
        )
    ):
        threat = "unusual_data_transfer"
    elif any(
        k in low
        for k in (
            "traffic",
            "flood",
            "ddos",
            "dos",
            "requests",
            "spike",
            "bandwidth",
            "slow",
            "hang",
            "overload",
            "spam",
        )
    ):
        threat = "unusual_traffic"
    elif any(
        k in low
        for k in (
            "access",
            "resource",
            "privilege",
            "admin",
            "unauthorized",
            "file",
            "folder",
            "secret",
            "restricted",
            "permission",
            "hack",
        )
    ):
        threat = "suspicious_access"
    elif any(
        k in low
        for k in (
            "connection",
            "port",
            "beacon",
            "outbound",
            "lateral",
            "socket",
            "scan",
            "unknown ip",
            "remote",
            "malware",
            "bot",
        )
    ):
        threat = "suspicious_connection"
    elif any(k in low for k in ("normal", "routine", "benign", "healthy", "safe", "theek")):
        threat = "normal"
    else:
        threat = "unusual_traffic"

    target_risk: Optional[str] = None
    if any(k in low for k in ("critical", "severe", "urgent", "emergency", "bohat zyada", "bahut zyada", "attack")):
        target_risk = "critical"
    elif any(k in low for k in ("high", "zyada", "dangerous", "serious")):
        target_risk = "high"
    elif any(k in low for k in ("medium", "moderate", "thora", "suspicious")):
        target_risk = "medium"
    elif threat == "normal":
        target_risk = "low"

    return threat, device_id, target_risk


class SAILBackendState:
    """Thread-safe shared state wrapping the real Python SAIL modules."""

    def __init__(self) -> None:
        ensure_directories()
        self.lock = threading.RLock()
        self.simulator = NetworkSimulator()
        self.simulator.load_state()
        if not self.simulator.is_running:
            self.simulator.start()
            self.simulator.save_state()

        self.event_generator = EventGenerator(simulator=self.simulator)
        self.audit_logger = AuditLogger()
        self.monitor = MessageMonitor(audit_logger=self.audit_logger)
        self.gateway = ApprovalGateway(audit_logger=self.audit_logger)
        self.executor = SimulatedDefenseExecutor(
            simulator=self.simulator,
            gateway=self.gateway,
            audit_logger=self.audit_logger,
        )

        self._numpy_sender: Optional[NumpySenderAgent] = None
        self._numpy_receiver: Optional[NumpyReceiverAgent] = None
        self._agent_manager_error: Optional[str] = None
        self._preprocessor: Optional[FeaturePreprocessor] = None
        self._anomaly_detector: Optional[AnomalyDetector] = None
        self._threat_classifier: Optional[ThreatClassifier] = None
        self._learned_measures: Dict[str, Any] = self._load_learned_measures()

    def _load_learned_measures(self) -> Dict[str, Any]:
        data = _read_json_if_exists(LEARNED_MEASURES_PATH)
        if isinstance(data, dict) and isinstance(data.get("measures_by_threat"), dict):
            return data
        return {"measures_by_threat": {}, "approval_counts": {}}

    def _save_learned_measures(self) -> None:
        LEARNED_MEASURES_PATH.parent.mkdir(parents=True, exist_ok=True)
        LEARNED_MEASURES_PATH.write_text(
            json.dumps(self._learned_measures, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def get_precautions_for_threat(
        self,
        threat_type: str,
        review_pass: int = 0,
        event: Optional[Dict[str, Any]] = None,
        device_id: Optional[str] = None,
        risk_level: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        learned_entries = self._learned_measures.get("measures_by_threat", {}).get(
            threat_type, []
        )
        items: List[Dict[str, Any]] = []
        seen_low = set()
        for entry in sorted(
            learned_entries, key=lambda x: int(x.get("times_confirmed", 1)), reverse=True
        ):
            txt = str(entry.get("text", "")).strip()
            if txt and txt.lower() not in seen_low:
                seen_low.add(txt.lower())
                items.append(
                    {
                        "text": txt,
                        "learned": True,
                        "times_confirmed": int(entry.get("times_confirmed", 1)),
                    }
                )

        if review_pass >= 1 and event is not None:
            dev = device_id or str(event.get("device_id", "host"))
            risk_txt = (risk_level or "high").upper()
            rpm = float(event.get("requests_per_minute", 0))
            mb = float(event.get("data_transfer_mb", 0))
            logins = int(event.get("failed_logins", 0))
            conns = float(event.get("connection_frequency", 0))
            refined_map: Dict[str, List[str]] = {
                "login_anomaly": [
                    f"Lock authentication on {dev} after {logins} failed logins and block offending source IP.",
                    f"Force immediate credential reset + MFA verification for accounts on {dev} ({risk_txt} risk).",
                    f"Preserve {dev} auth logs for forensic correlation and check lateral login attempts.",
                ],
                "unusual_traffic": [
                    f"Throttle inbound/outbound traffic on {dev} ({rpm:.0f} req/min) using strict rate limits.",
                    f"Capture packet headers on {dev} to separate flood/bot sources from legitimate services.",
                    f"Keep {dev} isolated in simulation ({risk_txt} risk) until request rate returns to baseline.",
                ],
                "unusual_data_transfer": [
                    f"Halt outbound transfer from {dev} ({mb:.0f} MB detected) and block external egress.",
                    f"Audit sensitive file access on {dev} to verify whether data exfiltration occurred.",
                    f"Snapshot {dev} telemetry ({risk_txt} risk) and require supervisor clearance before restoring egress.",
                ],
                "suspicious_access": [
                    f"Revoke elevated/restricted resource sessions on {dev} immediately ({risk_txt} risk).",
                    f"Cross-check off-hours access on {dev} against approved admin maintenance tickets.",
                    f"Enable strict read-only auditing on targeted resources and flag {dev} for investigation.",
                ],
                "suspicious_connection": [
                    f"Drop unrecognized sockets on {dev} ({conns:.0f} conn/min) and block suspicious remote endpoints.",
                    f"Scan neighboring hosts for lateral connections originating from {dev}.",
                    f"Maintain heightened telemetry capture on {dev} ({risk_txt} risk) until cleared.",
                ],
                "normal": [
                    f"Re-verified {dev} telemetry ({rpm:.0f} req/min, {mb:.0f} MB) — matches normal baseline.",
                    f"No containment action required on {dev}; retain audit record.",
                ],
            }
            for ref in refined_map.get(threat_type, refined_map["unusual_traffic"]):
                if ref.lower() not in seen_low:
                    seen_low.add(ref.lower())
                    items.append({"text": ref, "learned": False, "times_confirmed": 0})
            return items

        for base in BASELINE_PRECAUTIONS.get(threat_type, BASELINE_PRECAUTIONS["unusual_traffic"]):
            if base.lower() not in seen_low:
                seen_low.add(base.lower())
                items.append({"text": base, "learned": False, "times_confirmed": 0})
        return items

    def learn_measure(
        self, threat_type: str, measure: str, incident_text: str = ""
    ) -> Dict[str, Any]:
        with self.lock:
            cleaned = measure.strip()
            if not cleaned:
                raise ValueError("Precaution measure text cannot be empty.")
            if threat_type not in THREAT_TYPES:
                raise ValueError(f"Invalid threat_type '{threat_type}'.")

            by_threat = self._learned_measures.setdefault("measures_by_threat", {})
            entries = by_threat.setdefault(threat_type, [])
            matched = None
            for entry in entries:
                if str(entry.get("text", "")).strip().lower() == cleaned.lower():
                    matched = entry
                    break
            now_iso = datetime.now(timezone.utc).isoformat()
            if matched is not None:
                matched["times_confirmed"] = int(matched.get("times_confirmed", 1)) + 1
                matched["updated_at"] = now_iso
            else:
                entries.append(
                    {
                        "text": cleaned,
                        "times_confirmed": 1,
                        "learned_at": now_iso,
                        "updated_at": now_iso,
                        "source_incident": incident_text[:200],
                    }
                )
            self._save_learned_measures()
            self.audit_logger.log_record(
                {
                    "record_type": "policy_feedback",
                    "timestamp": now_iso,
                    "threat_type": threat_type,
                    "learned_measure": cleaned,
                    "source_incident": incident_text[:200],
                }
            )
            return {
                "threat_type": threat_type,
                "precautions": self.get_precautions_for_threat(threat_type),
            }

    def _get_detection_models(
        self,
    ) -> Tuple[FeaturePreprocessor, AnomalyDetector, ThreatClassifier]:
        if self._preprocessor is None:
            self._preprocessor = FeaturePreprocessor.load()
        if self._anomaly_detector is None:
            self._anomaly_detector = AnomalyDetector.load()
        if self._threat_classifier is None:
            self._threat_classifier = ThreatClassifier.load()
        return self._preprocessor, self._anomaly_detector, self._threat_classifier

    def _get_numpy_agents(self) -> Tuple[NumpySenderAgent, NumpyReceiverAgent]:
        if self._numpy_sender is None:
            self._numpy_sender = NumpySenderAgent.load_checkpoint()
        if self._numpy_receiver is None:
            self._numpy_receiver = NumpyReceiverAgent.load_checkpoint()
        self._agent_manager_error = None
        return self._numpy_sender, self._numpy_receiver

    def _run_event_through_agents(self, event: Dict[str, Any]) -> SimpleNamespace:
        """Run Event -> Detector -> Trained Sender (.pt) -> Trained Receiver (.pt) in pure NumPy."""
        prep, anom_det, clf = self._get_detection_models()
        sender, receiver = self._get_numpy_agents()

        x_base = prep.transform_single_event(event)
        anom_info = anom_det.predict_single(x_base)
        clf_info = clf.predict_single(x_base)

        score_col = np.array([[anom_info["anomaly_score"]]], dtype=np.float32)
        probs_col = np.array([clf_info["threat_probabilities"]], dtype=np.float32)
        x_agent_a = np.concatenate([x_base, score_col, probs_col], axis=1).astype(np.float32)

        t0 = time.perf_counter()
        symbols = sender.encode_to_symbols(x_agent_a)[0]
        decoded = receiver.decode_symbols(symbols)
        latency_ms = (time.perf_counter() - t0) * 1000.0

        return SimpleNamespace(
            message_id=f"MSG-{uuid.uuid4().hex[:8].upper()}",
            timestamp=datetime.now(timezone.utc).isoformat(),
            sender_id="agent_a_threat_detector",
            receiver_id="agent_b_defense_analyst",
            event_id=str(event.get("event_id", "EVT-UNKNOWN")),
            original_event=dict(event),
            anomaly_result=anom_info,
            classifier_result=clf_info,
            transmitted_symbols=symbols,
            received_symbols=symbols,
            formatted_message=decoded["formatted_message"],
            channel_latency_ms=round(latency_ms, 4),
            corrupted_slots=0,
            dropped_slots=0,
            decoded_prediction=decoded,
            model_version=sender.model_version,
        )

    def get_health(self) -> Dict[str, Any]:
        with self.lock:
            prep_ok = DEFAULT_PREPROCESSOR_PATH.is_file()
            anom_ok = DEFAULT_ANOMALY_MODEL_PATH.is_file()
            clf_ok = DEFAULT_CLASSIFIER_MODEL_PATH.is_file()
            sender_ok = (MODELS_DIR / "sender.pt").is_file()
            receiver_ok = (MODELS_DIR / "receiver.pt").is_file()
            data_ok = TRAIN_CSV.is_file() and VAL_CSV.is_file() and TEST_CSV.is_file()

            return {
                "status": "ok",
                "backend_connected": True,
                "python_version": platform.python_version(),
                "model_version": DEFAULT_COMM_CONFIG.model_version,
                "vocab_size": DEFAULT_COMM_CONFIG.vocab_size,
                "message_length": DEFAULT_COMM_CONFIG.message_length,
                "preprocessor_ready": prep_ok,
                "anomaly_detector_ready": anom_ok,
                "threat_classifier_ready": clf_ok,
                "agent_a_ready": sender_ok,
                "agent_b_ready": receiver_ok,
                "dataset_available": data_ok,
                "simulation_running": self.simulator.is_running,
                "pending_approvals": len(self.gateway.list_pending()),
                "agent_runtime_error": self._agent_manager_error,
            }

    def get_reports(self) -> Dict[str, Any]:
        return {
            "detection": _read_json_if_exists(RESULTS_DIR / "detection_evaluation.json"),
            "training": _read_json_if_exists(RESULTS_DIR / "training_history.json"),
            "experiments": _read_json_if_exists(RESULTS_DIR / "experiments_report.json"),
        }

    def get_overview(self) -> Dict[str, Any]:
        with self.lock:
            log_summary = self.monitor.summarize_logs()
            recent_comms = self.monitor.get_recent_communications(limit=15)
            pending = self.gateway.list_pending()
            reports = self.get_reports()

            det_test = (
                (reports["detection"] or {})
                .get("threat_classification", {})
                .get("test", {})
            )
            anom_test = (
                (reports["detection"] or {})
                .get("anomaly_detection", {})
                .get("test", {})
            )
            exp_pc = (reports["experiments"] or {}).get("protocol_comparison", {})

            return {
                "health": self.get_health(),
                "network": self.simulator.get_network_status(),
                "log_summary": log_summary,
                "pending_approvals_count": len(pending),
                "recent_communications": recent_comms,
                "measured_metrics": {
                    "threat_classifier_accuracy": det_test.get("accuracy"),
                    "threat_classifier_f1_macro": det_test.get("f1_macro"),
                    "anomaly_detector_f1": anom_test.get("f1"),
                    "anomaly_detector_fpr": anom_test.get("false_positive_rate"),
                    "emergent_joint_match": exp_pc.get("method_c_emergent", {}).get(
                        "joint_exact_match"
                    ),
                    "emergent_rec_rate": exp_pc.get("method_c_emergent", {}).get(
                        "correct_recommendation_rate"
                    ),
                    "emergent_topsim": exp_pc.get("method_c_emergent", {}).get(
                        "topographic_similarity"
                    ),
                    "emergent_bytes": exp_pc.get("method_c_emergent", {}).get(
                        "avg_message_bytes"
                    ),
                },
            }

    def analyze_incident(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        with self.lock:
            incident_text = str(payload.get("incident_text", "")).strip()
            custom_event = payload.get("custom_event")
            threat_type = payload.get("threat_type")
            device_id = payload.get("device_id")
            target_risk = payload.get("target_risk")
            review_pass = max(0, int(payload.get("review_pass", 0)))
            input_mode = "structured_scenario"

            if isinstance(custom_event, dict):
                input_mode = "custom_telemetry"
                dev = str(custom_event.get("device_id", "PC-04"))
                if dev not in DEVICE_LIST:
                    raise ValueError(f"Invalid device_id '{dev}'. Expected one of {DEVICE_LIST}.")
                event = {
                    "event_id": self.event_generator._allocate_event_id(),
                    "device_id": dev,
                    "failed_logins": max(0, min(100, int(custom_event.get("failed_logins", 0)))),
                    "requests_per_minute": max(1.0, min(5000.0, float(custom_event.get("requests_per_minute", 45.0)))),
                    "data_transfer_mb": max(0.5, min(10000.0, float(custom_event.get("data_transfer_mb", 30.0)))),
                    "unusual_access": 1 if int(custom_event.get("unusual_access", 0)) else 0,
                    "connection_frequency": max(1.0, min(1000.0, float(custom_event.get("connection_frequency", 12.0)))),
                    "hour_of_day": max(0, min(23, int(custom_event.get("hour_of_day", 14)))),
                    "event_duration": max(1.0, min(3600.0, float(custom_event.get("event_duration", 90.0)))),
                    "label": 0,
                    "threat_type": "custom_input",
                    "risk_level": "unknown",
                }
                self.simulator.record_event_on_device(device_id=dev, is_suspicious=False)
                self.simulator.save_state()
            else:
                if incident_text and not threat_type:
                    threat_type, parsed_dev, parsed_risk = _parse_incident_text_to_scenario(
                        incident_text
                    )
                    device_id = device_id or parsed_dev
                    target_risk = target_risk or parsed_risk
                    input_mode = "text_to_synthetic_event"

                if threat_type and threat_type not in THREAT_TYPES:
                    raise ValueError(f"Invalid threat_type '{threat_type}'.")
                if device_id and device_id not in DEVICE_LIST:
                    raise ValueError(f"Invalid device_id '{device_id}'.")

                event = self.event_generator.generate_single_event(
                    threat_type=threat_type,
                    device_id=device_id,
                    target_risk=target_risk,
                )
                self.simulator.save_state()

            if incident_text:
                event["incident_text"] = incident_text
                event["threat_headline"] = _extract_threat_headline(
                    incident_text, str(event.get("threat_type", "incident"))
                )

            # On supervisor re-review passes, evaluate multiple candidate samples through
            # the real trained models and select the highest-confidence Agent B interpretation.
            if review_pass >= 1 and not isinstance(custom_event, dict):
                candidates = [self._run_event_through_agents(event)]
                for _ in range(2):
                    alt_event = self.event_generator.generate_single_event(
                        threat_type=threat_type,
                        device_id=device_id,
                        target_risk=target_risk,
                    )
                    candidates.append(self._run_event_through_agents(alt_event))
                comm = max(
                    candidates,
                    key=lambda c: float(c.decoded_prediction.get("overall_confidence", 0.0)),
                )
                self.simulator.save_state()
            else:
                comm = self._run_event_through_agents(event)
            rec = recommend_from_prediction(comm.decoded_prediction)

            req = self.gateway.submit_proposal(
                message_id=comm.message_id,
                event_id=comm.event_id,
                target_device=rec.target_device,
                proposed_action=rec.recommended_action,
                predicted_threat=rec.predicted_threat,
                predicted_risk=rec.predicted_risk,
                confidence=rec.confidence,
                rationale=rec.rationale,
            )

            recorded = self.monitor.record_exchange(
                comm_result=comm,
                proposed_action=rec.recommended_action,
                solution_reason=rec.rationale,
                approval_status=req.approval_status,
                execution_status=req.execution_status,
            )

            return {
                "input_mode": input_mode,
                "incident_text": incident_text,
                "message_id": comm.message_id,
                "event_id": comm.event_id,
                "timestamp": comm.timestamp,
                "model_version": comm.model_version,
                "original_event": comm.original_event,
                "anomaly_result": comm.anomaly_result,
                "classifier_result": comm.classifier_result,
                "transmitted_symbols": comm.transmitted_symbols,
                "received_symbols": comm.received_symbols,
                "formatted_message": comm.formatted_message,
                "channel_latency_ms": comm.channel_latency_ms,
                "decoded_prediction": comm.decoded_prediction,
                "review_pass": review_pass,
                "precautions": self.get_precautions_for_threat(
                    comm.decoded_prediction["predicted_threat"],
                    review_pass=review_pass,
                    event=comm.original_event,
                    device_id=comm.decoded_prediction.get("predicted_device"),
                    risk_level=comm.decoded_prediction.get("predicted_risk"),
                ),
                "recommendation": {
                    "action_id": req.action_id,
                    "recommended_action": rec.recommended_action,
                    "action_display": rec.action_display,
                    "target_device": rec.target_device,
                    "requires_approval": rec.requires_approval,
                    "rationale": rec.rationale,
                    "approval_status": req.approval_status,
                    "execution_status": req.execution_status,
                },
                "supervision_view": recorded["supervision_view"],
            }

    def decode_symbols(self, symbols: List[int]) -> Dict[str, Any]:
        with self.lock:
            _, receiver = self._get_numpy_agents()
            decoded = receiver.decode_symbols(symbols)
            rec = recommend_from_prediction(decoded)
            return {
                "decoded": decoded,
                "recommendation": {
                    "recommended_action": rec.recommended_action,
                    "action_display": rec.action_display,
                    "target_device": rec.target_device,
                    "requires_approval": rec.requires_approval,
                    "rationale": rec.rationale,
                },
            }

    def decide_approval(
        self,
        action_id: str,
        decision: str,
        reviewer: str = "human_supervisor",
        notes: str = "",
    ) -> Dict[str, Any]:
        with self.lock:
            if decision == "approve":
                self.gateway.approve(action_id, reviewer=reviewer, notes=notes)
                outcome = self.executor.execute_approved_action(action_id)
                req_obj = self.gateway.get_request(action_id)
                key = f"{req_obj.predicted_threat}::{req_obj.proposed_action}"
                counts = self._learned_measures.setdefault("approval_counts", {})
                counts[key] = int(counts.get(key, 0)) + 1
                self._save_learned_measures()
                return {
                    "request": req_obj.to_dict(),
                    "simulation_outcome": outcome,
                    "network": self.simulator.get_network_status(),
                }
            if decision == "reject":
                req = self.gateway.reject(action_id, reviewer=reviewer, notes=notes)
                return {"request": req.to_dict(), "simulation_outcome": None}
            if decision == "review":
                req = self.gateway.request_review(action_id, reviewer=reviewer, notes=notes)
                return {"request": req.to_dict(), "simulation_outcome": None}
            raise ValueError(
                f"Invalid decision '{decision}'. Expected 'approve', 'reject', or 'review'."
            )


def create_server(
    host: str = "127.0.0.1",
    port: int = 8000,
    state: Optional[SAILBackendState] = None,
) -> ThreadingHTTPServer:
    """Create a configured ThreadingHTTPServer exposing SAIL's local REST API."""
    backend = state or SAILBackendState()

    class SAILRequestHandler(BaseHTTPRequestHandler):
        def _send_json(self, status: int, data: Any) -> None:
            body = json.dumps(data, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.end_headers()
            self.wfile.write(body)

        def _read_json_body(self) -> Dict[str, Any]:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0:
                return {}
            raw = self.rfile.read(length).decode("utf-8")
            return json.loads(raw) if raw.strip() else {}

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            sys.stdout.write(f"[SAIL API] {self.address_string()} - {format % args}\n")
            sys.stdout.flush()

        def do_OPTIONS(self) -> None:  # noqa: N802
            self._send_json(HTTPStatus.OK, {"ok": True})

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            path = parsed.path.rstrip("/")
            qs = parse_qs(parsed.query)

            try:
                if path == "/api/health":
                    self._send_json(HTTPStatus.OK, backend.get_health())
                elif path == "/api/overview":
                    self._send_json(HTTPStatus.OK, backend.get_overview())
                elif path == "/api/network":
                    with backend.lock:
                        self._send_json(HTTPStatus.OK, backend.simulator.get_network_status())
                elif path == "/api/reports":
                    self._send_json(HTTPStatus.OK, backend.get_reports())
                elif path == "/api/approvals":
                    with backend.lock:
                        reqs = [r.to_dict() for r in backend.gateway.list_all()]
                        self._send_json(
                            HTTPStatus.OK,
                            {
                                "total": len(reqs),
                                "pending": len(backend.gateway.list_pending()),
                                "requests": list(reversed(reqs)),
                            },
                        )
                elif path == "/api/logs":
                    event_id = qs.get("event_id", [None])[0]
                    record_type = qs.get("record_type", [None])[0]
                    with backend.lock:
                        if event_id:
                            self._send_json(
                                HTTPStatus.OK, backend.monitor.inspect_problem(event_id)
                            )
                        else:
                            records = backend.audit_logger.read_all_records(
                                record_type=record_type
                            )
                            self._send_json(
                                HTTPStatus.OK,
                                {
                                    "summary": backend.monitor.summarize_logs(),
                                    "records": list(reversed(records[-200:])),
                                },
                            )
                elif path == "/api/threats":
                    with backend.lock:
                        comms = backend.monitor.get_recent_communications(limit=100)
                        self._send_json(
                            HTTPStatus.OK,
                            {
                                "network": backend.simulator.get_network_status(),
                                "communications": list(reversed(comms)),
                            },
                        )
                elif path == "/api/usb/status":
                    self._send_json(HTTPStatus.OK, get_usb_sentinel_status())
                else:
                    self._send_json(
                        HTTPStatus.NOT_FOUND, {"error": f"Unknown endpoint: {path}"}
                    )
            except Exception as exc:
                self._send_json(
                    HTTPStatus.INTERNAL_SERVER_ERROR,
                    {"error": f"{type(exc).__name__}: {exc}"},
                )

        def do_POST(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            path = parsed.path.rstrip("/")

            try:
                body = self._read_json_body()
                if path == "/api/network/start":
                    with backend.lock:
                        status = backend.simulator.start()
                        backend.simulator.save_state()
                    self._send_json(HTTPStatus.OK, status)
                elif path == "/api/network/reset":
                    with backend.lock:
                        status = backend.simulator.reset()
                        backend.simulator.save_state()
                    self._send_json(HTTPStatus.OK, status)
                elif path == "/api/analyze":
                    res = backend.analyze_incident(body)
                    self._send_json(HTTPStatus.OK, res)
                elif path == "/api/decode":
                    symbols = body.get("symbols")
                    if not isinstance(symbols, list):
                        raise ValueError("Request body must include integer list 'symbols'.")
                    res = backend.decode_symbols([int(s) for s in symbols])
                    self._send_json(HTTPStatus.OK, res)
                elif path == "/api/feedback/measure":
                    threat_type = str(body.get("threat_type", "")).strip()
                    measure = str(body.get("measure", "")).strip()
                    incident_text = str(body.get("incident_text", "")).strip()
                    res = backend.learn_measure(threat_type, measure, incident_text)
                    self._send_json(HTTPStatus.OK, res)
                elif path == "/api/usb/seed":
                    drive = str(body.get("drive", "")).strip()
                    keys = body.get("threat_keys")
                    res = seed_demo_threats_on_usb(
                        drive, keys if isinstance(keys, list) else None
                    )
                    self._send_json(HTTPStatus.OK, res)
                elif path == "/api/usb/quarantine":
                    drive = body.get("drive")
                    res = quarantine_usb_threats(str(drive) if drive else None)
                    with backend.lock:
                        for q in res.get("quarantined_files", []):
                            backend.audit_logger.log_record(
                                {
                                    "record_type": "usb_quarantine",
                                    **q,
                                }
                            )
                    self._send_json(HTTPStatus.OK, res)
                elif path == "/api/usb/quarantine/delete":
                    qpath = str(body.get("quarantine_path", "")).strip()
                    if not qpath:
                        raise ValueError("Missing 'quarantine_path'.")
                    res = delete_quarantined_file(qpath)
                    self._send_json(HTTPStatus.OK, res)
                elif path.startswith("/api/approvals/") and path.endswith("/decision"):
                    parts = path.split("/")
                    if len(parts) != 5:
                        raise ValueError("Invalid approval decision URL.")
                    action_id = parts[3]
                    decision = str(body.get("decision", "")).lower().strip()
                    reviewer = str(body.get("reviewer", "human_supervisor"))
                    notes = str(body.get("notes", ""))
                    res = backend.decide_approval(action_id, decision, reviewer, notes)
                    self._send_json(HTTPStatus.OK, res)
                else:
                    self._send_json(
                        HTTPStatus.NOT_FOUND, {"error": f"Unknown endpoint: {path}"}
                    )
            except (ValueError, KeyError) as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
            except UnauthorizedActionError as exc:
                self._send_json(HTTPStatus.FORBIDDEN, {"error": str(exc)})
            except Exception as exc:
                self._send_json(
                    HTTPStatus.INTERNAL_SERVER_ERROR,
                    {"error": f"{type(exc).__name__}: {exc}"},
                )

    return ThreadingHTTPServer((host, port), SAILRequestHandler)


def main() -> None:
    host = "127.0.0.1"
    port = 8000
    server = create_server(host=host, port=port)
    print(f"SAIL Backend API listening on http://{host}:{port}")
    print("Connected to real SAIL models, logs, approval gateway, and measured results.")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down SAIL Backend API...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
