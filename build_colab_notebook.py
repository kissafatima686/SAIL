"""Build a clean, self-contained, thoroughly line-by-line commented Google Colab /
Jupyter Notebook (`SAIL_ML_Models_Colab.ipynb`) implementing all SAIL ML models,
benchmarks, and emergent communication from scratch.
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
### Complete Machine Learning & Emergent Communication Implementation (Line-by-Line Commented)

- **Course:** AIC354 Machine Learning — COMSATS University Islamabad (Fall 2026, BS(SE)-6A)
- **Authors:** Kissa Fatima Jafree (`SP24-BSE-018`) & Ghamama Khan (`SP24-BSE-060`)
- **Repository:** https://github.com/kissafatima686/SAIL
"""),

    code_cell("""# ==============================================================================
# 1. IMPORTS & REPRODUCIBILITY SETUP
# ==============================================================================
import random                               # Python built-in random generator (for reproducibility)
import time                                 # Measures training and inference execution time
import numpy as np                          # Numerical arrays, distributions, and math operations
import pandas as pd                         # DataFrames for tabular cybersecurity dataset handling
import matplotlib.pyplot as plt             # Plotting library for research charts and curves
import seaborn as sns                       # Statistical plotting library (used for Confusion Matrix heatmap)

# Scikit-learn data splitting and preprocessing tools
from sklearn.model_selection import train_test_split   # Splits data into Train / Validation / Test sets
from sklearn.preprocessing import StandardScaler       # Standardizes numerical features (mean=0, std=1)
from sklearn.preprocessing import OneHotEncoder        # Converts categorical device_id into binary columns
from sklearn.compose import ColumnTransformer          # Applies different transforms to numeric vs categorical cols

# Scikit-learn classical ML models (for SAIL & 12-model comparison benchmarks)
from sklearn.ensemble import (
    IsolationForest,                        # Unsupervised anomaly detector (SAIL's chosen detector)
    RandomForestClassifier,                 # Supervised 200-tree classifier (SAIL's chosen classifier)
    ExtraTreesClassifier,                   # Randomized tree ensemble (benchmark comparison)
    GradientBoostingClassifier,             # Boosted decision trees (benchmark comparison)
)
from sklearn.tree import DecisionTreeClassifier        # Single decision tree (benchmark comparison)
from sklearn.neighbors import KNeighborsClassifier     # Distance-based K-NN classifier (benchmark comparison)
from sklearn.neighbors import LocalOutlierFactor       # Density-based anomaly detector (benchmark comparison)
from sklearn.linear_model import LogisticRegression    # Linear multi-class classifier (benchmark comparison)
from sklearn.svm import LinearSVC, OneClassSVM         # Support Vector Machines for classification & anomaly detection
from sklearn.naive_bayes import GaussianNB             # Probabilistic Naive Bayes classifier (benchmark comparison)
from sklearn.covariance import EllipticEnvelope        # Gaussian-distribution anomaly detector (benchmark comparison)

# Scikit-learn evaluation metrics
from sklearn.metrics import (
    accuracy_score,                         # Overall fraction of correct predictions
    precision_score,                        # Fraction of predicted positives that are truly positive
    recall_score,                           # Fraction of actual positives that were detected
    f1_score,                               # Harmonic mean of Precision and Recall
    confusion_matrix,                       # Matrix of True vs Predicted class counts
)

# PyTorch deep learning imports (used to build Oona & Dos from scratch — NO pretrained LLMs)
import torch                                # Core PyTorch tensor and autograd library
import torch.nn as nn                       # Neural network layers (Linear, ReLU, Sequential, Module)
import torch.nn.functional as F             # Functional ops (gumbel_softmax, one_hot, cross_entropy)
from torch.utils.data import TensorDataset, DataLoader  # Mini-batch dataset iteration for training

# Fix random seeds across Python, NumPy, and PyTorch so results are 100% reproducible
SEED = 42                                   # Fixed starting seed for all random operations
random.seed(SEED)                           # Seed Python's random module
np.random.seed(SEED)                        # Seed NumPy's random generator
torch.manual_seed(SEED)                     # Seed PyTorch's weight initialization and Gumbel noise

# Automatically use GPU if available on Google Colab, otherwise run cleanly on CPU
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print(f"PyTorch {torch.__version__} | Running on: {DEVICE}")  # Confirm runtime environment
"""),

    md_cell("""## 2. Simulated Network & Synthetic Dataset Generation (12,000 Events)
Generates 12,000 realistic synthetic events across 5 virtual hosts (`PC-01..PC-04`, `SRV-01`) and 6 threat categories, then performs a stratified `70/15/15` split **before** preprocessing.
"""),

    code_cell("""# ==============================================================================
# 2. SYNTHETIC CYBERSECURITY DATASET GENERATOR (12,000 RECORDS)
# ==============================================================================
# Five simulated organizational hosts (no real network devices are ever touched)
DEVICES = ["PC-01", "PC-02", "PC-03", "PC-04", "SRV-01"]

# Six simulated network activity classes (1 normal + 5 suspicious threat categories)
THREAT_TYPES = [
    "normal",
    "login_anomaly",
    "unusual_traffic",
    "unusual_data_transfer",
    "suspicious_access",
    "suspicious_connection",
]

# Four risk severity levels assigned according to scenario rules
RISK_LEVELS = ["low", "medium", "high", "critical"]

# Seven numerical telemetry feature columns
NUM_COLS = [
    "failed_logins",                        # Count of failed authentication attempts
    "requests_per_minute",                  # Network request rate per minute
    "data_transfer_mb",                     # Volume of data transferred in Megabytes
    "unusual_access",                       # Binary flag: 1 if restricted resource accessed, else 0
    "connection_frequency",                 # Outbound/inbound connection rate
    "hour_of_day",                          # Hour of day (0-23) when event occurred
    "event_duration",                       # Duration of the event in seconds
]
CAT_COLS = ["device_id"]                    # Single categorical feature column (encoded via OneHotEncoder)


def generate_sail_dataset(n_samples: int = 12000, seed: int = 42) -> pd.DataFrame:
    \"\"\"Generate a reproducible synthetic cybersecurity dataset using documented scenario distributions.\"\"\"
    rng = np.random.default_rng(seed)       # Create seeded NumPy random generator for reproducibility
    probs = [0.40, 0.12, 0.12, 0.12, 0.12, 0.12]  # 40% normal events, 12% each for the 5 threat classes
    chosen_threats = rng.choice(THREAT_TYPES, size=n_samples, p=probs)  # Sample threat class for every row
    chosen_devices = rng.choice(DEVICES, size=n_samples)                # Sample virtual host for every row

    rows = []                               # List to collect all generated event dictionaries
    for idx, (threat, dev) in enumerate(zip(chosen_threats, chosen_devices)):
        if threat == "normal":
            # Healthy baseline office traffic during business hours (8 AM - 6 PM)
            failed_logins = int(rng.poisson(0.4))                       # Very few failed logins (0-2)
            rpm = float(np.clip(rng.normal(45, 15), 5, 110))            # Moderate request rate (~45/min)
            data_mb = float(np.clip(rng.normal(25, 12), 1, 90))         # Small normal file transfers (~25 MB)
            unusual_access = 0                                          # No unauthorized resource access
            conn_freq = float(np.clip(rng.normal(12, 5), 1, 35))        # Low connection count (~12)
            hour = int(rng.integers(8, 19))                             # Normal daytime working hours
            duration = float(np.clip(rng.normal(60, 25), 5, 180))       # Short routine session duration
            label, risk = 0, "low"                                      # Binary label=0 (normal), risk=low
        elif threat == "login_anomaly":
            # Repeated failed login / brute-force behavior
            failed_logins = int(rng.integers(12, 55))                   # High failed login count (12-54)
            rpm = float(np.clip(rng.normal(120, 35), 40, 260))          # Elevated auth request rate
            data_mb = float(np.clip(rng.normal(35, 15), 5, 120))        # Normal data transfer volume
            unusual_access = int(rng.choice([0, 1], p=[0.6, 0.4]))      # Occasional restricted access attempt
            conn_freq = float(np.clip(rng.normal(45, 15), 15, 100))     # Moderate connection frequency
            hour = int(rng.choice([0, 1, 2, 3, 4, 22, 23, 10, 14]))     # Frequently occurs off-hours
            duration = float(np.clip(rng.normal(150, 50), 30, 420))     # Sustained login attempts
            label = 1                                                   # Binary label=1 (suspicious)
            # Assign risk based on severity of failed logins or whether critical server SRV-01 is targeted
            risk = "critical" if (failed_logins >= 35 or dev == "SRV-01") else ("high" if failed_logins >= 22 else "medium")
        elif threat == "unusual_traffic":
            # High-volume traffic spike / flood pattern
            failed_logins = int(rng.poisson(1.0))                       # Low failed logins
            rpm = float(np.clip(rng.normal(850, 240), 380, 1500))       # Massive requests/min spike
            data_mb = float(np.clip(rng.normal(180, 70), 50, 420))      # Elevated bandwidth usage
            unusual_access = 0                                          # Standard resource target
            conn_freq = float(np.clip(rng.normal(110, 35), 45, 220))    # High concurrent connections
            hour = int(rng.integers(0, 24))                             # Can occur at any hour
            duration = float(np.clip(rng.normal(260, 90), 60, 600))     # Prolonged flood duration
            label = 1                                                   # Suspicious event
            risk = "critical" if (rpm >= 1000 or dev == "SRV-01") else ("high" if rpm >= 700 else "medium")
        elif threat == "unusual_data_transfer":
            # Large unexpected outbound data transfer / exfiltration pattern
            failed_logins = int(rng.poisson(0.8))                       # Low failed logins
            rpm = float(np.clip(rng.normal(180, 55), 60, 360))          # Moderate request rate
            data_mb = float(np.clip(rng.normal(1250, 420), 480, 2500))  # Huge data transfer (480-2500 MB)
            unusual_access = int(rng.choice([0, 1], p=[0.4, 0.6]))      # Often paired with sensitive access
            conn_freq = float(np.clip(rng.normal(40, 14), 12, 95))      # Moderate connections
            hour = int(rng.choice([0, 1, 2, 3, 21, 22, 23, 15]))        # Frequently late at night
            duration = float(np.clip(rng.normal(380, 110), 90, 800))    # Long transfer duration
            label = 1                                                   # Suspicious event
            risk = "critical" if (data_mb >= 1600 or dev == "SRV-01") else ("high" if data_mb >= 1000 else "medium")
        elif threat == "suspicious_access":
            # Off-hours access to restricted internal resources
            failed_logins = int(rng.integers(2, 12))                    # Several failed auth attempts
            rpm = float(np.clip(rng.normal(140, 40), 50, 280))          # Moderate request rate
            data_mb = float(np.clip(rng.normal(130, 50), 25, 320))      # Moderate data volume
            unusual_access = 1                                          # Always flagged as unusual access
            conn_freq = float(np.clip(rng.normal(55, 18), 20, 115))     # Moderate connection frequency
            hour = int(rng.choice([0, 1, 2, 3, 4, 22, 23]))             # Strictly off-hours
            duration = float(np.clip(rng.normal(210, 75), 45, 500))     # Extended session
            label = 1                                                   # Suspicious event
            risk = "critical" if (dev == "SRV-01" or failed_logins >= 8) else ("high" if data_mb >= 140 else "medium")
        else:  # suspicious_connection
            # Rapid lateral/outbound socket connection burst
            failed_logins = int(rng.poisson(1.5))                       # Low failed logins
            rpm = float(np.clip(rng.normal(240, 65), 90, 440))          # Elevated request rate
            data_mb = float(np.clip(rng.normal(95, 35), 20, 240))       # Moderate data volume
            unusual_access = int(rng.choice([0, 1], p=[0.7, 0.3]))      # Occasional unusual access
            conn_freq = float(np.clip(rng.normal(195, 40), 115, 290))   # Very high connection frequency
            hour = int(rng.integers(0, 24))                             # Any hour of day
            duration = float(np.clip(rng.normal(300, 95), 75, 650))     # Sustained connection pattern
            label = 1                                                   # Suspicious event
            risk = "critical" if (conn_freq >= 225 or dev == "SRV-01") else ("high" if conn_freq >= 165 else "medium")

        # Append one complete event record to the dataset list
        rows.append(
            {
                "event_id": f"EVT-{idx + 1:06d}",                       # Unique identifier (excluded from ML inputs)
                "device_id": dev,                                       # Simulated host name
                "failed_logins": failed_logins,                         # Numeric feature 1
                "requests_per_minute": round(rpm, 2),                   # Numeric feature 2
                "data_transfer_mb": round(data_mb, 2),                  # Numeric feature 3
                "unusual_access": unusual_access,                       # Numeric feature 4
                "connection_frequency": round(conn_freq, 2),            # Numeric feature 5
                "hour_of_day": hour,                                    # Numeric feature 6
                "event_duration": round(duration, 2),                   # Numeric feature 7
                "label": label,                                         # Binary target: 0=Normal, 1=Suspicious
                "threat_type": threat,                                  # 6-class threat target
                "risk_level": risk,                                     # 4-class risk target
            }
        )
    return pd.DataFrame(rows)                                           # Return full dataset as a Pandas DataFrame


df = generate_sail_dataset(12000, seed=SEED)                            # Generate 12,000 synthetic events
print("Dataset shape:", df.shape)                                       # Print (12000, 12)
display(df.head())                                                      # Preview first 5 rows

# Split 70% Train (8,400) and 30% Temp (3,600) with stratification to keep class ratios identical
train_df, temp_df = train_test_split(df, test_size=0.30, stratify=df["threat_type"], random_state=SEED)
# Split 30% Temp equally into 15% Validation (1,800) and 15% Test (1,800)
val_df, test_df = train_test_split(temp_df, test_size=0.50, stratify=temp_df["threat_type"], random_state=SEED)
print(f"Splits -> Train: {len(train_df)} | Val: {len(val_df)} | Test: {len(test_df)}")
"""),

    md_cell("""## 3. Leakage-Free Preprocessing (Train-Only Fit)
Standardizes the 7 numerical columns and one-hot encodes `device_id` (`5` hosts) into a **12-dimensional** feature vector. Fitted strictly on `train_df` to prevent any test-set data leakage.
"""),

    code_cell("""# ==============================================================================
# 3. PREPROCESSING (FIT ON TRAIN ONLY TO PREVENT DATA LEAKAGE)
# ==============================================================================
# Build a ColumnTransformer combining StandardScaler (7 numeric) + OneHotEncoder (5 devices)
preprocessor = ColumnTransformer(
    transformers=[
        ("num", StandardScaler(), NUM_COLS),                            # Z-score normalization on numeric cols
        ("cat", OneHotEncoder(categories=[DEVICES], sparse_output=False), CAT_COLS),  # 5 binary host cols
    ]
)

X_train = preprocessor.fit_transform(train_df).astype(np.float32)       # FIT & transform on training set ONLY
X_val = preprocessor.transform(val_df).astype(np.float32)               # Transform validation using train statistics
X_test = preprocessor.transform(test_df).astype(np.float32)             # Transform test using train statistics

# Create integer lookup dictionaries for target labels
threat_to_idx = {t: i for i, t in enumerate(THREAT_TYPES)}              # Map 6 threat strings -> 0..5
risk_to_idx = {r: i for i, r in enumerate(RISK_LEVELS)}                 # Map 4 risk strings -> 0..3
dev_to_idx = {d: i for i, d in enumerate(DEVICES)}                      # Map 5 device strings -> 0..4

# Extract binary anomaly labels (0 = Normal, 1 = Suspicious)
y_train_bin = train_df["label"].to_numpy()
y_test_bin = test_df["label"].to_numpy()

# Extract 6-class threat targets for train, val, and test splits
y_train_threat = train_df["threat_type"].map(threat_to_idx).to_numpy()
y_val_threat = val_df["threat_type"].map(threat_to_idx).to_numpy()
y_test_threat = test_df["threat_type"].map(threat_to_idx).to_numpy()

# Extract 4-class risk targets for train, val, and test splits
y_train_risk = train_df["risk_level"].map(risk_to_idx).to_numpy()
y_val_risk = val_df["risk_level"].map(risk_to_idx).to_numpy()
y_test_risk = test_df["risk_level"].map(risk_to_idx).to_numpy()

# Extract 5-class affected device targets for train, val, and test splits
y_train_dev = train_df["device_id"].map(dev_to_idx).to_numpy()
y_val_dev = val_df["device_id"].map(dev_to_idx).to_numpy()
y_test_dev = test_df["device_id"].map(dev_to_idx).to_numpy()

print("Preprocessed feature matrix shape:", X_train.shape)                # Expected: (8400, 12)
"""),

    md_cell("""## 4. Unsupervised Anomaly Detection & 4-Model Benchmark
Trains **Isolation Forest** (SAIL's chosen detector) exclusively on normal training rows (`label == 0`) and compares it against **Local Outlier Factor**, **One-Class SVM**, and **Elliptic Envelope** on `test.csv`.
"""),

    code_cell("""# ==============================================================================
# 4. UNSUPERVISED ANOMALY DETECTION BENCHMARK (4 MODELS)
# ==============================================================================
# Filter ONLY normal training events (label == 0) so anomaly detectors learn healthy baseline behavior
X_train_normal = X_train[y_train_bin == 0]

# Define all 4 unsupervised anomaly detection models with matched 5% contamination prior
anom_models = [
    ("Isolation Forest (SAIL)", IsolationForest(n_estimators=200, contamination=0.05, random_state=SEED)),
    ("Local Outlier Factor", LocalOutlierFactor(n_neighbors=20, contamination=0.05, novelty=True)),
    ("One-Class SVM (RBF)", OneClassSVM(kernel="rbf", nu=0.05, gamma="scale")),
    ("Elliptic Envelope", EllipticEnvelope(contamination=0.05, random_state=SEED)),
]

anom_results = []                                                       # Store test metrics for each detector
iso_forest = None                                                       # Keep SAIL's trained Isolation Forest

for name, model in anom_models:
    model.fit(X_train_normal)                                           # Train strictly on normal traffic
    if "Isolation" in name:
        iso_forest = model                                              # Save Isolation Forest for downstream Agent A
    preds = (model.predict(X_test) == -1).astype(int)                   # Convert sklearn (-1=anomaly,+1=normal) -> (1,0)
    tn, fp, fn, tp = confusion_matrix(y_test_bin, preds).ravel()        # Extract True/False Positive/Negative counts
    anom_results.append({
        "Model": name,
        "Accuracy (%)": round(accuracy_score(y_test_bin, preds) * 100, 2),
        "Precision (%)": round(precision_score(y_test_bin, preds) * 100, 2),
        "Recall (%)": round(recall_score(y_test_bin, preds) * 100, 2),  # 100% recall = zero missed attacks
        "F1-Score (%)": round(f1_score(y_test_bin, preds) * 100, 2),
        "FPR (%)": round((fp / (fp + tn)) * 100, 2),                    # False Positive Rate on normal traffic
    })

anom_df = pd.DataFrame(anom_results)                                    # Convert results list into a clean table
display(anom_df)                                                        # Display comparison table

# Plot grouped bar chart comparing F1, Recall, and FPR across all 4 anomaly detectors
fig, ax = plt.subplots(figsize=(8, 4))
x = np.arange(len(anom_df))                                             # Bar group positions on x-axis
w = 0.25                                                                # Width of each individual bar
ax.bar(x - w, anom_df["F1-Score (%)"], w, label="F1-Score (%)", color="#10b981")
ax.bar(x, anom_df["Recall (%)"], w, label="Recall (%)", color="#06b6d4")
ax.bar(x + w, anom_df["FPR (%)"], w, label="FPR (%)", color="#ef4444")
ax.set_xticks(x)                                                        # Set x-tick locations
ax.set_xticklabels(anom_df["Model"], rotation=10)                       # Label each model clearly
ax.set_ylim(0, 112)                                                     # Leave headroom above 100%
ax.set_title("Unsupervised Anomaly Detection Benchmark (Test Set, n=1,800)")
ax.legend()                                                             # Display legend
ax.grid(axis="y", linestyle="--", alpha=0.4)                            # Add light horizontal gridlines
plt.tight_layout()                                                      # Prevent label clipping
plt.show()                                                              # Render chart
"""),

    md_cell("""## 5. Supervised Threat Classification & 8-Model Benchmark
Benchmarks **Random Forest (SAIL)** against **7 other supervised ML algorithms** on the exact same train/test split and visualizes the 6×6 Confusion Matrix.
"""),

    code_cell("""# ==============================================================================
# 5. SUPERVISED THREAT CLASSIFIER BENCHMARK (8 ML MODELS)
# ==============================================================================
# Define 8 diverse supervised classifiers to compare fairly on the same preprocessed splits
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

clf_results = []                                                        # Store test metrics for all 8 classifiers
rf_threat = None                                                        # Save SAIL's trained Random Forest

for name, clf in classifiers:
    t0 = time.perf_counter()                                            # Start training timer
    clf.fit(X_train, y_train_threat)                                    # Fit classifier on 8,400 training events
    train_s = time.perf_counter() - t0                                  # Measure total training duration in seconds
    preds = clf.predict(X_test)                                         # Predict threat class on 1,800 unseen test events
    if "Random Forest" in name:
        rf_threat = clf                                                 # Save Random Forest for Oona's input pipeline
        rf_preds = preds                                                # Save RF predictions for Confusion Matrix
    clf_results.append({
        "Model": name,
        "Accuracy (%)": round(accuracy_score(y_test_threat, preds) * 100, 2),
        "Macro-F1 (%)": round(f1_score(y_test_threat, preds, average="macro") * 100, 2),
        "Train Time (s)": round(train_s, 3),
    })

clf_df = pd.DataFrame(clf_results)                                      # Convert metrics to DataFrame
display(clf_df)                                                         # Display 8-model benchmark table

# Train companion Random Forest to estimate 4-class incident risk level (baseline comparison)
rf_risk = RandomForestClassifier(n_estimators=200, class_weight="balanced", random_state=SEED)
rf_risk.fit(X_train, y_train_risk)                                      # Fit risk classifier on training split
rf_risk_preds = rf_risk.predict(X_test)                                 # Evaluate risk classifier on test split
print(f"Companion Risk RF Test Accuracy: {accuracy_score(y_test_risk, rf_risk_preds)*100:.2f}%")

# Side-by-side plot: 8-model Macro-F1 bar chart + Random Forest 6x6 Confusion Matrix
fig, axes = plt.subplots(1, 2, figsize=(13, 4.5))
y_pos = np.arange(len(clf_df))                                          # Horizontal bar positions
axes[0].barh(y_pos, clf_df["Macro-F1 (%)"], color="#06b6d4")            # Plot Macro-F1 for each model
axes[0].set_yticks(y_pos)
axes[0].set_yticklabels(clf_df["Model"])
axes[0].invert_yaxis()                                                  # Place #1 model at the top
axes[0].set_xlim(90, 101)                                               # Zoom x-axis to highlight differences
axes[0].set_title("8-Model Supervised Classifier Benchmark (Macro-F1 %)")
axes[0].grid(axis="x", linestyle="--", alpha=0.4)

cm = confusion_matrix(y_test_threat, rf_preds)                          # Compute 6x6 True vs Predicted matrix
sns.heatmap(cm, annot=True, fmt="d", cmap="Blues", xticklabels=THREAT_TYPES, yticklabels=THREAT_TYPES, ax=axes[1])
axes[1].set_title("Random Forest 6x6 Confusion Matrix (Test Set)")
axes[1].set_xlabel("Predicted")
axes[1].set_ylabel("True")
plt.tight_layout()
plt.show()
"""),

    md_cell("""## 6. Emergent Communication Agents (Oona & Dos — PyTorch from Scratch)
Defines **Oona (Sender MLP)** and **Dos (Strictly Isolated Receiver MLP)** with randomly initialized weights — no pretrained LLMs and no hardcoded symbol dictionary.
"""),

    code_cell("""# ==============================================================================
# 6. OONA (SENDER) & DOS (RECEIVER) NEURAL NETWORKS (PYTORCH FROM SCRATCH)
# ==============================================================================
VOCAB_SIZE = 16                                                         # 16 discrete symbols (0..15 = 4 bits/symbol)
MSG_LEN = 4                                                             # 4 symbols per message (4 x 4 = 16 bits = 2.0 B)


def build_agent_a_features(X: np.ndarray, iso: IsolationForest, clf: RandomForestClassifier) -> np.ndarray:
    \"\"\"Concatenate 12 preprocessed features + 1 anomaly score + 6 RF threat probabilities = 19 dims for Oona.\"\"\"
    anom_score = (-iso.decision_function(X)).reshape(-1, 1)             # Flip sign so higher score = more anomalous
    probs = clf.predict_proba(X)                                        # 6-class probability vector from Random Forest
    return np.concatenate([X, anom_score, probs], axis=1).astype(np.float32)  # Final (N, 19) float32 tensor


# Build 19-dim input matrices for Oona across train, validation, and test splits
X_train_a = build_agent_a_features(X_train, iso_forest, rf_threat)
X_val_a = build_agent_a_features(X_val, iso_forest, rf_threat)
X_test_a = build_agent_a_features(X_test, iso_forest, rf_threat)


class OonaSender(nn.Module):
    \"\"\"Agent A (Oona): encodes 19-dim event representation into 4 discrete communication symbols.\"\"\"
    def __init__(self, input_dim: int, hidden_dim: int = 64, vocab_size: int = 16, msg_len: int = 4):
        super().__init__()                                              # Initialize PyTorch Module base class
        self.vocab_size = vocab_size                                    # Save vocabulary size (16)
        self.msg_len = msg_len                                          # Save message length (4)
        self.net = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),                           # Input layer: 19 -> 64
            nn.ReLU(),                                                  # Non-linear ReLU activation
            nn.Linear(hidden_dim, hidden_dim),                          # Hidden layer: 64 -> 64
            nn.ReLU(),                                                  # Non-linear ReLU activation
            nn.Linear(hidden_dim, msg_len * vocab_size),                # Output logits: 64 -> 4 * 16 = 64
        )

    def forward(self, x: torch.Tensor, tau: float = 1.0, hard: bool = True):
        \"\"\"Return one-hot message tensor (B, 4, 16) and integer symbol indices (B, 4).\"\"\"
        logits = self.net(x).view(-1, self.msg_len, self.vocab_size)    # Reshape logits to (batch, 4, 16)
        if self.training:
            # Straight-Through Gumbel-Softmax: discrete one-hot forward, smooth gradients backward
            msg_onehot = F.gumbel_softmax(logits, tau=tau, hard=hard, dim=-1)
        else:
            # Deterministic discrete symbol selection (argmax) during validation & test
            idx = logits.argmax(dim=-1)
            msg_onehot = F.one_hot(idx, num_classes=self.vocab_size).float()
        return msg_onehot, msg_onehot.argmax(dim=-1)                    # Return both one-hot and integer codes


class DosReceiver(nn.Module):
    \"\"\"Agent B (Dos): strictly isolated — receives ONLY Oona's 4 symbols and decodes Threat, Risk, Device.\"\"\"
    def __init__(self, vocab_size: int = 16, msg_len: int = 4, hidden_dim: int = 64):
        super().__init__()                                              # Initialize PyTorch Module base class
        self.encoder = nn.Sequential(
            nn.Linear(msg_len * vocab_size, hidden_dim),                # Flattened message input: 64 -> 64
            nn.ReLU(),                                                  # ReLU activation
            nn.Linear(hidden_dim, hidden_dim),                          # Hidden layer: 64 -> 64
            nn.ReLU(),                                                  # ReLU activation
        )
        self.threat_head = nn.Linear(hidden_dim, len(THREAT_TYPES))     # Head 1: predicts 6 threat classes
        self.risk_head = nn.Linear(hidden_dim, len(RISK_LEVELS))        # Head 2: predicts 4 risk levels
        self.device_head = nn.Linear(hidden_dim, len(DEVICES))          # Head 3: predicts 5 affected devices

    def forward(self, msg_onehot: torch.Tensor):
        \"\"\"Decode flattened (B, 64) symbolic message into 3 separate prediction logit tensors.\"\"\"
        flat = msg_onehot.view(msg_onehot.size(0), -1)                  # Flatten (B, 4, 16) -> (B, 64)
        h = self.encoder(flat)                                          # Shared latent representation (B, 64)
        return self.threat_head(h), self.risk_head(h), self.device_head(h)


# Instantiate Oona and Dos with fresh random weights (zero pretrained weights)
oona = OonaSender(X_train_a.shape[1], 64, VOCAB_SIZE, MSG_LEN).to(DEVICE)
dos = DosReceiver(VOCAB_SIZE, MSG_LEN, 64).to(DEVICE)


@torch.no_grad()                                                        # Disable gradient tracking during evaluation
def evaluate_agents(X_np, y_t_np, y_r_np, y_d_np, corrupt_rate=0.0, dropout_rate=0.0):
    \"\"\"Evaluate Oona -> Channel (optional noise) -> Dos accuracy and unique code count.\"\"\"
    oona.eval()                                                         # Set Oona to deterministic argmax mode
    dos.eval()                                                          # Set Dos to evaluation mode
    X_t = torch.tensor(X_np, device=DEVICE)                             # Move features to CPU/GPU tensor
    msg_oh, symbols = oona(X_t)                                         # Oona generates discrete 4-symbol codes

    # Optional communication channel noise injection (for corruption & dropout stress tests)
    if corrupt_rate > 0.0 or dropout_rate > 0.0:
        sym_np = symbols.cpu().numpy().copy()                           # Copy generated symbol integers
        rng = np.random.default_rng(SEED)                               # Seeded channel noise RNG
        oh_np = np.zeros((len(sym_np), MSG_LEN, VOCAB_SIZE), dtype=np.float32)  # Empty one-hot buffer
        for i in range(len(sym_np)):
            for j in range(MSG_LEN):
                if dropout_rate > 0.0 and rng.random() < dropout_rate:
                    continue                                            # Leave slot as all-zeros (dropped symbol)
                # Either replace with random symbol (corruption) or keep original symbol
                s = int(rng.integers(0, VOCAB_SIZE)) if (corrupt_rate > 0.0 and rng.random() < corrupt_rate) else int(sym_np[i, j])
                oh_np[i, j, s] = 1.0                                    # Write one-hot entry
        msg_oh = torch.tensor(oh_np, device=DEVICE)                     # Convert noisy channel output to tensor

    lt, lr_, ld = dos(msg_oh)                                           # Dos decodes ONLY the received message
    pt = lt.argmax(dim=-1).cpu().numpy()                                # Predicted threat indices
    pr = lr_.argmax(dim=-1).cpu().numpy()                               # Predicted risk indices
    pd_ = ld.argmax(dim=-1).cpu().numpy()                               # Predicted device indices
    joint = ((pt == y_t_np) & (pr == y_r_np) & (pd_ == y_d_np)).mean()  # All 3 attributes simultaneously exact
    unique_codes = len({tuple(row) for row in symbols.cpu().numpy().tolist()})  # Count distinct 4-symbol codes
    return {
        "threat_acc": float((pt == y_t_np).mean()),
        "risk_acc": float((pr == y_r_np).mean()),
        "device_acc": float((pd_ == y_d_np).mean()),
        "joint_match": float(joint),
        "unique_codes": unique_codes,
    }


# Measure untrained baseline BEFORE epoch 1 to prove agents start with zero shared language
untrained_metrics = evaluate_agents(X_val_a, y_val_threat, y_val_risk, y_val_dev)
print(f"Untrained Baseline Val Joint Match: {untrained_metrics['joint_match']*100:.2f}%")
"""),

    md_cell("""## 7. Joint Emergent Communication Training (60 Epochs)
Jointly optimizes Oona and Dos using Adam (`lr = 0.001`), temperature annealing (`τ: 2.0 → 0.5`), and summed multi-task Cross-Entropy loss, selecting the best validation checkpoint.
"""),

    code_cell("""# ==============================================================================
# 7. JOINT TRAINING LOOP (60 EPOCHS, TEMPERATURE ANNEALING 2.0 -> 0.5)
# ==============================================================================
EPOCHS = 60                                                             # Total training epochs
BATCH_SIZE = 128                                                        # Mini-batch size
# Joint Adam optimizer updates BOTH Oona's and Dos's weights simultaneously
optimizer = torch.optim.Adam(list(oona.parameters()) + list(dos.parameters()), lr=1e-3)

# Wrap training features and 3 target tensors into a shuffled PyTorch DataLoader
train_loader = DataLoader(
    TensorDataset(
        torch.tensor(X_train_a),                                        # Oona's 19-dim input
        torch.tensor(y_train_threat, dtype=torch.long),                 # Threat target (0..5)
        torch.tensor(y_train_risk, dtype=torch.long),                   # Risk target (0..3)
        torch.tensor(y_train_dev, dtype=torch.long),                    # Device target (0..4)
    ),
    batch_size=BATCH_SIZE,
    shuffle=True,                                                       # Shuffle batches every epoch
)

history = []                                                            # Track epoch-by-epoch loss & validation accuracy
best_joint = -1.0                                                       # Best validation joint accuracy seen so far
best_state = None                                                       # Saved best model weights
t_start = time.perf_counter()                                           # Start training timer

for epoch in range(1, EPOCHS + 1):
    # Linearly anneal Gumbel-Softmax temperature from 2.0 (soft exploration) down to 0.5 (sharp discrete)
    tau = 2.0 - (1.5 * (epoch - 1) / max(1, EPOCHS - 1))
    oona.train()                                                        # Enable training mode on Oona
    dos.train()                                                         # Enable training mode on Dos
    total_loss = 0.0                                                    # Accumulate epoch loss

    for bx, bt, br, bd in train_loader:
        bx, bt, br, bd = bx.to(DEVICE), bt.to(DEVICE), br.to(DEVICE), bd.to(DEVICE)  # Move batch to device
        optimizer.zero_grad()                                           # Clear previous step gradients
        msg_oh, _ = oona(bx, tau=tau, hard=True)                        # Oona generates discrete 4-symbol signal
        lt, lr_, ld = dos(msg_oh)                                       # Dos decodes Threat, Risk, Device logits
        # Summed multi-task Cross-Entropy loss across all 3 receiver heads
        loss = F.cross_entropy(lt, bt) + F.cross_entropy(lr_, br) + F.cross_entropy(ld, bd)
        loss.backward()                                                 # Backpropagate through Dos and Oona
        optimizer.step()                                                # Update weights of both agents
        total_loss += loss.item() * bx.size(0)                          # Accumulate sample-weighted loss

    train_loss = total_loss / len(X_train_a)                            # Compute mean epoch training loss
    val_m = evaluate_agents(X_val_a, y_val_threat, y_val_risk, y_val_dev)  # Evaluate on validation set
    history.append({"epoch": epoch, "train_loss": train_loss, **val_m}) # Save epoch metrics

    # Save best checkpoint strictly based on validation set (never touch test set during training!)
    if val_m["joint_match"] > best_joint:
        best_joint = val_m["joint_match"]
        best_state = (
            {k: v.cpu().clone() for k, v in oona.state_dict().items()},
            {k: v.cpu().clone() for k, v in dos.state_dict().items()},
        )
    if epoch in (1, 10, 20, 40, 60):
        print(f"Epoch {epoch:2d}/{EPOCHS} | tau={tau:.2f} | Loss={train_loss:.3f} | Val Joint={val_m['joint_match']*100:.2f}% | Codes={val_m['unique_codes']}")

# Restore best validation checkpoint for final test evaluation
oona.load_state_dict(best_state[0])
dos.load_state_dict(best_state[1])
print(f"\\nTraining finished in {time.perf_counter() - t_start:.1f}s | Best Val Joint: {best_joint*100:.2f}%")

# Plot Training Loss Curve and Dos Validation Reconstruction Accuracy Curves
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
Compares Natural Language (`42.6 B`), Manual Codebook (`8.0 B`), and SAIL Emergent (`2.0 B`), then sweeps channel corruption and dropout (`0% → 50%`).
"""),

    code_cell("""# ==============================================================================
# 8. 3-WAY PROTOCOL COMPARISON & NOISE ROBUSTNESS ON HELD-OUT TEST SET
# ==============================================================================
# Evaluate trained Oona & Dos on completely unseen test.csv (1,800 events)
test_sail = evaluate_agents(X_test_a, y_test_threat, y_test_risk, y_test_dev)

# Compute upstream Random Forest baseline accuracies (used by Natural Language & Manual Codebook)
rf_threat_acc = float((rf_preds == y_test_threat).mean())               # Threat accuracy
rf_risk_acc = float((rf_risk_preds == y_test_risk).mean())              # Risk accuracy
rf_joint = float(((rf_preds == y_test_threat) & (rf_risk_preds == y_test_risk)).mean())  # Joint exact match

# Build 3-Way Protocol Comparison table
comparison = pd.DataFrame([
    {
        "Method": "A: Natural Language (English)",
        "Threat (%)": round(rf_threat_acc * 100, 2),
        "Risk (%)": round(rf_risk_acc * 100, 2),
        "Device (%)": 100.0,
        "Joint Match (%)": round(rf_joint * 100, 2),
        "Avg Size (Bytes)": 42.6,                                       # Average UTF-8 length of English alert
    },
    {
        "Method": "B: Manual Codebook",
        "Threat (%)": round(rf_threat_acc * 100, 2),
        "Risk (%)": round(rf_risk_acc * 100, 2),
        "Device (%)": 100.0,
        "Joint Match (%)": round(rf_joint * 100, 2),
        "Avg Size (Bytes)": 8.0,                                        # Fixed string code like 'T0_R0_D3'
    },
    {
        "Method": "C: SAIL Emergent (Ours)",
        "Threat (%)": round(test_sail["threat_acc"] * 100, 2),
        "Risk (%)": round(test_sail["risk_acc"] * 100, 2),
        "Device (%)": round(test_sail["device_acc"] * 100, 2),
        "Joint Match (%)": round(test_sail["joint_match"] * 100, 2),
        "Avg Size (Bytes)": 2.0,                                        # 4 symbols x 4 bits = 16 bits = 2.0 Bytes
    },
])
display(comparison)                                                     # Print 3-way comparison table

# Sweep channel noise rates (0%, 10%, 25%, 50%) for both corruption and dropout
rates = [0.0, 0.10, 0.25, 0.50]
corrupt_scores = [evaluate_agents(X_test_a, y_test_threat, y_test_risk, y_test_dev, corrupt_rate=r)["joint_match"]*100 for r in rates]
dropout_scores = [evaluate_agents(X_test_a, y_test_threat, y_test_risk, y_test_dev, dropout_rate=r)["joint_match"]*100 for r in rates]

noise_df = pd.DataFrame({
    "Noise Rate": [f"{int(r*100)}%" for r in rates],
    "SAIL Corruption Joint (%)": [round(x, 2) for x in corrupt_scores],
    "SAIL Dropout Joint (%)": [round(x, 2) for x in dropout_scores],
})
display(noise_df)                                                       # Print noise robustness results
"""),

    md_cell("""## 9. Live Oona → Dos Symbolic Communication Demo
Runs 5 unseen test events through Oona and Dos, printing the ground-truth event, Oona's learned 4-digit signal, and Dos's decoded threat, risk, and device.
"""),

    code_cell("""# ==============================================================================
# 9. LIVE OONA -> DOS SYMBOLIC INFERENCE ON HELD-OUT TEST EVENTS
# ==============================================================================
oona.eval()                                                             # Deterministic inference mode for Oona
dos.eval()                                                              # Deterministic inference mode for Dos

sample_indices = [0, 15, 42, 108, 250]                                  # Pick 5 diverse held-out test events
X_sample = torch.tensor(X_test_a[sample_indices], device=DEVICE)        # Extract Oona's 19-dim features

with torch.no_grad():                                                   # Disable autograd for fast inference
    msg_oh, syms = oona(X_sample)                                       # Oona encodes into 4 discrete symbols
    lt, lr_, ld = dos(msg_oh)                                           # Dos decodes ONLY the 4 symbols
    pt = lt.argmax(-1).cpu().numpy()                                    # Predicted threat class indices
    pr = lr_.argmax(-1).cpu().numpy()                                   # Predicted risk level indices
    pd_ = ld.argmax(-1).cpu().numpy()                                   # Predicted affected device indices

for k, idx in enumerate(sample_indices):
    row = test_df.iloc[idx]                                             # Fetch ground-truth row for human comparison
    print(f"Event {row['event_id']} | True: {row['threat_type']} ({row['risk_level']}) on {row['device_id']}")
    print(f"  Oona Sent Code : {syms[k].cpu().tolist()}  (16 bits = 2.0 Bytes)")
    print(f"  Dos Decoded    : {THREAT_TYPES[pt[k]]} ({RISK_LEVELS[pr[k]].upper()}) on {DEVICES[pd_[k]]}")
    print("-" * 72)                                                     # Divider between sample exchanges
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
print(f"Updated line-by-line commented notebook: {OUT_NB} ({len(cells)} cells)")
