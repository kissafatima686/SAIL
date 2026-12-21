"""Agent Manager coordinating the live Event -> Agent A -> Channel -> Agent B workflow.

Keeps strict separation between:
  - original_event (accessible ONLY to the human monitoring layer)
  - Agent A's discrete symbolic signal
  - Agent B's learned receiver prediction & confidence scores

Usage:
    python -m agents.agent_manager
"""

from __future__ import annotations

# === SAIL MODULE GUIDE ===
# Purpose: Orchestrates live PyTorch inference from Event -> Detector -> Oona -> Channel -> Dos.
# Key Libraries Used:
#   - dataclasses: dataclasses (stdlib) — clean typed configuration and result containers
#   - datetime: datetime (stdlib) — consistent UTC ISO-8601 timestamps across all audit logs
#   - pathlib: pathlib (stdlib) — cross-platform file and directory path handling
#   - uuid: uuid (stdlib) — generating unique MSG- and ACT- identifiers for audit logging
#   - torch: PyTorch — deep learning framework for building & training Oona (Sender) and Dos (Receiver) MLPs from scratch
# =========================


from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence
import uuid

import torch

from agents.receiver import DEFAULT_RECEIVER_PATH, ReceiverAgent
from agents.sender import DEFAULT_SENDER_PATH, SenderAgent
from communication.channel import CommunicationChannel
from communication.decoder import LearnedMessageDecoder
from communication.noise import ChannelNoiseConfig
from communication.vocabulary import SymbolicVocabulary
from dataset.preprocessing import DEFAULT_PREPROCESSOR_PATH, FeaturePreprocessor, load_splits
from detection.anomaly_detector import AnomalyDetector, DEFAULT_ANOMALY_MODEL_PATH
from detection.threat_classifier import DEFAULT_CLASSIFIER_MODEL_PATH, ThreatClassifier
from training.communication_game import build_single_event_agent_a_features

SENDER_ID = "agent_a_threat_detector"
RECEIVER_ID = "agent_b_defense_analyst"


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class AgentCommunicationResult:
    """Structured record of one complete Agent A -> Channel -> Agent B exchange."""

    message_id: str
    timestamp: str
    sender_id: str
    receiver_id: str
    event_id: str
    original_event: Dict[str, Any]
    anomaly_result: Dict[str, Any]
    classifier_result: Dict[str, Any]
    transmitted_symbols: List[int]
    received_symbols: List[int]
    formatted_message: str
    channel_latency_ms: float
    corrupted_slots: int
    dropped_slots: int
    decoded_prediction: Dict[str, Any]
    model_version: str


class AgentManager:
    """Manages trained detection + emergent communication agents for live inference."""

    def __init__(
        self,
        preprocessor: FeaturePreprocessor,
        anomaly_detector: AnomalyDetector,
        threat_classifier: ThreatClassifier,
        sender: SenderAgent,
        receiver: ReceiverAgent,
        noise_config: Optional[ChannelNoiseConfig] = None,
    ) -> None:
        self.preprocessor = preprocessor
        self.anomaly_detector = anomaly_detector
        self.threat_classifier = threat_classifier
        self.sender = sender.eval()
        self.receiver = receiver.eval()
        self.vocabulary = SymbolicVocabulary(
            vocab_size=self.sender.vocab_size,
            message_length=self.sender.message_length,
        )
        self.channel = CommunicationChannel(
            vocabulary=self.vocabulary,
            noise_config=noise_config or ChannelNoiseConfig(),
        )
        self.decoder = LearnedMessageDecoder(
            receiver=self.receiver,
            vocabulary=self.vocabulary,
        )

    @classmethod
    def from_checkpoints(
        cls,
        preprocessor_path: Path = DEFAULT_PREPROCESSOR_PATH,
        anomaly_path: Path = DEFAULT_ANOMALY_MODEL_PATH,
        classifier_path: Path = DEFAULT_CLASSIFIER_MODEL_PATH,
        sender_path: Path = DEFAULT_SENDER_PATH,
        receiver_path: Path = DEFAULT_RECEIVER_PATH,
        noise_config: Optional[ChannelNoiseConfig] = None,
    ) -> "AgentManager":
        """Load all saved preprocessing, detection, and neural agent checkpoints."""
        return cls(
            preprocessor=FeaturePreprocessor.load(preprocessor_path),
            anomaly_detector=AnomalyDetector.load(anomaly_path),
            threat_classifier=ThreatClassifier.load(classifier_path),
            sender=SenderAgent.load_checkpoint(sender_path),
            receiver=ReceiverAgent.load_checkpoint(receiver_path),
            noise_config=noise_config,
        )

    @torch.no_grad()
    def process_event(self, event: Dict[str, Any]) -> AgentCommunicationResult:
        """Run one simulated event through Detector -> Agent A -> Channel -> Agent B."""
        x_agent_a, anom_info, clf_info = build_single_event_agent_a_features(
            event=event,
            preprocessor=self.preprocessor,
            anomaly_detector=self.anomaly_detector,
            threat_classifier=self.threat_classifier,
        )

        x_tensor = torch.from_numpy(x_agent_a)
        sent = self.sender(x_tensor, deterministic=True)
        packet = self.channel.transmit(sent.message_one_hot, sent.symbols)

        transmitted_syms = [int(s) for s in packet.transmitted_symbols[0].cpu().tolist()]
        received_syms = [int(s) for s in packet.received_symbols[0].cpu().tolist()]

        # Agent B receives ONLY received_syms — never `event` or `x_agent_a`
        decoded = self.decoder.decode(received_syms)

        return AgentCommunicationResult(
            message_id=f"MSG-{uuid.uuid4().hex[:8].upper()}",
            timestamp=_utc_now_iso(),
            sender_id=SENDER_ID,
            receiver_id=RECEIVER_ID,
            event_id=str(event.get("event_id", "EVT-UNKNOWN")),
            original_event=dict(event),
            anomaly_result=anom_info,
            classifier_result=clf_info,
            transmitted_symbols=transmitted_syms,
            received_symbols=received_syms,
            formatted_message=self.vocabulary.format_message(received_syms),
            channel_latency_ms=round(packet.latency_ms, 4),
            corrupted_slots=packet.corrupted_count,
            dropped_slots=packet.dropped_count,
            decoded_prediction=decoded,
            model_version=self.sender.model_version,
        )

    def process_events(self, events: Sequence[Dict[str, Any]]) -> List[AgentCommunicationResult]:
        return [self.process_event(ev) for ev in events]

    def decode_manual_symbols(self, symbols: Sequence[int]) -> Dict[str, Any]:
        """Decode an arbitrary discrete symbol sequence using trained Agent B."""
        return self.decoder.decode(symbols)


def verify_learned_protocol_on_test(
    n_samples: int = 300,
    show_examples: int = 10,
) -> Dict[str, Any]:
    """Verify trained Agent A <-> Agent B understanding on held-out test.csv events."""
    _, _, test_df = load_splits()
    manager = AgentManager.from_checkpoints()

    sample_df = test_df.head(min(n_samples, len(test_df)))
    events = sample_df.to_dict(orient="records")
    results = manager.process_events(events)

    # Compare against an untrained random ReceiverAgent receiving the EXACT same symbols
    torch.manual_seed(0)
    untrained_receiver = ReceiverAgent(
        vocab_size=manager.vocabulary.vocab_size,
        message_length=manager.vocabulary.message_length,
    ).eval()

    t_ok = r_ok = d_ok = j_ok = 0
    rand_j_ok = 0
    unique_msgs = set()

    for res in results:
        ev = res.original_event
        pred = res.decoded_prediction
        unique_msgs.add(tuple(res.transmitted_symbols))

        t_match = pred["predicted_threat"] == ev["threat_type"]
        r_match = pred["predicted_risk"] == ev["risk_level"]
        d_match = pred["predicted_device"] == ev["device_id"]
        t_ok += int(t_match)
        r_ok += int(r_match)
        d_ok += int(d_match)
        j_ok += int(t_match and r_match and d_match)

        rand_pred = untrained_receiver.decode_symbols(res.received_symbols)[0]
        if (
            rand_pred["predicted_threat"] == ev["threat_type"]
            and rand_pred["predicted_risk"] == ev["risk_level"]
            and rand_pred["predicted_device"] == ev["device_id"]
        ):
            rand_j_ok += 1

    n = max(1, len(results))
    summary = {
        "samples_tested": n,
        "threat_accuracy": t_ok / n,
        "risk_accuracy": r_ok / n,
        "device_accuracy": d_ok / n,
        "joint_exact_match": j_ok / n,
        "untrained_receiver_joint_match": rand_j_ok / n,
        "unique_messages_observed": len(unique_msgs),
        "examples": results[:show_examples],
    }
    return summary


def main() -> None:
    summary = verify_learned_protocol_on_test(n_samples=300, show_examples=8)
    print("SAIL Learned Protocol Verification (Held-Out Test Events)")
    print(f"  Samples tested:            {summary['samples_tested']}")
    print(f"  Threat Accuracy:           {summary['threat_accuracy']:.4f}")
    print(f"  Risk Accuracy:             {summary['risk_accuracy']:.4f}")
    print(f"  Device Accuracy:           {summary['device_accuracy']:.4f}")
    print(f"  Joint Exact Match (All 3): {summary['joint_exact_match']:.4f}")
    print(f"  Untrained Receiver Joint:  {summary['untrained_receiver_joint_match']:.4f}")
    print(f"  Unique 4-Symbol Messages:  {summary['unique_messages_observed']}")
    print("\nSample Emergent Communications (Agent A -> Agent B):")
    for res in summary["examples"]:
        ev = res.original_event
        pred = res.decoded_prediction
        print(
            f"  {res.event_id} | True=({ev['threat_type']}, {ev['risk_level']}, {ev['device_id']}) "
            f"-> Signal={res.formatted_message} "
            f"-> AgentB=({pred['predicted_threat']}, {pred['predicted_risk']}, "
            f"{pred['predicted_device']} | conf={pred['overall_confidence']:.2f})"
        )


if __name__ == "__main__":
    main()
