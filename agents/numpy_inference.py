"""Zero-PyTorch pure-NumPy inference engine for trained SAIL .pt checkpoints.

Reads the exact float32 weights directly from `models/sender.pt` and
`models/receiver.pt` (PyTorch's standard ZIP + pickle format) without importing
`torch`, so inference runs in < 1 ms on Windows even when Smart App Control
blocks `torch.dll`.

Mathematically identical to `SenderAgent.eval()` and `ReceiverAgent.eval()`.
"""

from __future__ import annotations

# === SAIL MODULE GUIDE ===
# Purpose: Pure-NumPy inference engine reading trained weights directly from sender.pt and receiver.pt with zero torch DLL dependency on Windows.
# Key Libraries Used:
#   - collections: collections (stdlib) — counting threat classes, actions, and log statistics
#   - pathlib: pathlib (stdlib) — cross-platform file and directory path handling
#   - pickle: pickle (stdlib) — parsing checkpoint metadata inside .pt archives
#   - zipfile: zipfile (stdlib) — reading trained float32 tensor weights directly from PyTorch .pt archives
#   - numpy: NumPy — fast numerical arrays, synthetic distributions, and pure-NumPy inference
# =========================


from collections import OrderedDict
import io
from pathlib import Path
import pickle
from typing import Any, Dict, List, Sequence, Tuple
import zipfile

import numpy as np

from config import (
    DEFAULT_COMM_CONFIG,
    IDX_TO_DEVICE,
    IDX_TO_RISK,
    IDX_TO_THREAT,
    MODELS_DIR,
    RISK_DISPLAY_NAMES,
    THREAT_DISPLAY_NAMES,
)

DEFAULT_SENDER_PT = MODELS_DIR / "sender.pt"
DEFAULT_RECEIVER_PT = MODELS_DIR / "receiver.pt"


def _load_torch_zip_checkpoint(path: Path) -> Dict[str, Any]:
    """Load a `torch.save()` ZIP checkpoint into pure NumPy arrays without importing torch."""
    if not path.is_file():
        raise FileNotFoundError(f"Checkpoint not found: {path}")

    with zipfile.ZipFile(path, "r") as zf:
        names = zf.namelist()
        pkl_name = next((n for n in names if n.endswith("data.pkl")), None)
        if pkl_name is None:
            raise ValueError(f"Unsupported checkpoint archive format: {path}")
        prefix = pkl_name[: -len("data.pkl")]

        storage_cache: Dict[str, np.ndarray] = {}

        def _read_storage(storage_key: str, dtype: np.dtype) -> np.ndarray:
            if storage_key not in storage_cache:
                raw = zf.read(f"{prefix}data/{storage_key}")
                storage_cache[storage_key] = np.frombuffer(raw, dtype=dtype).copy()
            return storage_cache[storage_key]

        def _rebuild_tensor_v2(
            storage: np.ndarray,
            storage_offset: int,
            size: Tuple[int, ...],
            stride: Tuple[int, ...],  # noqa: ARG001
            requires_grad: bool,      # noqa: ARG001
            backward_hooks: Any,      # noqa: ARG001
        ) -> np.ndarray:
            numel = int(np.prod(size)) if len(size) > 0 else 1
            arr = storage[storage_offset : storage_offset + numel]
            return arr.reshape(size).copy()

        dtype_map = {
            "FloatStorage": np.float32,
            "DoubleStorage": np.float64,
            "HalfStorage": np.float16,
            "LongStorage": np.int64,
            "IntStorage": np.int32,
            "ShortStorage": np.int16,
            "ByteStorage": np.uint8,
            "BoolStorage": np.bool_,
        }

        class _TorchUnpickler(pickle.Unpickler):
            def find_class(self, module: str, name: str) -> Any:
                if module == "collections" and name == "OrderedDict":
                    return OrderedDict
                if module == "torch._utils" and name == "_rebuild_tensor_v2":
                    return _rebuild_tensor_v2
                if module == "torch" and name in dtype_map:
                    return dtype_map[name]
                raise pickle.UnpicklingError(f"Disallowed global: {module}.{name}")

            def persistent_load(self, saved_id: Any) -> Any:
                # PyTorch format: ('storage', storage_type, key, location, numel)
                if isinstance(saved_id, tuple) and len(saved_id) >= 3 and saved_id[0] == "storage":
                    storage_dtype = saved_id[1]
                    storage_key = str(saved_id[2])
                    return _read_storage(storage_key, np.dtype(storage_dtype))
                raise pickle.UnpicklingError(f"Unknown persistent id: {saved_id}")

        raw_pkl = zf.read(pkl_name)
        return _TorchUnpickler(io.BytesIO(raw_pkl)).load()


def _linear(x: np.ndarray, weight: np.ndarray, bias: np.ndarray | None = None) -> np.ndarray:
    out = x @ weight.T
    if bias is not None:
        out = out + bias
    return out


def _layer_norm(x: np.ndarray, weight: np.ndarray, bias: np.ndarray, eps: float = 1e-5) -> np.ndarray:
    mean = x.mean(axis=-1, keepdims=True)
    var = x.var(axis=-1, keepdims=True)
    return ((x - mean) / np.sqrt(var + eps)) * weight + bias


def _relu(x: np.ndarray) -> np.ndarray:
    return np.maximum(x, 0.0)


def _softmax(logits: np.ndarray) -> np.ndarray:
    shifted = logits - np.max(logits, axis=-1, keepdims=True)
    exps = np.exp(shifted)
    return exps / np.sum(exps, axis=-1, keepdims=True)


class NumpySenderAgent:
    """Pure-NumPy inference replica of trained SenderAgent (Agent A)."""

    def __init__(self, config: Dict[str, Any], state_dict: Dict[str, np.ndarray]) -> None:
        self.input_dim = int(config["input_dim"])
        self.vocab_size = int(config["vocab_size"])
        self.message_length = int(config["message_length"])
        self.model_version = str(config.get("model_version", DEFAULT_COMM_CONFIG.model_version))
        self.w = state_dict

    @classmethod
    def load_checkpoint(cls, path: Path = DEFAULT_SENDER_PT) -> "NumpySenderAgent":
        payload = _load_torch_zip_checkpoint(path)
        return cls(payload["config"], payload["state_dict"])

    def encode_to_symbols(self, x: np.ndarray) -> List[List[int]]:
        arr = np.asarray(x, dtype=np.float32)
        if arr.ndim == 1:
            arr = arr.reshape(1, -1)
        h = _linear(arr, self.w["encoder.0.weight"], self.w["encoder.0.bias"])
        h = _layer_norm(h, self.w["encoder.1.weight"], self.w["encoder.1.bias"])
        h = _relu(h)
        h = _linear(h, self.w["encoder.4.weight"], self.w["encoder.4.bias"])
        h = _layer_norm(h, self.w["encoder.5.weight"], self.w["encoder.5.bias"])
        h = _relu(h)
        logits = _linear(h, self.w["message_head.weight"], self.w["message_head.bias"])
        logits = logits.reshape(-1, self.message_length, self.vocab_size)
        return np.argmax(logits, axis=-1).astype(int).tolist()


class NumpyReceiverAgent:
    """Pure-NumPy inference replica of trained ReceiverAgent (Agent B)."""

    def __init__(self, config: Dict[str, Any], state_dict: Dict[str, np.ndarray]) -> None:
        self.vocab_size = int(config["vocab_size"])
        self.message_length = int(config["message_length"])
        self.model_version = str(config.get("model_version", DEFAULT_COMM_CONFIG.model_version))
        self.w = state_dict

    @classmethod
    def load_checkpoint(cls, path: Path = DEFAULT_RECEIVER_PT) -> "NumpyReceiverAgent":
        payload = _load_torch_zip_checkpoint(path)
        return cls(payload["config"], payload["state_dict"])

    def decode_symbols(self, symbols: Sequence[int]) -> Dict[str, Any]:
        if len(symbols) != self.message_length:
            raise ValueError(
                f"Expected {self.message_length} symbols, got {len(symbols)}."
            )
        one_hot = np.zeros((1, self.message_length, self.vocab_size), dtype=np.float32)
        for pos, sym in enumerate(symbols):
            sym_int = int(sym)
            if sym_int < -1 or sym_int >= self.vocab_size:
                raise ValueError(
                    f"Symbol {sym_int} at slot {pos} out of valid range [-1, {self.vocab_size - 1}]."
                )
            if sym_int >= 0:
                one_hot[0, pos, sym_int] = 1.0

        # symbol_embedding has shape (embedding_dim, vocab_size)
        emb = one_hot @ self.w["symbol_embedding.weight"].T  # (1, L, E)
        flat = emb.reshape(1, -1)

        h = _linear(flat, self.w["decoder_trunk.0.weight"], self.w["decoder_trunk.0.bias"])
        h = _layer_norm(h, self.w["decoder_trunk.1.weight"], self.w["decoder_trunk.1.bias"])
        h = _relu(h)
        h = _linear(h, self.w["decoder_trunk.4.weight"], self.w["decoder_trunk.4.bias"])
        h = _layer_norm(h, self.w["decoder_trunk.5.weight"], self.w["decoder_trunk.5.bias"])
        h = _relu(h)

        t_probs = _softmax(_linear(h, self.w["threat_head.weight"], self.w["threat_head.bias"]))[0]
        r_probs = _softmax(_linear(h, self.w["risk_head.weight"], self.w["risk_head.bias"]))[0]
        d_probs = _softmax(_linear(h, self.w["device_head.weight"], self.w["device_head.bias"]))[0]

        t_idx = int(np.argmax(t_probs))
        r_idx = int(np.argmax(r_probs))
        d_idx = int(np.argmax(d_probs))

        t_conf = float(t_probs[t_idx])
        r_conf = float(r_probs[r_idx])
        d_conf = float(d_probs[d_idx])
        overall_conf = float((t_conf + r_conf + d_conf) / 3.0)

        formatted = "[" + ", ".join("_" if int(s) == -1 else str(int(s)) for s in symbols) + "]"
        pred_threat = IDX_TO_THREAT[t_idx]
        pred_risk = IDX_TO_RISK[r_idx]
        pred_device = IDX_TO_DEVICE[d_idx]

        return {
            "predicted_threat": pred_threat,
            "threat_idx": t_idx,
            "threat_display": THREAT_DISPLAY_NAMES[pred_threat],
            "threat_confidence": round(t_conf, 4),
            "predicted_risk": pred_risk,
            "risk_idx": r_idx,
            "risk_display": RISK_DISPLAY_NAMES[pred_risk],
            "risk_confidence": round(r_conf, 4),
            "predicted_device": pred_device,
            "device_idx": d_idx,
            "device_confidence": round(d_conf, 4),
            "overall_confidence": round(overall_conf, 4),
            "min_confidence": round(min(t_conf, r_conf, d_conf), 4),
            "encoded_message": [int(s) for s in symbols],
            "formatted_message": formatted,
            "model_version": self.model_version,
        }
