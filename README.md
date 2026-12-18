# SAIL — Secure Agent Interaction Language

> **An Emergent Communication-Based Multi-Agent Cybersecurity Defense Research Prototype**

---

## 1. Project Overview

**SAIL (Secure Agent Interaction Language)** is a human-supervised, terminal-based Python machine learning research prototype in which two lightweight PyTorch neural agents (**Agent A — Threat Detector** and **Agent B — Defense Analyst**) collaborate inside a controlled simulated organization network.

Rather than relying on predefined English alert strings or a human-authored codebook, Agent A and Agent B **learn their own discrete 4-symbol communication protocol from scratch** through a joint neural communication game. A separate human-readable monitoring layer decodes Agent B's learned predictions, records every communication and proposed solution in an append-only JSONL audit log, and routes all consequential defensive actions through an **independent human approval gateway**.

> **Scope & Safety Notice:** All hosts (`PC-01`–`PC-04`, `SRV-01`), network events, and defensive actions are **100% synthetic and simulated locally**. No real networks are scanned, no real attack traffic is generated, and no OS/firewall controls are modified. No pretrained LLMs are used anywhere in SAIL.

---

## 2. Research Problem

Multi-agent cybersecurity systems typically communicate via verbose natural-language alerts or rigid hand-engineered schemas. This project investigates a core machine learning research question:

> *Can two randomly initialized neural agents learn a compact, discrete symbolic communication protocol from scratch to coordinate cybersecurity threat detection and defensive recommendations — and how does that emergent protocol compare to natural language and manually designed codebooks in accuracy, message size, noise robustness, and unseen-combination generalization?*

---

## 3. Objectives

1. Build a reproducible simulated organization network (`PC-01`–`PC-04`, `SRV-01`) and synthetic event generator across 6 behavioral categories.
2. Train leak-free anomaly detection (**Isolation Forest**) and threat classification (**Random Forest**) baselines on strictly isolated train/validation/test splits.
3. Implement **Agent A (Sender)** and **Agent B (Receiver)** from scratch in PyTorch with strict information isolation (Agent B never accesses Agent A's raw event features).
4. Train both agents jointly via **Straight-Through Gumbel-Softmax** with temperature annealing so a discrete symbolic protocol (`V=16, L=4`) emerges without any hardcoded symbol dictionary.
5. Implement a human-readable monitoring decoder, an append-only JSONL audit log, a deterministic defensive policy recommender, and an independent human approval gateway.
6. Empirically compare **Natural Language (Method A)**, **Manual Codebook (Method B)**, and **Learned Emergent Communication (Method C)** across accuracy, coordination, efficiency, noise robustness, and unseen-combination generalization.

---

## 4. System Architecture

```text
SIMULATED NETWORK ENVIRONMENT (PC-01..PC-04, SRV-01)
        │
        ▼
NETWORK EVENT GENERATOR (6 synthetic scenarios, fixed seed=42)
        │
        ▼
LEAK-FREE DATA PREPROCESSING (StandardScaler + OneHotEncoder, fit on train.csv only)
        │
        ├──► ANOMALY DETECTION (Isolation Forest, trained on normal train events)
        └──► THREAT CLASSIFICATION (Random Forest, 6 threat classes + risk baseline)
                    │  (5-fold out-of-fold on train.csv; fitted on val/test)
                    ▼
AGENT A — THREAT DETECTOR / SENDER MLP (PyTorch, 19-dim input -> 4 discrete symbols)
        │  Discrete signal [s1, s2, s3, s4] (ST Gumbel-Softmax train / argmax eval)
        ▼
COMMUNICATION CHANNEL (Clean default; configurable corruption & dropout noise)
        │  STRICT ISOLATION BOUNDARY: ONLY symbolic tensor crosses
        ▼
AGENT B — DEFENSE ANALYST / RECEIVER MLP (PyTorch, 3 heads: threat, risk, device)
        │
        ├──► HUMAN DECODER & APPEND-ONLY AUDIT LOGGER (logs/audit_log.jsonl)
        ▼
ACTION RECOMMENDER (Deterministic policy + low-confidence investigation fallback)
        │
        ▼
INDEPENDENT HUMAN APPROVAL GATEWAY (Pending -> Approve / Reject / Request Review)
        │  ONLY explicitly approved consequential actions proceed
        ▼
SIMULATED DEFENSE ENVIRONMENT (Virtual host status updates only)
```

---

## 5. Agent Responsibilities

- **Agent A (`agents/sender.py` — Threat Detector):** Receives 19 structured features (12 preprocessed event features + 1 Isolation Forest anomaly score + 6 Random Forest threat probabilities) and outputs a discrete 4-symbol message from vocabulary `0..15`.
- **Agent B (`agents/receiver.py` — Defense Analyst):** Receives *only* the 4-symbol message from the communication channel (strictly enforced by tensor shape and unit tests) and reconstructs predicted `threat_type`, `risk_level`, and `affected_device` with per-head softmax confidence scores.
- **Human Supervisor (`monitoring/` + `defense/approval_gateway.py`):** Views original telemetry (monitoring layer only), Agent A's encoded symbols, Agent B's learned predictions (explicitly marked as predictions, not ground truth), and proposed solutions. Explicitly approves, rejects, or requests review before any simulated host state changes.

---

## 6. Emergent Communication Explanation

SAIL does **not** use a predefined secret-language dataset or a manually assigned symbol dictionary. Instead:
1. Both `SenderAgent` and `ReceiverAgent` start with random PyTorch weights.
2. During training, Agent A produces logits of shape `(batch, 4, 16)` and applies **Straight-Through (ST) Gumbel-Softmax** (`F.gumbel_softmax(..., tau, hard=True)`). In the forward pass, strictly discrete one-hot symbols are transmitted; in the backward pass, gradients flow smoothly through the differentiable relaxation.
3. Temperature anneals from `tau = 2.0` to `0.5` across epochs (`decay = 0.94`).
4. During validation and testing (`eval()` mode), Agent A switches to exact deterministic `argmax` integer symbols.

### Concrete Examples of Learned Messages (Held-Out `test.csv`)
```text
EVT-010400 | True=(normal, low, SRV-01)               -> Signal=[14, 10, 15, 8] -> AgentB=(normal, low, SRV-01 | conf=1.00)
EVT-006994 | True=(normal, low, SRV-01)               -> Signal=[14, 10, 15, 8] -> AgentB=(normal, low, SRV-01 | conf=1.00)
EVT-004165 | True=(unusual_traffic, critical, SRV-01) -> Signal=[9, 6, 7, 5]    -> AgentB=(unusual_traffic, critical, SRV-01 | conf=0.94)
EVT-005535 | True=(unusual_traffic, high, PC-02)      -> Signal=[9, 6, 0, 5]    -> AgentB=(unusual_traffic, high, PC-02 | conf=0.85)
EVT-002481 | True=(unusual_traffic, high, PC-01)      -> Signal=[9, 10, 14, 5]  -> AgentB=(unusual_traffic, high, PC-01 | conf=0.96)
EVT-002112 | True=(login_anomaly, critical, PC-04)    -> Signal=[4, 1, 2, 12]   -> AgentB=(login_anomaly, critical, PC-04 | conf=0.84)
```
Notice how the agents spontaneously invented consistent positional patterns (e.g., `[9, _, _, 5]` for `unusual_traffic` across hosts) with **Topographic Similarity `TopSim = 0.6812`**.

---

## 7. Dataset Design

- **Total Size:** `12,000` synthetic records (`seed = 42`), **0 cross-split feature duplicates**.
- **Stratified 70 / 15 / 15 Split:** `train.csv` (`8,400`), `validation.csv` (`1,800`), `test.csv` (`1,800`).
- **6 Unified Categories:** `normal` (~40%), `login_anomaly` (~12%), `unusual_traffic` (~12%), `unusual_data_transfer` (~12%), `suspicious_access` (~12%), `suspicious_connection` (~12%).
- **Features (12 after preprocessing):** 7 scaled numerical features (`failed_logins`, `requests_per_minute`, `data_transfer_mb`, `unusual_access`, `connection_frequency`, `hour_of_day`, `event_duration`) + 5 one-hot device indicators (`PC-01`–`PC-04`, `SRV-01`).
- **Risk Labels:** `normal` events are always `low`; suspicious events are assigned `medium`, `high`, or `critical` from normalized scenario intensity + off-hours bonus + host criticality (`SRV-01` > `PC-04` > `PC-01..03`) + small Gaussian boundary jitter (`std = 0.04`).
- **Leakage Prevention:** Splitting occurs before preprocessing; `FeaturePreprocessor` fits strictly on `train.csv`; `event_id` and targets are excluded from model inputs; Agent A receives 5-fold out-of-fold detector predictions on `train.csv`.

---

## 8. Machine Learning Algorithms

1. **Isolation Forest (`detection/anomaly_detector.py`):** 200 trees, `contamination=0.05`, trained strictly on the `3,346` normal training events (`label == 0`).
2. **Random Forest Classifier (`detection/threat_classifier.py`):** 200 trees, `max_depth=16`, `class_weight="balanced_subsample"` for 6-class threat classification (plus a companion 4-class risk-level Random Forest so Methods A & B baselines never leak ground-truth risk).
3. **PyTorch Neural Sender & Receiver (`agents/sender.py`, `agents/receiver.py`):** Small CPU-friendly MLPs initialized from random weights and trained jointly with AdamW.

---

## 9. Model Architecture

- **SenderAgent (Agent A):** `Linear(19, 64) → LayerNorm → ReLU → Dropout(0.1) → Linear(64, 64) → LayerNorm → ReLU → Dropout(0.1) → Linear(64, 4 × 16) → ST Gumbel-Softmax / argmax`.
- **ReceiverAgent (Agent B):** Bias-free symbol projection `Linear(16, 32)` per slot → flatten `(4 × 32 = 128)` → `Linear(128, 64) → LayerNorm → ReLU → Dropout(0.1) → Linear(64, 64) → LayerNorm → ReLU → Dropout(0.1)` → 3 parallel heads: `threat_head (6)`, `risk_head (4)`, `device_head (5)`.

---

## 10. Training Procedure

- **Objective:** `L_communication = L_threat + L_risk + L_device` (separate cross-entropy losses, optional message-length regularization).
- **Optimizer:** `AdamW(lr=1e-3, weight_decay=1e-4)`, batch size `128`, gradient clipping `max_norm=2.0`.
- **Annealing & Early Stopping:** `tau: 2.0 → 0.5` (`decay=0.94`), max `60` epochs, patience `10` on `validation.csv` loss. Best model selected strictly on `validation.csv` (best epoch: `58`, total CPU training time: `197.47s`). `test.csv` is never used during training.

---

## 11. Installation Instructions (Windows PowerShell)

```powershell
cd "d:\kissa\BS content\Semester 6\Machine learning\lab\lab final\SAIL"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
```

---

## 12. Reproducible Execution Commands

```powershell
# 1. Generate synthetic dataset (12,000 records, 70/15/15 split)
.\.venv\Scripts\python.exe -m dataset.generate_data

# 2. Fit & save leak-free train-only preprocessor
.\.venv\Scripts\python.exe -m dataset.preprocessing

# 3. Train & evaluate detection models (Isolation Forest & Random Forest)
.\.venv\Scripts\python.exe -m detection.anomaly_detector
.\.venv\Scripts\python.exe -m detection.threat_classifier
.\.venv\Scripts\python.exe -m detection.evaluate_detection

# 4. Train emergent communication agents (Agent A & Agent B)
.\.venv\Scripts\python.exe -m training.train_agents

# 5. Verify learned protocol on held-out test events
.\.venv\Scripts\python.exe -m agents.agent_manager

# 6. Run full 3-way protocol comparison, noise sweeps & generalization experiments
.\.venv\Scripts\python.exe -m evaluation.experiments

# 7. Launch the 13-option Rich terminal application
.\.venv\Scripts\python.exe main.py

# 8. Run automated unit & integration tests
.\.venv\Scripts\python.exe -m pytest
```

---

## 13. Terminal Usage Guide (`python main.py`)

| Menu Option | Function |
|---:|---|
| **1** | Start simulated organization network & inspect all 5 virtual hosts |
| **2** | Generate live simulated events (or regenerate the full 12k dataset) |
| **3** | Score events with Isolation Forest anomaly detection |
| **4** | Classify events with Random Forest threat classification |
| **5** | Train Agent A & Agent B jointly from scratch |
| **6** | Run live `Event → Agent A (Symbols) → Channel → Agent B → Recommender → Gateway → Audit Log` |
| **7** | Manually decode any 4-symbol sequence via trained Agent B |
| **8** | View communication & proposed-solution logs + full chronological `event_id` timeline |
| **9** | Review all pending/decided defensive recommendations |
| **10** | Approve, reject, or request review on pending simulated actions |
| **11** | Run detection & full 3-way protocol/generalization evaluations |
| **12** | View saved training metrics, untrained vs. trained gains, and protocol comparison |
| **13** | Save simulation state and exit |

---

## 14. Evaluation Methodology

All three communication protocols operate under identical test-time information boundaries (no sender accesses ground-truth labels) on the held-out `test.csv` split (`n = 1,800`):
- **Method A (Natural Language Baseline):** Upstream RF predictions formatted as English alerts (e.g., `"Low-risk normal detected on PC-04."`) decoded by a lightweight TF-IDF + Logistic Regression receiver (no pretrained LLM).
- **Method B (Manual Symbolic Protocol):** Fixed 3-slot human-designed codebook (`T0_R0_D3`, 8 ASCII bytes) decoded by exact lookup.
- **Method C (Learned Emergent Communication — SAIL):** Trained PyTorch Sender & Receiver exchanging 4 discrete symbols over `V=16` (16 bits = `2.0` bytes).

---

## 15. Measured Experimental Results

> All numbers below are **directly measured** from `results/detection_evaluation.json`, `results/training_history.json`, and `results/experiments_report.json`. No results are fabricated.

### 15.1 Threat Detection Performance (`test.csv`, `n = 1,800`)
| Model | Accuracy | Precision | Recall | F1 / Macro-F1 | FPR |
|---|---:|---:|---:|---:|---:|
| **Isolation Forest** (normal-only train) | `98.00%` | `96.78%` | `100.00%` | `98.37%` (F1) | `5.02%` |
| **Random Forest** (6 threat classes) | `99.78%` | `99.85%` (macro) | `99.69%` (macro) | `99.77%` (macro-F1) | — |
| **Random Forest** (4 risk classes baseline) | `91.78%` | — | — | `89.98%` (macro-F1) | — |

### 15.2 Emergent Communication Learning Gain (`validation.csv`, `n = 1,800`)
| Stage | Val Loss | Threat Acc | Risk Acc | Device Acc | Joint Exact Match | Unique Codes |
|---|---:|---:|---:|---:|---:|---:|
| **Untrained Random Weights (Epoch 0)** | `4.9605` | `19.50%` | `20.61%` | `23.89%` | `1.00%` | — |
| **Trained SAIL Agents (Best Epoch 58)** | `0.3142` | `99.67%` | `87.72%` | `100.00%` | **`87.56%`** | `107` |

### 15.3 Three-Way Protocol Comparison (`test.csv`, `n = 1,800`)
| Method | Threat Acc | Risk Acc | Device Acc | Joint Match | Correct Rec Rate | Avg Size | Latency/Msg |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Method A: Natural Language** | `99.78%` | `91.78%` | `100.00%` | `91.67%` | `94.72%` | `42.6 B` | `0.086 ms` |
| **Method B: Manual Codebook** | `99.78%` | `91.78%` | `100.00%` | `91.67%` | `94.72%` | `8.0 B` | `0.0004 ms` |
| **Method C: Learned Emergent (SAIL)** | `99.67%` | `88.78%` | `100.00%` | `88.44%` | `92.94%` | **`2.0 B`** | `0.029 ms` |

- **Compression:** SAIL's learned 4-symbol language is **21.3× more compact than English** and **4.0× more compact than the ASCII manual codebook**, with **TopSim = `0.6812`** (`105` unique messages used on test).
- **Clean-channel trade-off:** On a noiseless channel, Methods A & B achieve ~3.2% higher joint match because they transmit Random Forest's risk prediction losslessly, whereas Agent A & B compress continuous features through a 16-bit discrete bottleneck.

### 15.4 Noise Robustness (Emergent SAIL vs. Manual Codebook on `test.csv`)
| Noise Type & Rate | SAIL Joint Match | Manual Joint Match | SAIL Correct Rec Rate | Manual Correct Rec Rate |
|---|---:|---:|---:|---:|
| **Corruption 10%** | **`77.78%`** | `67.50%` | **`88.67%`** | `84.33%` |
| **Corruption 25%** | **`60.94%`** | `37.94%` | **`79.89%`** | `69.78%` |
| **Corruption 50%** | **`31.78%`** | `11.28%` | **`61.50%`** | `47.39%` |
| **Dropout 10%** | **`82.89%`** | `75.56%` | **`91.56%`** | `84.06%` |
| **Dropout 25%** | **`72.11%`** | `53.61%` | **`87.56%`** | `70.22%` |
| **Dropout 50%** | **`48.06%`** | `30.72%` | **`76.94%`** | `55.06%` |

**Key Research Finding:** Even though SAIL was trained with **0% channel noise**, its emergent 4-symbol protocol spontaneously learned distributed redundancy across slots — outperforming the rigid 3-slot manual codebook by **+23.0% at 25% corruption** and **+18.5% at 25% dropout**.

### 15.5 Unseen-Combination Generalization (6 Holdout `(threat, risk, device)` Tuples)
| Evaluation Split | Samples | Threat Acc | Risk Acc | Device Acc | Joint Exact Match | Correct Rec Rate |
|---|---:|---:|---:|---:|---:|---:|
| **Seen Test Combos** | `1,715` | `99.83%` | `83.73%` | `100.00%` | `83.62%` | `90.50%` |
| **Unseen Holdout Combos (Zero-Shot)** | `85` | **`97.65%`** | `0.00%` | **`89.41%`** | `0.00%` | `51.76%` |

**Key Research Finding:** The agents generalized compositionally on **Threat (`97.65%`)** and **Device (`89.41%`)** for never-before-seen combinations, but memorized **Risk** jointly with `(threat, device)` (`0.00%` zero-shot risk accuracy). This aligns with established emergent communication literature showing vanilla Gumbel-Softmax agents disentangle high-salience discrete factors more readily than boundary-sensitive severity levels.

### 15.6 Message-Length Ablation (`Vocab = 16`, 25 Epochs)
| Message Length | Payload Size | Threat Acc | Risk Acc | Device Acc | Joint Match | TopSim |
|---:|---:|---:|---:|---:|---:|---:|
| `L = 2` | `1.0 B` | `99.78%` | `65.44%` | `42.00%` | `32.67%` | `0.5847` |
| `L = 3` | `1.5 B` | `99.78%` | `78.44%` | `99.78%` | `78.06%` | `0.6327` |
| `L = 4` | `2.0 B` | `99.78%` | `78.78%` | `100.00%` | `78.67%` | `0.6597` |

### 15.7 Generated Figures (`SAIL/results/`)
- `results/anomaly_confusion_matrix.png` & `results/anomaly_score_distribution.png`
- `results/threat_confusion_matrix.png`
- `results/training_curves.png`
- `results/protocol_comparison.png`
- `results/noise_robustness.png`
- `results/generalization_seen_vs_unseen.png`
- `results/message_length_ablation.png`

---

## 16. Limitations

1. **Synthetic Data Only:** Generated from documented statistical distributions rather than real enterprise packet captures (e.g., CIC-IDS2017 or UNSW-NB15); real-world traffic has higher non-stationarity and adversarial evasion.
2. **Partial Compositionality:** As shown in Section 15.5, vanilla ST Gumbel-Softmax agents generalized threat and device zero-shot but memorized risk combinations.
3. **Single Sender–Receiver Pair:** Only two agents communicate in a one-way signaling game (no multi-turn dialogue or multi-sender consensus yet).
4. **Simulated Defense Only:** Actions modify virtual host states in `NetworkSimulator` and are not intended for production SOC deployment.

---

## 17. Future Improvements

- **Noise-Aware & Compositional Training:** Add channel noise during training and iterated learning / periodic receiver resets to encourage full zero-shot risk generalization.
- **Multi-Turn Negotiation:** Extend Agent A and Agent B to two-way message exchanges when confidence is low.
- **Benchmark Dataset Evaluation:** Evaluate the same emergent communication pipeline on anonymized public IDS benchmarks (e.g., UNSW-NB15).
- **Optional Web Dashboard (v2):** Wrap the existing modular backend in a read-only visualization dashboard while keeping the approval gateway independent.
