"""Integration tests for the SAIL local HTTP API bridge (api/server.py)."""

from __future__ import annotations

import json
import threading
from urllib.request import Request, urlopen

from api.server import SAILBackendState, create_server


def _get_json(url: str) -> dict:
    with urlopen(url, timeout=5) as resp:
        assert resp.status == 200
        return json.loads(resp.read().decode("utf-8"))


def _post_json(url: str, payload: dict) -> dict:
    data = json.dumps(payload).encode("utf-8")
    req = Request(url, data=data, headers={"Content-Type": "application/json"}, method="POST")
    with urlopen(req, timeout=5) as resp:
        assert resp.status == 200
        return json.loads(resp.read().decode("utf-8"))


def test_api_health_overview_reports_and_network_endpoints() -> None:
    state = SAILBackendState()
    server = create_server(host="127.0.0.1", port=0, state=state)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    try:
        base = f"http://127.0.0.1:{port}"
        health = _get_json(f"{base}/api/health")
        assert health["backend_connected"] is True
        assert health["agent_a_ready"] is True
        assert health["agent_b_ready"] is True
        assert health["dataset_available"] is True

        overview = _get_json(f"{base}/api/overview")
        assert overview["network"]["device_count"] == 5
        assert overview["measured_metrics"]["threat_classifier_accuracy"] > 0.95
        assert overview["measured_metrics"]["emergent_joint_match"] > 0.80

        reports = _get_json(f"{base}/api/reports")
        assert reports["detection"] is not None
        assert reports["training"] is not None
        assert reports["experiments"] is not None

        net = _post_json(f"{base}/api/network/start", {})
        assert net["is_running"] is True
    finally:
        server.shutdown()
        server.server_close()
