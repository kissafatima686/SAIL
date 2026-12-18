"""Integration smoke tests for Chunk 20: SAILTerminalApp (main.py)."""

from __future__ import annotations

from io import StringIO

from rich.console import Console

import main as sail_main


def test_terminal_app_initializes_and_renders_menu_cleanly() -> None:
    buf = StringIO()
    console = Console(file=buf, force_terminal=False, width=100)
    app = sail_main.SAILTerminalApp(console=console)

    app._render_header_and_menu()
    output = buf.getvalue()
    assert "SAIL" in output
    assert "Start Network Simulation" in output
    assert "View Communication Logs" in output
    assert "Approve / Reject Simulated Action" in output
    assert "Exit" in output


def test_terminal_app_detection_and_results_options_run_without_crash() -> None:
    buf = StringIO()
    console = Console(file=buf, force_terminal=False, width=100)
    app = sail_main.SAILTerminalApp(console=console)

    app.option_start_simulation()
    app.option_run_anomaly_detection()
    app.option_run_threat_classification()
    app.option_view_training_results()

    text = buf.getvalue()
    assert "Simulated Organization Network" in text
    assert "Isolation Forest Anomaly Detection Results" in text
    assert "Random Forest Threat Classification Results" in text
    assert "Emergent Communication Training Results" in text
