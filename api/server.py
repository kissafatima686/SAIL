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

from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import platform
import sys
import threading
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import parse_qs, urlparse

from config import (
    DEFAULT_COMM_CONFIG,
    DEVICE_LIST,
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
from detection.anomaly_detector import AnomalyDetector, DEFAULT_ANOMALY_MODEL_PATH
from detection.threat_classifier import DEFAULT_CLASSIFIER_MODEL_PATH, ThreatClassifier
from environment.event_generator import EventGenerator
from environment.network_simulator import NetworkSimulator
from monitoring.audit_logger import AuditLogger
from monitoring.message_monitor import MessageMonitor


def _read_json_if_exists(path: Path) -> Optional[Dict[str, Any]]:
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None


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

    if any(k in low for k in ("login", "password", "auth", "brute", "credential")):
        threat = "login_anomaly"
    elif any(k in low for k in ("data", "transfer", "exfil", "upload", "download", "gb", "mb")):
        threat = "unusual_data_transfer"
    elif any(k in low for k in ("traffic", "flood", "ddos", "requests", "spike", "bandwidth")):
        threat = "unusual_traffic"
    elif any(k in low for k in ("access", "resource", "privilege", "admin", "unauthorized", "file")):
        threat = "suspicious_access"
    elif any(k in low for k in ("connection", "port", "beacon", "outbound", "lateral", "socket")):
        threat = "suspicious_connection"
    elif any(k in low for k in ("normal", "routine", "benign", "healthy")):
        threat = "normal"
    else:
        threat = "unusual_traffic"

    target_risk: Optional[str] = None
    if "critical" in low or "severe" in low or "urgent" in low:
        target_risk = "critical"
    elif "high" in low:
        target_risk = "high"
    elif "medium" in low or "moderate" in low:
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

        self._agent_manager: Any = None
        self._agent_manager_error: Optional[str] = None
        self._preprocessor: Optional[FeaturePreprocessor] = None
        self._anomaly_detector: Optional[AnomalyDetector] = None
        self._threat_classifier: Optional[ThreatClassifier] = None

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

    def _get_agent_manager(self) -> Any:
        if self._agent_manager is not None:
            return self._agent_manager
        try:
            from agents.agent_manager import AgentManager

            self._agent_manager = AgentManager.from_checkpoints()
            self._agent_manager_error = None
            return self._agent_manager
        except Exception as exc:
            self._agent_manager_error = f"{type(exc).__name__}: {exc}"
            raise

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
            threat_type = payload.get("threat_type")
            device_id = payload.get("device_id")
            target_risk = payload.get("target_risk")
            input_mode = "structured_scenario"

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

            manager = self._get_agent_manager()
            comm = manager.process_event(event)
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
            manager = self._get_agent_manager()
            decoded = manager.decode_manual_symbols(symbols)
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
                return {
                    "request": self.gateway.get_request(action_id).to_dict(),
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
