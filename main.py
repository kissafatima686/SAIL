"""SAIL — Secure Agent Interaction Language (Terminal Application).

Interactive Rich terminal interface integrating all 13 functional workflows:
  1. Start Network Simulation
  2. Generate Network Events
  3. Run Anomaly Detection
  4. Run Threat Classification
  5. Train Communication Agents
  6. Start Agent Communication
  7. Decode Agent Messages
  8. View Communication Logs
  9. Review Defense Recommendations
 10. Approve / Reject Simulated Action
 11. Run Model Evaluation
 12. View Training Results
 13. Exit

SAFETY NOTICE:
All hosts, traffic, and defensive actions are strictly simulated in local
memory/files. No real networks or OS firewalls are ever accessed.

Usage:
    python main.py
"""

from __future__ import annotations

# === SAIL MODULE GUIDE ===
# Purpose: 13-option interactive Rich terminal application integrating simulation, ML detection, emergent communication, human approval, and audit logs.
# Key Libraries Used:
#   - json: json (stdlib) — reading/writing structured JSON reports and append-only JSONL audit logs
#   - pathlib: pathlib (stdlib) — cross-platform file and directory path handling
#   - rich: Rich — building formatted terminal menus, tables, and panels in main.py
# =========================


import json
from pathlib import Path
import re
from typing import Any, Dict, List, Optional

from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.prompt import IntPrompt, Prompt
from rich.table import Table

from config import (
    ACTION_DISPLAY_NAMES,
    DEFAULT_COMM_CONFIG,
    MODELS_DIR,
    RESULTS_DIR,
    RISK_DISPLAY_NAMES,
    THREAT_DISPLAY_NAMES,
    ensure_directories,
)
from dataset.generate_data import generate_and_save_datasets
from dataset.preprocessing import (
    DEFAULT_PREPROCESSOR_PATH,
    FeaturePreprocessor,
    fit_and_save_preprocessor,
    load_splits,
)
from defense.action_recommender import recommend_from_prediction
from defense.approval_gateway import ApprovalGateway, UnauthorizedActionError
from defense.simulated_actions import SimulatedDefenseExecutor
from detection.anomaly_detector import (
    AnomalyDetector,
    DEFAULT_ANOMALY_MODEL_PATH,
    train_and_save_anomaly_detector,
)
from detection.threat_classifier import (
    DEFAULT_CLASSIFIER_MODEL_PATH,
    ThreatClassifier,
    train_and_save_threat_classifier,
)
from environment.event_generator import EventGenerator
from environment.network_simulator import NetworkSimulator
from monitoring.audit_logger import AuditLogger
from monitoring.human_decoder import HumanDecoder
from monitoring.message_monitor import MessageMonitor

RISK_STYLE = {
    "low": "green",
    "medium": "yellow",
    "high": "bold orange1",
    "critical": "bold red",
}

STATUS_STYLE = {
    "normal": "green",
    "monitored": "cyan",
    "flagged": "yellow",
    "isolated": "bold red",
    "under_investigation": "magenta",
}


class SAILTerminalApp:
    """Stateful interactive terminal application for the SAIL research system."""

    def __init__(self, console: Optional[Console] = None) -> None:
        ensure_directories()
        self.console = console or Console()
        self.simulator = NetworkSimulator()
        self.simulator.load_state()
        self.event_generator = EventGenerator(simulator=self.simulator)
        self.audit_logger = AuditLogger()
        self.monitor = MessageMonitor(audit_logger=self.audit_logger)
        self.gateway = ApprovalGateway(audit_logger=self.audit_logger)
        self.executor = SimulatedDefenseExecutor(
            simulator=self.simulator,
            gateway=self.gateway,
            audit_logger=self.audit_logger,
        )
        self.recent_events: List[Dict[str, Any]] = []

    # ------------------------------------------------------------------
    # Status Helpers
    # ------------------------------------------------------------------
    def _checkpoint_status(self) -> Dict[str, bool]:
        return {
            "preprocessor": DEFAULT_PREPROCESSOR_PATH.is_file(),
            "anomaly_detector": DEFAULT_ANOMALY_MODEL_PATH.is_file(),
            "threat_classifier": DEFAULT_CLASSIFIER_MODEL_PATH.is_file(),
            "sender": (MODELS_DIR / "sender.pt").is_file(),
            "receiver": (MODELS_DIR / "receiver.pt").is_file(),
        }

    def _render_header_and_menu(self) -> None:
        ckpt = self._checkpoint_status()
        sim_state = "[green]RUNNING[/green]" if self.simulator.is_running else "[yellow]STOPPED[/yellow]"
        det_ready = (
            "[green]READY[/green]"
            if (ckpt["preprocessor"] and ckpt["anomaly_detector"] and ckpt["threat_classifier"])
            else "[red]NOT TRAINED[/red]"
        )
        comm_ready = (
            "[green]TRAINED[/green]"
            if (ckpt["sender"] and ckpt["receiver"])
            else "[red]NOT TRAINED[/red]"
        )
        pending_cnt = len(self.gateway.list_pending())

        banner = (
            "[bold cyan]SAIL — SECURE AGENT INTERACTION LANGUAGE[/bold cyan]\n"
            "[dim]Emergent Communication Multi-Agent Cybersecurity Defense Prototype (Simulated)[/dim]\n\n"
            f"Simulation: {sim_state}  |  Detection Models: {det_ready}  |  "
            f"Emergent Agents: {comm_ready}  |  Pending Approvals: [bold yellow]{pending_cnt}[/bold yellow]"
        )
        self.console.print(Panel(banner, border_style="cyan", box=box.DOUBLE))

        menu_items = [
            ("1", "Start Network Simulation"),
            ("2", "Generate Network Events"),
            ("3", "Run Anomaly Detection"),
            ("4", "Run Threat Classification"),
            ("5", "Train Communication Agents"),
            ("6", "Start Agent Communication"),
            ("7", "Decode Agent Messages"),
            ("8", "View Communication Logs"),
            ("9", "Review Defense Recommendations"),
            ("10", "Approve / Reject Simulated Action"),
            ("11", "Run Model Evaluation"),
            ("12", "View Training Results"),
            ("13", "Exit"),
        ]
        table = Table(show_header=False, box=box.SIMPLE, pad_edge=False)
        table.add_column("Option", style="bold cyan", width=4, justify="right")
        table.add_column("Action", style="white")
        for num, label in menu_items:
            table.add_row(f"{num}.", label)
        self.console.print(table)

    def _print_network_table(self) -> None:
        table = Table(title="Simulated Organization Network", box=box.ROUNDED)
        table.add_column("Device ID", style="bold cyan")
        table.add_column("Role")
        table.add_column("Criticality")
        table.add_column("Status")
        table.add_column("Alerts", justify="right")
        table.add_column("Description")

        for dev in self.simulator.devices.values():
            st_style = STATUS_STYLE.get(dev.status, "white")
            table.add_row(
                dev.device_id,
                dev.role,
                dev.criticality,
                f"[{st_style}]{dev.status.upper()}[/{st_style}]",
                str(dev.active_alerts),
                dev.description,
            )
        self.console.print(table)

    def _ensure_recent_events(self, count: int = 5) -> List[Dict[str, Any]]:
        if not self.recent_events:
            if not self.simulator.is_running:
                self.simulator.start()
            self.recent_events = self.event_generator.generate_events(count)
            self.simulator.save_state()
        return self.recent_events

    # ------------------------------------------------------------------
    # Option 1: Start Network Simulation
    # ------------------------------------------------------------------
    def option_start_simulation(self) -> None:
        self.simulator.start()
        self.simulator.save_state()
        self.console.print("[green]Simulated network environment started (strictly local).[/green]")
        self._print_network_table()

    # ------------------------------------------------------------------
    # Option 2: Generate Network Events
    # ------------------------------------------------------------------
    def option_generate_events(self) -> None:
        if not self.simulator.is_running:
            self.simulator.start()

        mode = Prompt.ask(
            "Choose mode",
            choices=["live", "dataset"],
            default="live",
        )
        if mode == "dataset":
            self.console.print("[cyan]Generating reproducible 12,000-record dataset (70/15/15 split)...[/cyan]")
            summary = generate_and_save_datasets()
            fit_and_save_preprocessor()
            self.console.print(
                f"[green]Dataset generated:[/green] train={summary['splits']['train']}, "
                f"val={summary['splits']['validation']}, test={summary['splits']['test']} "
                f"(cross-split duplicates={summary['cross_split_feature_duplicates']})."
            )
            return

        n = IntPrompt.ask("How many live simulated events to generate?", default=5)
        n = max(1, min(n, 50))
        events = self.event_generator.generate_events(n)
        self.recent_events = events
        self.simulator.save_state()

        table = Table(title=f"Generated {len(events)} Simulated Network Events", box=box.ROUNDED)
        table.add_column("Event ID", style="cyan")
        table.add_column("Device")
        table.add_column("Failed Logins", justify="right")
        table.add_column("Req/Min", justify="right")
        table.add_column("Data (MB)", justify="right")
        table.add_column("Conn Freq", justify="right")
        table.add_column("Hour", justify="right")
        for ev in events:
            table.add_row(
                ev["event_id"],
                ev["device_id"],
                str(ev["failed_logins"]),
                f"{ev['requests_per_minute']:.1f}",
                f"{ev['data_transfer_mb']:.1f}",
                f"{ev['connection_frequency']:.1f}",
                str(ev["hour_of_day"]),
            )
        self.console.print(table)

    # ------------------------------------------------------------------
    # Option 3: Run Anomaly Detection
    # ------------------------------------------------------------------
    def option_run_anomaly_detection(self) -> None:
        if not DEFAULT_PREPROCESSOR_PATH.is_file() or not DEFAULT_ANOMALY_MODEL_PATH.is_file():
            self.console.print("[yellow]Anomaly detector not trained yet. Training Isolation Forest now...[/yellow]")
            if not DEFAULT_PREPROCESSOR_PATH.is_file():
                fit_and_save_preprocessor()
            train_and_save_anomaly_detector()

        prep = FeaturePreprocessor.load()
        det = AnomalyDetector.load()
        events = self._ensure_recent_events(5)

        table = Table(title="Isolation Forest Anomaly Detection Results", box=box.ROUNDED)
        table.add_column("Event ID", style="cyan")
        table.add_column("Device")
        table.add_column("Anomaly Score", justify="right")
        table.add_column("Prediction")

        for ev in events:
            x = prep.transform_single_event(ev)
            res = det.predict_single(x)
            badge = "[bold red]ANOMALOUS[/bold red]" if res["is_anomaly"] else "[green]NORMAL[/green]"
            table.add_row(
                ev["event_id"],
                ev["device_id"],
                f"{res['anomaly_score']:+.4f}",
                badge,
            )
        self.console.print(table)

    # ------------------------------------------------------------------
    # Option 4: Run Threat Classification
    # ------------------------------------------------------------------
    def option_run_threat_classification(self) -> None:
        if not DEFAULT_PREPROCESSOR_PATH.is_file() or not DEFAULT_CLASSIFIER_MODEL_PATH.is_file():
            self.console.print("[yellow]Threat classifier not trained yet. Training Random Forest now...[/yellow]")
            if not DEFAULT_PREPROCESSOR_PATH.is_file():
                fit_and_save_preprocessor()
            train_and_save_threat_classifier()

        prep = FeaturePreprocessor.load()
        clf = ThreatClassifier.load()
        events = self._ensure_recent_events(5)

        table = Table(title="Random Forest Threat Classification Results", box=box.ROUNDED)
        table.add_column("Event ID", style="cyan")
        table.add_column("Device")
        table.add_column("Predicted Threat")
        table.add_column("Confidence", justify="right")
        table.add_column("Baseline Risk")

        for ev in events:
            x = prep.transform_single_event(ev)
            res = clf.predict_single(x)
            risk_lvl = res.get("risk_level", "low")
            r_style = RISK_STYLE.get(risk_lvl, "white")
            table.add_row(
                ev["event_id"],
                ev["device_id"],
                THREAT_DISPLAY_NAMES.get(res["threat_type"], res["threat_type"]),
                f"{res['threat_confidence']:.2%}",
                f"[{r_style}]{RISK_DISPLAY_NAMES.get(risk_lvl, risk_lvl)}[/{r_style}]",
            )
        self.console.print(table)

    # ------------------------------------------------------------------
    # Option 5: Train Communication Agents
    # ------------------------------------------------------------------
    def option_train_agents(self) -> None:
        ckpt = self._checkpoint_status()
        if not (ckpt["preprocessor"] and ckpt["anomaly_detector"] and ckpt["threat_classifier"]):
            self.console.print("[yellow]Training prerequisite detection models first...[/yellow]")
            fit_and_save_preprocessor()
            train_and_save_anomaly_detector()
            train_and_save_threat_classifier()

        epochs = IntPrompt.ask("Number of training epochs", default=DEFAULT_COMM_CONFIG.epochs)
        epochs = max(5, min(epochs, 200))

        from config import CommunicationConfig
        from training.train_agents import train_communication_agents

        cfg = CommunicationConfig(epochs=epochs)
        self.console.print(
            f"[cyan]Training Agent A (Sender) & Agent B (Receiver) from scratch for up to {epochs} epochs...[/cyan]"
        )
        summary = train_communication_agents(cfg=cfg, verbose=True)
        self.audit_logger.log_training_run(
            model_name="sail_emergent_agents",
            model_version=summary["model_version"],
            metrics=summary["best_validation"],
            checkpoints=summary["checkpoints"],
        )
        bv = summary["best_validation"]
        uv = summary["untrained_validation"]
        self.console.print(
            Panel(
                f"[green]Training complete in {summary['training_time_seconds']:.1f}s "
                f"(best epoch {summary['config']['best_epoch']})[/green]\n"
                f"Untrained Val Joint Match: [red]{uv['joint_exact_match']:.2%}[/red]\n"
                f"Trained Val Joint Match:   [bold green]{bv['joint_exact_match']:.2%}[/bold green] "
                f"(Threat={bv['threat_acc']:.2%}, Risk={bv['risk_acc']:.2%}, Device={bv['device_acc']:.2%})\n"
                f"Unique 4-Symbol Codes:     {bv['unique_messages']}",
                title="Emergent Communication Training Summary",
                border_style="green",
            )
        )

    # ------------------------------------------------------------------
    # Option 6: Start Agent Communication
    # ------------------------------------------------------------------
    def option_start_agent_communication(self) -> None:
        ckpt = self._checkpoint_status()
        if not all(ckpt.values()):
            self.console.print(
                "[red]Missing trained model checkpoints.[/red] "
                "Please run Options 3, 4, and 5 first so Agent A & Agent B are trained."
            )
            return

        from agents.agent_manager import AgentManager

        manager = AgentManager.from_checkpoints()
        events = self._ensure_recent_events(5)
        self.console.print(
            f"[cyan]Running {len(events)} simulated event(s) through Agent A -> Channel -> Agent B...[/cyan]"
        )

        for ev in events:
            comm = manager.process_event(ev)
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
            report_text = HumanDecoder.format_supervision_report(recorded["supervision_view"])
            r_style = RISK_STYLE.get(rec.predicted_risk, "white")
            self.console.print(
                Panel(
                    report_text + f"\n  Approval Request ID: {req.action_id} (status={req.approval_status})",
                    title=f"Agent Exchange — {comm.event_id} ({req.action_id})",
                    border_style=r_style,
                )
            )

        self.console.print(
            "[green]All exchanges recorded in logs/audit_log.jsonl. "
            "Use Option 8 to inspect logs or Option 10 to approve/reject pending actions.[/green]"
        )

    # ------------------------------------------------------------------
    # Option 7: Decode Agent Messages
    # ------------------------------------------------------------------
    def option_decode_message(self) -> None:
        ckpt = self._checkpoint_status()
        if not (ckpt["sender"] and ckpt["receiver"]):
            self.console.print("[red]Agent B is not trained yet. Run Option 5 first.[/red]")
            return

        from agents.agent_manager import AgentManager
        from communication.decoder import MessageDecodingError

        manager = AgentManager.from_checkpoints()
        raw = Prompt.ask(
            f"Enter {manager.vocabulary.message_length} symbol integers "
            f"(0..{manager.vocabulary.vocab_size - 1}, or -1 for dropped), e.g. '9 6 7 5'"
        )
        tokens = re.findall(r"-?\d+", raw)
        symbols = [int(t) for t in tokens]

        try:
            decoded = manager.decode_manual_symbols(symbols)
        except MessageDecodingError as exc:
            self.audit_logger.log_decoding_failure(
                raw_message=raw,
                error=str(exc),
                model_version=manager.receiver.model_version,
            )
            self.console.print(f"[red]Decoding failed (logged to audit_log.jsonl):[/red] {exc}")
            return

        rec = recommend_from_prediction(decoded)
        self.console.print(
            Panel(
                f"Encoded Signal:      [bold cyan]{decoded['formatted_message']}[/bold cyan]\n"
                f"Predicted Threat:    {decoded['threat_display']} (conf={decoded['threat_confidence']:.2%})\n"
                f"Predicted Risk:      {decoded['risk_display']} (conf={decoded['risk_confidence']:.2%})\n"
                f"Predicted Device:    {decoded['predicted_device']} (conf={decoded['device_confidence']:.2%})\n"
                f"Overall Confidence:  {decoded['overall_confidence']:.2%}\n"
                f"Proposed Solution:   [bold]{rec.action_display}[/bold]\n"
                f"Rationale:           {rec.rationale}\n"
                "[dim](Prediction generated by trained Agent B — not verified ground truth.)[/dim]",
                title="Agent B Learned Message Decoding",
                border_style="cyan",
            )
        )

    # ------------------------------------------------------------------
    # Option 8: View Communication Logs (Problem -> Symbols -> Solution -> Decision)
    # ------------------------------------------------------------------
    def option_view_logs(self) -> None:
        summary = self.monitor.summarize_logs()
        comms = self.monitor.get_recent_communications(limit=25)

        if not comms:
            self.console.print(
                "[yellow]No agent communications logged yet.[/yellow] "
                "Run Option 6 (Start Agent Communication) first."
            )
            return

        self.console.print(
            f"[cyan]Audit Log Summary:[/cyan] {summary['total_records']} total records | "
            f"{summary['total_communications']} communications | "
            f"{summary['unique_signals_logged']} unique signals | "
            f"Decisions: {summary['approval_decisions']}"
        )

        table = Table(
            title="Recent Agent Communications & Proposed Solutions",
            box=box.ROUNDED,
        )
        table.add_column("Event ID", style="cyan")
        table.add_column("Device")
        table.add_column("Agent A Signal", style="bold magenta")
        table.add_column("Agent B Prediction")
        table.add_column("Conf", justify="right")
        table.add_column("Proposed Solution")
        table.add_column("Approval")

        for c in comms:
            pred = c.get("decoded_prediction", {})
            risk_lvl = pred.get("predicted_risk", "low")
            r_style = RISK_STYLE.get(risk_lvl, "white")
            table.add_row(
                str(c.get("event_id", "")),
                str(c.get("affected_device", "")),
                str(c.get("encoded_message", [])),
                f"{pred.get('predicted_threat', '?')} / [{r_style}]{risk_lvl}[/{r_style}]",
                f"{float(c.get('confidence', 0.0)):.0%}",
                str(c.get("proposed_action_display", c.get("proposed_action", ""))),
                str(c.get("approval_status", "pending")),
            )
        self.console.print(table)

        inspect_id = Prompt.ask(
            "Enter an Event ID to inspect full problem/communication/solution timeline (or press Enter to skip)",
            default="",
        ).strip()
        if inspect_id:
            story = self.monitor.inspect_problem(inspect_id)
            if not story["found"]:
                self.console.print(f"[yellow]No audit records found for {inspect_id}.[/yellow]")
                return
            lines = [f"[bold cyan]Chronological Audit Story for {inspect_id}[/bold cyan]"]
            for rec in story["chronological_records"]:
                rtype = rec.get("record_type", "record").upper()
                ts = rec.get("timestamp", "")
                if rtype == "COMMUNICATION":
                    lines.append(
                        f"\n[{ts}] [bold]AGENT COMMUNICATION[/bold] ({rec.get('message_id')})\n"
                        f"  Problem Telemetry: {rec.get('original_event_summary')}\n"
                        f"  Agent A Signal:    {rec.get('encoded_message')}\n"
                        f"  Agent B Decoded:   {rec.get('decoded_prediction')} (conf={rec.get('confidence')})\n"
                        f"  Proposed Solution: {rec.get('proposed_action_display')} — {rec.get('solution_reason')}"
                    )
                elif rtype == "APPROVAL_DECISION":
                    lines.append(
                        f"\n[{ts}] [bold]SUPERVISOR DECISION[/bold] ({rec.get('action_id')})\n"
                        f"  Decision: {rec.get('approval_status')} by {rec.get('reviewer')} | Notes: {rec.get('notes')}"
                    )
                elif rtype == "SIMULATION_OUTCOME":
                    lines.append(
                        f"\n[{ts}] [bold]SIMULATED EXECUTION[/bold] ({rec.get('action_id')})\n"
                        f"  Device {rec.get('affected_device')}: {rec.get('previous_status')} -> {rec.get('new_status')}"
                    )
                else:
                    lines.append(f"\n[{ts}] [bold]{rtype}[/bold]: {rec}")
            self.console.print(Panel("\n".join(lines), border_style="cyan"))

    # ------------------------------------------------------------------
    # Option 9: Review Defense Recommendations
    # ------------------------------------------------------------------
    def option_review_recommendations(self) -> None:
        all_reqs = self.gateway.list_all()
        if not all_reqs:
            self.console.print(
                "[yellow]No defense recommendations queued yet.[/yellow] "
                "Run Option 6 (Start Agent Communication) first."
            )
            return

        table = Table(title="Defense Action Recommendations Queue", box=box.ROUNDED)
        table.add_column("Action ID", style="bold cyan")
        table.add_column("Event ID")
        table.add_column("Target")
        table.add_column("Predicted Threat / Risk")
        table.add_column("Conf", justify="right")
        table.add_column("Recommended Action")
        table.add_column("Approval")
        table.add_column("Execution")

        for req in all_reqs[-25:]:
            r_style = RISK_STYLE.get(req.predicted_risk, "white")
            table.add_row(
                req.action_id,
                req.event_id,
                req.target_device,
                f"{req.predicted_threat} / [{r_style}]{req.predicted_risk}[/{r_style}]",
                f"{req.confidence:.0%}",
                req.action_display,
                req.approval_status,
                req.execution_status,
            )
        self.console.print(table)

    # ------------------------------------------------------------------
    # Option 10: Approve / Reject Simulated Action
    # ------------------------------------------------------------------
    def option_approve_reject_action(self) -> None:
        pending = self.gateway.list_pending()
        if not pending:
            self.console.print("[green]No pending consequential actions require approval.[/green]")
            return

        table = Table(title="Pending Consequential Actions (Human Approval Required)", box=box.ROUNDED)
        table.add_column("Action ID", style="bold cyan")
        table.add_column("Event ID")
        table.add_column("Target")
        table.add_column("Proposed Solution")
        table.add_column("Confidence", justify="right")
        table.add_column("Rationale")

        for req in pending:
            table.add_row(
                req.action_id,
                req.event_id,
                req.target_device,
                req.action_display,
                f"{req.confidence:.0%}",
                req.rationale,
            )
        self.console.print(table)

        valid_ids = [r.action_id for r in pending]
        action_id = Prompt.ask("Enter Action ID to decide on", default=valid_ids[0]).strip()
        if action_id not in valid_ids:
            self.console.print(f"[red]Invalid Action ID '{action_id}'.[/red]")
            return

        decision = Prompt.ask(
            "Supervisor Decision",
            choices=["approve", "reject", "review"],
            default="review",
        )
        notes = Prompt.ask("Supervisor notes (optional)", default="")

        try:
            if decision == "approve":
                self.gateway.approve(action_id, reviewer="human_supervisor", notes=notes)
                outcome = self.executor.execute_approved_action(action_id)
                self.console.print(
                    f"[bold green]APPROVED & EXECUTED (SIMULATED ONLY):[/bold green] "
                    f"{outcome['device_id']} status changed "
                    f"{outcome['previous_status']} -> {outcome['new_status']}."
                )
                self._print_network_table()
            elif decision == "reject":
                self.gateway.reject(action_id, reviewer="human_supervisor", notes=notes)
                self.console.print(
                    f"[bold red]REJECTED:[/bold red] Action {action_id} will NEVER be executed."
                )
            else:
                self.gateway.request_review(action_id, reviewer="human_supervisor", notes=notes)
                self.console.print(
                    f"[yellow]REVIEW REQUESTED:[/yellow] Action {action_id} remains unexecuted."
                )
        except UnauthorizedActionError as exc:
            self.console.print(f"[red]Gateway blocked action:[/red] {exc}")

    # ------------------------------------------------------------------
    # Option 11: Run Model Evaluation
    # ------------------------------------------------------------------
    def option_run_evaluation(self) -> None:
        scope = Prompt.ask(
            "Evaluation scope",
            choices=["detection", "protocols", "all"],
            default="all",
        )
        if scope in ("detection", "all"):
            from detection.evaluate_detection import evaluate_all_detection_models

            self.console.print("[cyan]Evaluating Isolation Forest & Random Forest on val/test...[/cyan]")
            det_rep = evaluate_all_detection_models()
            at = det_rep["anomaly_detection"]["test"]
            ct = det_rep["threat_classification"]["test"]
            self.console.print(
                f"[green]Detection Test Metrics:[/green] "
                f"IsolationForest F1={at['f1']:.4f} (FPR={at['false_positive_rate']:.4f}) | "
                f"RandomForest Macro-F1={ct['f1_macro']:.4f}"
            )

        if scope in ("protocols", "all"):
            ckpt = self._checkpoint_status()
            if not (ckpt["sender"] and ckpt["receiver"]):
                self.console.print("[red]Emergent agents not trained yet. Run Option 5 first.[/red]")
                return
            from evaluation.experiments import run_all_experiments

            self.console.print(
                "[cyan]Running 3-way protocol comparison, noise sweeps, generalization & ablations...[/cyan]"
            )
            exp_rep = run_all_experiments(run_ablations=True, verbose=True)
            self._print_protocol_comparison_table(exp_rep["protocol_comparison"])
            self.console.print(f"[green]Full report saved to:[/green] {exp_rep['report_path']}")

    def _print_protocol_comparison_table(self, pc: Dict[str, Dict[str, Any]]) -> None:
        table = Table(title="3-Way Communication Protocol Comparison (Test Set)", box=box.ROUNDED)
        table.add_column("Method", style="bold cyan")
        table.add_column("Threat Acc", justify="right")
        table.add_column("Risk Acc", justify="right")
        table.add_column("Device Acc", justify="right")
        table.add_column("Joint Match", justify="right")
        table.add_column("Rec Rate", justify="right")
        table.add_column("Size (B)", justify="right")
        table.add_column("Sample Message")

        for key in ("method_a_natural_language", "method_b_manual_codebook", "method_c_emergent"):
            if key not in pc:
                continue
            m = pc[key]
            table.add_row(
                m["method"],
                f"{m['threat_accuracy']:.2%}",
                f"{m['risk_accuracy']:.2%}",
                f"{m['device_accuracy']:.2%}",
                f"{m['joint_exact_match']:.2%}",
                f"{m['correct_recommendation_rate']:.2%}",
                f"{m['avg_message_bytes']:.1f}",
                str(m.get("sample_message", "")),
            )
        self.console.print(table)

    # ------------------------------------------------------------------
    # Option 12: View Training Results
    # ------------------------------------------------------------------
    def option_view_training_results(self) -> None:
        hist_path = RESULTS_DIR / "training_history.json"
        if not hist_path.is_file():
            self.console.print(
                "[yellow]No training results found yet.[/yellow] Run Option 5 (Train Communication Agents) first."
            )
            return

        data = json.loads(hist_path.read_text(encoding="utf-8"))
        uv = data["untrained_validation"]
        bv = data["best_validation"]
        cfg = data["config"]

        self.console.print(
            Panel(
                f"Model Version:   [bold]{data['model_version']}[/bold]\n"
                f"Vocab / Length:  V={cfg['vocab_size']}, L={cfg['message_length']} "
                f"| Best Epoch: {cfg['best_epoch']}/{cfg['epochs_run']} "
                f"| Time: {data['training_time_seconds']:.2f}s\n"
                f"Untrained Val:   Threat={uv['threat_acc']:.2%}, Risk={uv['risk_acc']:.2%}, "
                f"Device={uv['device_acc']:.2%}, Joint={uv['joint_exact_match']:.2%}\n"
                f"Trained Val:     [bold green]Threat={bv['threat_acc']:.2%}, Risk={bv['risk_acc']:.2%}, "
                f"Device={bv['device_acc']:.2%}, Joint={bv['joint_exact_match']:.2%}[/bold green]\n"
                f"Unique Signals:  {bv['unique_messages']}\n"
                f"Curves Plot:     {data['checkpoints'].get('curves_plot')}",
                title="Emergent Communication Training Results",
                border_style="green",
            )
        )

        exp_path = RESULTS_DIR / "experiments_report.json"
        if exp_path.is_file():
            exp_data = json.loads(exp_path.read_text(encoding="utf-8"))
            self._print_protocol_comparison_table(exp_data["protocol_comparison"])

    # ------------------------------------------------------------------
    # Main Loop
    # ------------------------------------------------------------------
    def run(self) -> None:
        handlers = {
            "1": self.option_start_simulation,
            "2": self.option_generate_events,
            "3": self.option_run_anomaly_detection,
            "4": self.option_run_threat_classification,
            "5": self.option_train_agents,
            "6": self.option_start_agent_communication,
            "7": self.option_decode_message,
            "8": self.option_view_logs,
            "9": self.option_review_recommendations,
            "10": self.option_approve_reject_action,
            "11": self.option_run_evaluation,
            "12": self.option_view_training_results,
        }
        while True:
            self.console.print()
            self._render_header_and_menu()
            choice = Prompt.ask("Select option [1-13]", default="13").strip()
            if choice == "13":
                self.simulator.save_state()
                self.console.print("[cyan]Simulation state saved. Exiting SAIL.[/cyan]")
                break
            handler = handlers.get(choice)
            if handler is None:
                self.console.print(f"[red]Invalid option '{choice}'. Please choose 1 to 13.[/red]")
                continue
            try:
                handler()
            except KeyboardInterrupt:
                self.console.print("\n[yellow]Action cancelled by user.[/yellow]")
            except Exception as exc:
                self.console.print(f"[bold red]Error:[/bold red] {exc}")


def main() -> None:
    app = SAILTerminalApp()
    app.run()


if __name__ == "__main__":
    main()
