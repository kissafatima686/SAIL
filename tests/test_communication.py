"""Unit tests for Chunk 11: Vocabulary, noise, communication channel, and decoder."""

from __future__ import annotations

import pytest
import torch

from agents.receiver import ReceiverAgent
from agents.sender import SenderAgent
from communication.channel import CommunicationChannel
from communication.decoder import LearnedMessageDecoder, MessageDecodingError
from communication.noise import ChannelNoiseConfig
from communication.vocabulary import DROPPED_SYMBOL_ID, SymbolicVocabulary


def test_vocabulary_metrics_and_validation() -> None:
    vocab = SymbolicVocabulary(vocab_size=16, message_length=4)
    assert vocab.bits_per_symbol == 4
    assert vocab.message_bits == 16
    assert vocab.message_bytes == 2.0
    assert vocab.total_codebook_capacity == 65536

    vocab.validate_message([0, 5, 12, 15], allow_dropped=False)
    vocab.validate_message([3, -1, 1, 6], allow_dropped=True)
    assert vocab.format_message([3, -1, 1, 6]) == "[3, _, 1, 6]"

    with pytest.raises(ValueError):
        vocab.validate_message([0, 1, 2])  # wrong length
    with pytest.raises(ValueError):
        vocab.validate_message([0, 1, 2, 16])  # out of range
    with pytest.raises(ValueError):
        vocab.validate_message([0, -1, 2, 3], allow_dropped=False)


def test_clean_channel_preserves_symbols_and_gradients() -> None:
    torch.manual_seed(42)
    sender = SenderAgent(input_dim=19, vocab_size=16, message_length=4, hidden_dim=32)
    receiver = ReceiverAgent(vocab_size=16, message_length=4, embedding_dim=16, hidden_dim=32)
    channel = CommunicationChannel(
        vocabulary=SymbolicVocabulary(16, 4),
        noise_config=ChannelNoiseConfig(corruption_rate=0.0, dropout_rate=0.0),
    )

    sender.train()
    x = torch.randn(6, 19)
    sent = sender(x, temperature=1.0, hard=True)
    packet = channel.transmit(sent.message_one_hot, sent.symbols)

    assert packet.corrupted_count == 0
    assert packet.dropped_count == 0
    assert torch.equal(packet.transmitted_symbols, packet.received_symbols)

    rec = receiver(packet.message_one_hot)
    loss = rec.threat_logits.pow(2).mean()
    loss.backward()
    assert sender.encoder[0].weight.grad is not None
    assert sender.encoder[0].weight.grad.abs().sum().item() > 0.0


def test_channel_symbol_corruption_and_dropout() -> None:
    vocab = SymbolicVocabulary(vocab_size=16, message_length=4)

    # 100% corruption must change every symbol to a DIFFERENT valid symbol
    corr_channel = CommunicationChannel(
        vocabulary=vocab,
        noise_config=ChannelNoiseConfig(corruption_rate=1.0, dropout_rate=0.0, seed=42),
    )
    packet_corr = corr_channel.transmit_symbols([[1, 2, 3, 4], [5, 6, 7, 8]])
    assert packet_corr.corrupted_count == 8
    assert packet_corr.dropped_count == 0
    assert torch.all(packet_corr.received_symbols != packet_corr.transmitted_symbols)
    assert packet_corr.received_symbols.min().item() >= 0
    assert packet_corr.received_symbols.max().item() < 16

    # 100% dropout must set every received symbol to -1 and zero out one-hot vectors
    drop_channel = CommunicationChannel(
        vocabulary=vocab,
        noise_config=ChannelNoiseConfig(corruption_rate=0.0, dropout_rate=1.0, seed=42),
    )
    packet_drop = drop_channel.transmit_symbols([[1, 2, 3, 4]])
    assert packet_drop.dropped_count == 4
    assert torch.all(packet_drop.received_symbols == DROPPED_SYMBOL_ID)
    assert torch.all(packet_drop.message_one_hot == 0.0)


def test_learned_decoder_success_and_invalid_message_error() -> None:
    receiver = ReceiverAgent(vocab_size=16, message_length=4)
    decoder = LearnedMessageDecoder(receiver)

    decoded = decoder.decode([3, 8, 1, 6])
    assert decoded["encoded_message"] == [3, 8, 1, 6]
    assert decoded["formatted_message"] == "[3, 8, 1, 6]"
    assert "threat_display" in decoded and "risk_display" in decoded

    with pytest.raises(MessageDecodingError):
        decoder.decode([3, 8, 99, 6])
