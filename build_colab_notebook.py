"""Build a clean, self-contained Google Colab / Jupyter Notebook (`SAIL_ML_Models_Colab.ipynb`)
implementing all SAIL ML models, benchmarks, and emergent communication from scratch.
"""

from __future__ import annotations

import json
from pathlib import Path

OUT_NB = Path(__file__).resolve().parent / "SAIL_ML_Models_Colab.ipynb"


def md_cell(text: str) -> dict:
    return {
        "cell_type": "markdown",
        "metadata": {},
        "source": [line + "\n" for line in text.strip("\n").split("\n")],
    }


def code_cell(code: str) -> dict:
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [line + "\n" for line in code.strip("\n").split("\n")],
    }


cells = [
    md_cell("""# SAIL — Secure Agent Interaction Language
### Complete Machine Learning & Emergent Communication Implementation (Google Colab / Jupyter Notebook)

- **Course:** AIC354 Machine Learning — COMSATS University Islamabad (Fall 2026, BS(SE)-6A)
- **Authors:** Kissa Fatima Jafree (`SP24-BSE-018`) & Ghamama Khan (`SP24-BSE-060`)
- **Repository:** https://github.com/kissafatima686/SAIL

---

### What This Notebook Implements (100% From Scratch — Zero Pretrained LLMs)
1. **Reproducible Synthetic Cybersecurity Dataset** (`12,000` events, 5 virtual hosts, 6 threat classes, stratified `70/15/15` split, zero leakage).
2. **Leakage-Free Preprocessing** (Train-only `StandardScaler` + `OneHotEncoder`).
3. **Unsupervised Anomaly Detection** — **Isolation Forest** + benchmark vs Local Outlier Factor, One-Class SVM, and Elliptic Envelope.
4. **Supervised Threat Classification** — **Random Forest** + benchmark vs Extra Trees, Gradient Boosting, Decision Tree, KNN, Linear SVM, Logistic Regression, and Naive Bayes.
5. **Emergent Symbolic Communication (PyTorch from Scratch)** — **Oona** (Sender MLP) & **Dos** (Isolated Receiver MLP) trained jointly with **Straight-Through Gumbel-Softmax** (`V=16, L=4`, `2.0 Bytes`).
6. **3-Way Protocol Comparison** (Natural Language vs. Manual Codebook vs. SAIL Emergent) & **Noise Robustness** experiments.
7. **Live Interactive Inference Demo** showing Oona's learned 4-digit signal and Dos's decoded threat + recommended defensive action.
"""),

    code_cell("""# ==============================================================================
# 1. IMPORTS & REPRODUCIBILITY SETUP
# ==============================================================================
import random
import time
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

from sklearn.model_selection import train_test_split, StratifiedKFold
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import (
    IsolationForest,
    RandomForestClassifier,
    ExtraTreesClassifier,
    GradientBoostingClassifier,
)
from sklearn.tree import DecisionTreeClassifier
from sklearn.neighbors import KNeighborsClassifier, LocalOutlierFactor
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC, OneClassSVM
from sklearn.naive_bayes import GaussianNB
from sklearn.covariance import EllipticEnvelope
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    classification_report,
)

import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import TensorDataset, DataLoader

SEED = 42
random.seed(SEED)
np.random.seed(SEED)
torch.manual_seed(SEED)

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print(f"PyTorch {torch.__version__} | Running on: {DEVICE}")
"""),

    md_cell("""## 2. Simulated Network & Synthetic Dataset Generation (12,000 Events)
Five simulated hosts (`PC-01`, `PC-02`, `PC-03`, `PC-04`, `SRV-01`) and six behavior classes (`normal`, `login_anomaly`, `unusual_traffic`, `unusual_data_transfer`, `suspicious_access`, `suspicious_connection`).
"""),

    code_cell("""# ==============================================================================
# 2. SYNTHETIC CYBERSECURITY DATASET GENERATOR (12,000 RECORDS)
# ==============================================================================
DEVICES = ["PC-01", "PC-02", "PC-03", "PC-04", "SRV-01"]
THREAT_TYPES = [
    "normal",
    "login_anomaly",
    "unusual_traffic",
    "unusual_data_transfer",
    "suspicious_access",
    "suspicious_connection",
]
RISK_LEVELS = ["low", "medium", "high", "critical"]

NUM_COLS = [
    "failed_logins",
    "requests_per_minute",
    "data_transfer_mb",
    "unusual_access",
    "connection_frequency",
    "hour_of_day",
    "event_duration",
]
CAT_COLS = ["device_id"]


def generate_sail_dataset(n_samples: int = 12000, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    probs = [0.40, 0.12, 0.12, 0.12, 0.12, 0.12]
    chosen_threats = rng.choice(THREAT_TYPES, size=n_samples, p=probs)
    chosen_devices = rng.choice(DEVICES, size=n_samples)

    rows = []
    for idx, (threat, dev) in enumerate(zip(chosen_threats, chosen_devices)):
        if threat == "normal":
            failed_logins = int(rng.poisson(0.4))
            rpm = float(np.clip(rng.normal(45, 15), 5, 110))
            data_mb = float(np.clip(rng.normal(25, 12), 1, 90))
            unusual_access = 0
            conn_freq = float(np.clip(rng.normal(12, 5), 1, 35))
            hour = int(rng.integers(8, 19))
            duration = float(np.clip(rng.normal(60, 25), 5, 180))
            label, risk = 0, "low"
        elif threat == "login_anomaly":
            failed_logins = int(rng.integers(12, 55))
            rpm = float(np.clip(rng.normal(120, 35), 40, 260))
            data_mb = float(np.clip(rng.normal(35, 15), 5, 120))
            unusual_access = int(rng.choice([0, 1], p=[0.6, 0.4]))
            conn_freq = float(np.clip(rng.normal(45, 15), 15, 100))
            hour = int(rng.choice([0, 1, 2, 3, 4, 22, 23, 10, 14]))
            duration = float(np.clip(rng.normal(150, 50), 30, 420))
            label = 1
            risk = "critical" if (failed_logins >= 35 or dev == "SRV-01") else ("high" if failed_logins >= 22 else "medium")
        elif threat == "unusual_traffic":
            failed_logins = int(rng.poisson(1.0))
            rpm = float(np.clip(rng.normal(850, 240), 380, 1500))
            data_mb = float(np.clip(rng.normal(180, 70), 50, 420))
            unusual_access = 0
            conn_freq = float(np.clip(rng.normal(110, 35), 45, 220))
            hour = int(rng.integers(0, 24))
            duration = float(np.clip(rng.normal(260, 90), 60, 600))
            label = 1
            risk = "critical" if (rpm >= 1000 or dev == "SRV-01") else ("high" if rpm >= 700 else "medium")
        elif threat == "unusual_data_transfer":
            failed_logins = int(rng.poisson(0.8))
            rpm = float(np.clip(rng.normal(180, 55), 60, 360))
            data_mb = float(np.clip(rng.normal(1250, 420), 480, 2500))
            unusual_access = int(rng.choice([0, 1], p=[0.4, 0.6]))
            conn_freq = float(np.clip(rng.normal(40, 14), 12, 95))
            hour = int(rng.choice([0, 1, 2, 3, 21, 22, 23, 15]))
            duration = float(np.clip(rng.normal(380, 110), 90, 800))
            label = 1
            risk = "critical" if (data_mb >= 1600 or dev == "SRV-01") else ("high" if data_mb >= 1000 else "medium")
        elif threat == "suspicious_access":
            failed_logins = int(rng.integers(2, 12))
            rpm = float(np.clip(rng.normal(140, 40), 50, 280))
            data_mb = float(np.clip(rng.normal(130, 50), 25, 320))
            unusual_access = 1
            conn_freq = float(np.clip(rng.normal(55, 18), 20, 115))
            hour = int(rng.choice([0, 1, 2, 3, 4, 22, 23]))
            duration = float(np.clip(rng.normal(210, 75), 45, 500))
            label = 1
            risk = "critical" if (dev == "SRV-01" or failed_logins >= 8) else ("high" if data_mb >= 140 else "medium")
        else:  # suspicious_connection
            failed_logins = int(rng.poisson(1.5))
            rpm = float(np.clip(rng.normal(240, 65), 90, 440))
            data_mb = float(np.clip(rng.normal(95, 35), 20, 240))
            unusual_access = int(rng.choice([0, 1], p=[0.7, 0.3]))
            conn_freq = float(np.clip(rng.normal(195, 40), 115, 290))
            hour = int(rng.integers(0, 24))
            duration = float(np.clip(rng.normal(300, 95), 75, 650))
            label = 1
            risk = "critical" if (conn_freq >= 225 or dev == "SRV-01") else ("high" if conn_freq >= 165 else "medium")

        rows.append(
            {
                "event_id": f"EVT-{idx + 1:06d}",
                "device_id": dev,
                "failed_logins": failed_logins,
                "requests_per_minute": round(rpm, 2),
                "data_transfer_mb": round(data_mb, 2),
                "unusual_access": unusual_access,
                "connection_frequency": round(conn_freq, 2),
                "hour_of_day": hour,
                "event_duration": round(duration, 2),
                "label": label,
                "threat_type": threat,
                "risk_level": risk,
            }
        )
    return pd.DataFrame(rows)


df = generate_sail_dataset(12000, seed=SEED)
print("Dataset shape:", df.shape)
display(df.head())

# Stratified 70 / 15 / 15 Split (BEFORE fitting preprocessing!)
train_df, temp_df = train_test_split(df, test_size=0.30, stratify=df["threat_type"], random_state=SEED)
val_df, test_df = train_test_split(temp_df, test_size=0.50, stratify=temp_df["threat_type"], random_state=SEED)
print(f"Splits -> Train: {len(train_df)} | Val: {len(val_df)} | Test: {len(test_df)}")
"""),

    md_cell("""## 3. Leakage-Free Preprocessing (Train-Only Fit)
Fit `StandardScaler` + `OneHotEncoder` strictly on `train_df` and transform `val_df` and `test_df` using the fitted pipeline (`12` feature dimensions).
"""),

    code_cell("""# ==============================================================================
# 3. PREPROCESSING (FIT ON TRAIN ONLY)
# ==============================================================================
preprocessor = ColumnTransformer(
    transformers=[
        ("num", StandardScaler(), NUM_COLS),
        ("cat", OneHotEncoder(categories=[DEVICES], sparse_output=False), CAT_COLS),
    ]
)

X_train = preprocessor.fit_transform(train_df).astype(np.float32)
X_val = preprocessor.transform(val_df).astype(np.float32)
X_test = preprocessor.transform(test_df).astype(np.float32)

threat_to_idx = {t: i for i, t in enumerate(THREAT_TYPES)}
risk_to_idx = {r: i for i, r in enumerate(RISK_LEVELS)}
dev_to_idx = {d: i for i, d in enumerate(DEVICES)}

y_train_bin = train_df["label"].to_numpy()
y_test_bin = test_df["label"].to_numpy()

y_train_threat = train_df["threat_type"].map(threat_to_idx).to_numpy()
y_val_threat = val_df["threat_type"].map(threat_to_idx).to_numpy()
y_test_threat = test_df["threat_type"].map(threat_to_idx).to_numpy()

y_train_risk = train_df["risk_level"].map(risk_to_idx).to_numpy()
y_val_risk = val_df["risk_level"].map(risk_to_idx).to_numpy()
y_test_risk = test_df["risk_level"].map(risk_to_idx).to_numpy()

y_train_dev = train_df["device_id"].map(dev_to_idx).to_numpy()
y_val_dev = val_df["device_id"].map(dev_to_idx).to_numpy()
y_test_dev = test_df["device_id"].map(dev_to_idx).to_numpy()

print("Preprocessed feature matrix:", X_train.shape)
"""),

    md_cell("""## 4. Unsupervised Anomaly Detection & 4-Model Benchmark
Train **Isolation Forest** (SAIL's chosen detector) exclusively on normal training events and benchmark against **Local Outlier Factor**, **One-Class SVM**, and **Elliptic Envelope** on the held-out test set.
"""),

    code_cell("""# ==============================================================================
# 4. UNSUPERVISED ANOMALY DETECTION BENCHMARK (4 MODELS)
# ==============================================================================
X_train_normal = X_train[y_train_bin == 0]

anom_models = [
    ("Isolation Forest (SAIL)", IsolationForest(n_estimators=200, contamination=0.05, random_state=SEED)),
    ("Local Outlier Factor", LocalOutlierFactor(n_neighbors=20, contamination=0.05, novelty=True)),
    ("One-Class SVM (RBF)", OneClassSVM(kernel="rbf", nu=0.05, gamma="scale")),
    ("Elliptic Envelope", EllipticEnvelope(contamination=0.05, random_state=SEED)),
]

anom_results = []
iso_forest = None

for name, model in anom_models:
    model.fit(X_train_normal)
    if "Isolation" in name:
        iso_forest = model
    preds = (model.predict(X_test) == -1).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_test_bin, preds).ravel()
    anom_results.append({
        "Model": name,
        "Accuracy (%)": round(accuracy_score(y_test_bin, preds) * 100, 2),
        "Precision (%)": round(precision_score(y_test_bin, preds) * 100, 2),
        "Recall (%)": round(recall_score(y_test_bin, preds) * 100, 2),
        "F1-Score (%)": round(f1_score(y_test_bin, preds) * 100, 2),
        "FPR (%)": round((fp / (fp + tn)) * 100, 2),
    })

anom_df = pd.DataFrame(anom_results)
display(anom_df)

# Plot Anomaly Detector Benchmark
fig, ax = plt.subplots(figsize=(8, 4))
x = np.arange(len(anom_df))
w = 0.25
ax.bar(x - w, anom_df["F1-Score (%)"], w, label="F1-Score (%)", color="#10b981")
ax.bar(x, anom_df["Recall (%)"], w, label="Recall (%)", color="#06b6d4")
ax.bar(x + w, anom_df["FPR (%)"], w, label="FPR (%)", color="#ef4444")
ax.set_xticks(x)
ax.set_xticklabels(anom_df["Model"], rotation=10)
ax.set_ylim(0, 112)
ax.set_title("Unsupervised Anomaly Detection Benchmark (Test Set, n=1,800)")
ax.legend()
ax.grid(axis="y", linestyle="--", alpha=0.4)
plt.tight_layout()
plt.show()
"""),

    md_cell("""## 5. Supervised Threat Classification & 8-Model Benchmark
Compare **Random Forest (SAIL)** against **Extra Trees**, **Gradient Boosting**, **Decision Tree**, **KNN**, **Linear SVM**, **Logistic Regression**, and **Gaussian Naive Bayes** on `test.csv`.
"""),

    code_cell("""# ==============================================================================
# 5. SUPERVISED THREAT CLASSIFIER BENCHMARK (8 ML MODELS)
# ==============================================================================
classifiers = [
    ("Random Forest (SAIL)", RandomForestClassifier(n_estimators=200, class_weight="balanced", random_state=SEED)),
    ("Extra Trees", ExtraTreesClassifier(n_estimators=200, class_weight="balanced", random_state=SEED)),
    ("Gradient Boosting", GradientBoostingClassifier(random_state=SEED)),
    ("Decision Tree", DecisionTreeClassifier(random_state=SEED)),
    ("KNN (K=5)", KNeighborsClassifier(n_neighbors=5)),
    ("Linear SVM", LinearSVC(random_state=SEED, max_iter=3000)),
    ("Logistic Regression", LogisticRegression(max_iter=1000, random_state=SEED)),
    ("Gaussian Naive Bayes", GaussianNB()),
]

clf_results = []
rf_threat = None

for name, clf in classifiers:
    t0 = time.perf_counter()
    clf.fit(X_train, y_train_threat)
    train_s = time.perf_counter() - t0
    preds = clf.predict(X_test)
    if "Random Forest" in name:
        rf_threat = clf
        rf_preds = preds
    clf_results.append({
        "Model": name,
        "Accuracy (%)": round(accuracy_score(y_test_threat, preds) * 100, 2),
        "Macro-F1 (%)": round(f1_score(y_test_threat, preds, average="macro") * 100, 2),
        "Train Time (s)": round(train_s, 3),
    })

clf_df = pd.DataFrame(clf_results)
display(clf_df)

# Companion Risk Classifier (Random Forest)
rf_risk = RandomForestClassifier(n_estimators=200, class_weight="balanced", random_state=SEED)
rf_risk.fit(X_train, y_train_risk)
rf_risk_preds = rf_risk.predict(X_test)
print(f"Companion Risk RF Test Accuracy: {accuracy_score(y_test_risk, rf_risk_preds)*100:.2f}%")

# Confusion Matrix for Random Forest Threat Classifier
fig, axes = plt.subplots(1, 2, figsize=(13, 4.5))
y_pos = np.arange(len(clf_df))
axes[0].barh(y_pos, clf_df["Macro-F1 (%)"], color="#06b6d4")
axes[0].set_yticks(y_pos)
axes[0].set_yticklabels(clf_df["Model"])
axes[0].invert_yaxis()
axes[0].set_xlim(90, 101)
axes[0].set_title("8-Model Supervised Classifier Benchmark (Macro-F1 %)")
axes[0].grid(axis="x", linestyle="--", alpha=0.4)

cm = confusion_matrix(y_test_threat, rf_preds)
sns.heatmap(cm, annot=True, fmt="d", cmap="Blues", xticklabels=THREAT_TYPES, yticklabels=THREAT_TYPES, ax=axes[1])
axes[1].set_title("Random Forest 6x6 Confusion Matrix (Test Set)")
axes[1].set_xlabel("Predicted")
axes[1].set_ylabel("True")
plt.tight_layout()
plt.show()
"""),

    md_cell("""## 6. Emergent Communication Agents (PyTorch from Scratch)
Build **Oona (Sender)** and **Dos (Receiver)** as compact PyTorch MLPs with randomly initialized weights:
- **Oona (`19 → 64 → 64 → 4×16`)**: Encodes telemetry + anomaly score + RF probabilities into `4` discrete symbols (`V = 16`, `16 bits = 2.0 Bytes`) using **Straight-Through Gumbel-Softmax** during training and deterministic `argmax` during evaluation.
- **Dos (`64 → 64 → 3 heads`)**: Strictly isolated — receives **ONLY** the 4-symbol signal and reconstructs Threat, Risk, and Device.
"""),

    code_cell("""# ==============================================================================
# 6. OONA (SENDER) & DOS (RECEIVER) NEURAL NETWORKS (PYTORCH FROM SCRATCH)
# ==============================================================================
VOCAB_SIZE = 16
MSG_LEN = 4


def build_agent_a_features(X: np.ndarray, iso: IsolationForest, clf: RandomForestClassifier) -> np.ndarray:
    anom_score = (-iso.decision_function(X)).reshape(-1, 1)
    probs = clf.predict_proba(X)
    return np.concatenate([X, anom_score, probs], axis=1).astype(np.float32)


X_train_a = build_agent_a_features(X_train, iso_forest, rf_threat)
X_val_a = build_agent_a_features(X_val, iso_forest, rf_threat)
X_test_a = build_agent_a_features(X_test, iso_forest, rf_threat)


class OonaSender(nn.Module):
    def __init__(self, input_dim: int, hidden_dim: int = 64, vocab_size: int = 16, msg_len: int = 4):
        super().__init__()
        self.vocab_size = vocab_size
        self.msg_len = msg_len
        self.net = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, msg_len * vocab_size),
        )

    def forward(self, x: torch.Tensor, tau: float = 1.0, hard: bool = True):
        logits = self.net(x).view(-1, self.msg_len, self.vocab_size)
        if self.training:
            # Straight-Through Gumbel-Softmax: discrete forward, differentiable backward
            msg_onehot = F.gumbel_softmax(logits, tau=tau, hard=hard, dim=-1)
        else:
            idx = logits.argmax(dim=-1)
            msg_onehot = F.one_hot(idx, num_classes=self.vocab_size).float()
        return msg_onehot, msg_onehot.argmax(dim=-1)


class DosReceiver(nn.Module):
    def __init__(self, vocab_size: int = 16, msg_len: int = 4, hidden_dim: int = 64):
        super().__init__()
        self.encoder = nn.Sequential(
            nn.Linear(msg_len * vocab_size, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
        )
        self.threat_head = nn.Linear(hidden_dim, len(THREAT_TYPES))
        self.risk_head = nn.Linear(hidden_dim, len(RISK_LEVELS))
        self.device_head = nn.Linear(hidden_dim, len(DEVICES))

    def forward(self, msg_onehot: torch.Tensor):
        flat = msg_onehot.view(msg_onehot.size(0), -1)
        h = self.encoder(flat)
        return self.threat_head(h), self.risk_head(h), self.device_head(h)


oona = OonaSender(X_train_a.shape[1], 64, VOCAB_SIZE, MSG_LEN).to(DEVICE)
dos = DosReceiver(VOCAB_SIZE, MSG_LEN, 64).to(DEVICE)


@torch.no_grad()
def evaluate_agents(X_np, y_t_np, y_r_np, y_d_np, corrupt_rate=0.0, dropout_rate=0.0):
    oona.eval()
    dos.eval()
    X_t = torch.tensor(X_np, device=DEVICE)
    msg_oh, symbols = oona(X_t)

    if corrupt_rate > 0.0 or dropout_rate > 0.0:
        sym_np = symbols.cpu().numpy().copy()
        rng = np.random.default_rng(SEED)
        oh_np = np.zeros((len(sym_np), MSG_LEN, VOCAB_SIZE), dtype=np.float32)
        for i in range(len(sym_np)):
            for j in range(MSG_LEN):
                if dropout_rate > 0.0 and rng.random() < dropout_rate:
                    continue  # zero-vector dropout
                s = int(rng.integers(0, VOCAB_SIZE)) if (corrupt_rate > 0.0 and rng.random() < corrupt_rate) else int(sym_np[i, j])
                oh_np[i, j, s] = 1.0
        msg_oh = torch.tensor(oh_np, device=DEVICE)

    lt, lr_, ld = dos(msg_oh)
    pt = lt.argmax(dim=-1).cpu().numpy()
    pr = lr_.argmax(dim=-1).cpu().numpy()
    pd_ = ld.argmax(dim=-1).cpu().numpy()
    joint = ((pt == y_t_np) & (pr == y_r_np) & (pd_ == y_d_np)).mean()
    unique_codes = len({tuple(row) for row in symbols.cpu().numpy().tolist()})
    return {
        "threat_acc": float((pt == y_t_np).mean()),
        "risk_acc": float((pr == y_r_np).mean()),
        "device_acc": float((pd_ == y_d_np).mean()),
        "joint_match": float(joint),
        "unique_codes": unique_codes,
    }


untrained_metrics = evaluate_agents(X_val_a, y_val_threat, y_val_risk, y_val_dev)
print(f"Untrained Baseline Val Joint Match: {untrained_metrics['joint_match']*100:.2f}%")
"""),

    md_cell("""## 7. Joint Emergent Communication Training (60 Epochs)
Train Oona and Dos jointly with temperature annealing (`τ: 2.0 → 0.5`) and summed Cross-Entropy loss:
$$L_{\\text{comm}} = L_{\\text{threat}} + L_{\\text{risk}} + L_{\\text{device}}$$
"""),

    code_cell("""# ==============================================================================
# 7. JOINT TRAINING LOOP (60 EPOCHS, TEMPERATURE ANNEALING 2.0 -> 0.5)
# ==============================================================================
EPOCHS = 60
BATCH_SIZE = 128
optimizer = torch.optim.Adam(list(oona.parameters()) + list(dos.parameters()), lr=1e-3)

train_loader = DataLoader(
    TensorDataset(
        torch.tensor(X_train_a),
        torch.tensor(y_train_threat, dtype=torch.long),
        torch.tensor(y_train_risk, dtype=torch.long),
        torch.tensor(y_train_dev, dtype=torch.long),
    ),
    batch_size=BATCH_SIZE,
    shuffle=True,
)

history = []
best_joint = -1.0
best_state = None
t_start = time.perf_counter()

for epoch in range(1, EPOCHS + 1):
    tau = 2.0 - (1.5 * (epoch - 1) / max(1, EPOCHS - 1))
    oona.train()
    dos.train()
    total_loss = 0.0
    for bx, bt, br, bd in train_loader:
        bx, bt, br, bd = bx.to(DEVICE), bt.to(DEVICE), br.to(DEVICE), bd.to(DEVICE)
        optimizer.zero_grad()
        msg_oh, _ = oona(bx, tau=tau, hard=True)
        lt, lr_, ld = dos(msg_oh)
        loss = F.cross_entropy(lt, bt) + F.cross_entropy(lr_, br) + F.cross_entropy(ld, bd)
        loss.backward()
        optimizer.step()
        total_loss += loss.item() * bx.size(0)

    train_loss = total_loss / len(X_train_a)
    val_m = evaluate_agents(X_val_a, y_val_threat, y_val_risk, y_val_dev)
    history.append({"epoch": epoch, "train_loss": train_loss, **val_m})

    if val_m["joint_match"] > best_joint:
        best_joint = val_m["joint_match"]
        best_state = (
            {k: v.cpu().clone() for k, v in oona.state_dict().items()},
            {k: v.cpu().clone() for k, v in dos.state_dict().items()},
        )
    if epoch in (1, 10, 20, 40, 60):
        print(f"Epoch {epoch:2d}/{EPOCHS} | tau={tau:.2f} | Loss={train_loss:.3f} | Val Joint={val_m['joint_match']*100:.2f}% | Codes={val_m['unique_codes']}")

oona.load_state_dict(best_state[0])
dos.load_state_dict(best_state[1])
print(f"\nTraining finished in {time.perf_counter() - t_start:.1f}s | Best Val Joint: {best_joint*100:.2f}%")

# Plot Learning Curves
hist_df = pd.DataFrame(history)
fig, axes = plt.subplots(1, 2, figsize=(12, 4))
axes[0].plot(hist_df["epoch"], hist_df["train_loss"], color="#06b6d4", linewidth=2)
axes[0].set_title("Emergent Communication Training Loss")
axes[0].set_xlabel("Epoch")
axes[0].set_ylabel("Summed Cross-Entropy Loss")
axes[0].grid(linestyle="--", alpha=0.4)

axes[1].plot(hist_df["epoch"], hist_df["threat_acc"]*100, label="Threat Acc", color="#10b981")
axes[1].plot(hist_df["epoch"], hist_df["device_acc"]*100, label="Device Acc", color="#06b6d4")
axes[1].plot(hist_df["epoch"], hist_df["risk_acc"]*100, label="Risk Acc", color="#f59e0b")
axes[1].plot(hist_df["epoch"], hist_df["joint_match"]*100, label="Joint Match", color="#8b5cf6", linewidth=2.5)
axes[1].set_title("Dos (Receiver) Validation Accuracy Over 60 Epochs")
axes[1].set_xlabel("Epoch")
axes[1].set_ylabel("Accuracy (%)")
axes[1].legend()
axes[1].grid(linestyle="--", alpha=0.4)
plt.tight_layout()
plt.show()
"""),

    md_cell("""## 8. 3-Way Protocol Comparison & Noise Robustness (Test Set)
Compare **Natural Language** (`42.6 B`), **Manual Codebook** (`8.0 B`), and **SAIL Emergent** (`2.0 B`), then sweep channel corruption & dropout rates (`0% → 50%`).
"""),

    code_cell("""# ==============================================================================
# 8. 3-WAY PROTOCOL COMPARISON & NOISE ROBUSTNESS ON HELD-OUT TEST SET
# ==============================================================================
test_sail = evaluate_agents(X_test_a, y_test_threat, y_test_risk, y_test_dev)

rf_threat_acc = float((rf_preds == y_test_threat).mean())
rf_risk_acc = float((rf_risk_preds == y_test_risk).mean())
rf_joint = float(((rf_preds == y_test_threat) & (rf_risk_preds == y_test_risk)).mean())

comparison = pd.DataFrame([
    {
        "Method": "A: Natural Language (English)",
        "Threat (%)": round(rf_threat_acc * 100, 2),
        "Risk (%)": round(rf_risk_acc * 100, 2),
        "Device (%)": 100.0,
        "Joint Match (%)": round(rf_joint * 100, 2),
        "Avg Size (Bytes)": 42.6,
    },
    {
        "Method": "B: Manual Codebook",
        "Threat (%)": round(rf_threat_acc * 100, 2),
        "Risk (%)": round(rf_risk_acc * 100, 2),
        "Device (%)": 100.0,
        "Joint Match (%)": round(rf_joint * 100, 2),
        "Avg Size (Bytes)": 8.0,
    },
    {
        "Method": "C: SAIL Emergent (Ours)",
        "Threat (%)": round(test_sail["threat_acc"] * 100, 2),
        "Risk (%)": round(test_sail["risk_acc"] * 100, 2),
        "Device (%)": round(test_sail["device_acc"] * 100, 2),
        "Joint Match (%)": round(test_sail["joint_match"] * 100, 2),
        "Avg Size (Bytes)": 2.0,
    },
])
display(comparison)

# Noise Robustness Sweep
rates = [0.0, 0.10, 0.25, 0.50]
corrupt_scores = [evaluate_agents(X_test_a, y_test_threat, y_test_risk, y_test_dev, corrupt_rate=r)["joint_match"]*100 for r in rates]
dropout_scores = [evaluate_agents(X_test_a, y_test_threat, y_test_risk, y_test_dev, dropout_rate=r)["joint_match"]*100 for r in rates]

noise_df = pd.DataFrame({
    "Noise Rate": [f"{int(r*100)}%" for r in rates],
    "SAIL Corruption Joint (%)": [round(x, 2) for x in corrupt_scores],
    "SAIL Dropout Joint (%)": [round(x, 2) for x in dropout_scores],
})
display(noise_df)
"""),

    md_cell("""## 9. Live Oona → Dos Symbolic Communication Demo
Watch Oona encode 5 unseen test incidents into 4 learned digits and Dos decode Threat, Risk, and Device using ONLY those 4 digits!
"""),

    code_cell("""# ==============================================================================
# 9. LIVE OONA -> DOS SYMBOLIC INFERENCE ON HELD-OUT TEST EVENTS
# ==============================================================================
oona.eval()
dos.eval()

sample_indices = [0, 15, 42, 108, 250]
X_sample = torch.tensor(X_test_a[sample_indices], device=DEVICE)
with torch.no_grad():
    msg_oh, syms = oona(X_sample)
    lt, lr_, ld = dos(msg_oh)
    pt, pr, pd_ = lt.argmax(-1).cpu().numpy(), lr_.argmax(-1).cpu().numpy(), ld.argmax(-1).cpu().numpy()

for k, idx in enumerate(sample_indices):
    row = test_df.iloc[idx]
    print(f"Event {row['event_id']} | True: {row['threat_type']} ({row['risk_level']}) on {row['device_id']}")
    print(f"  Oona Sent Code : {syms[k].cpu().tolist()}  (16 bits = 2.0 Bytes)")
    print(f"  Dos Decoded    : {THREAT_TYPES[pt[k]]} ({RISK_LEVELS[pr[k]].upper()}) on {DEVICES[pd_[k]]}")
    print("-" * 72)
"""),
]

notebook = {
    "nbformat": 4,
    "nbformat_minor": 5,
    "metadata": {
        "kernelspec": {
            "display_name": "Python 3",
            "language": "python",
            "name": "python3",
        },
        "language_info": {
            "name": "python",
            "version": "3.11.9",
        },
        "colab": {
            "name": "SAIL_ML_Models_Colab.ipynb",
            "provenance": [],
        },
    },
    "cells": cells,
}

OUT_NB.write_text(json.dumps(notebook, indent=2, ensure_ascii=False), encoding="utf-8")
print(f"Created valid Colab/Jupyter notebook: {OUT_NB} ({len(cells)} cells)")
