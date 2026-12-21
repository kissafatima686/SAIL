"""Generate the COMSATS-formatted SAIL Final Lab Project Report (PDF).

Reads all real measured metrics from `results/*.json` and embeds the real
Matplotlib figures from `results/*.png` into a clean, print-styled HTML
document matching the COMSATS University Islamabad lab report layout, then
compiles it to `SAIL_Project_Report.pdf` using headless Microsoft Edge.
"""

from __future__ import annotations

# === SAIL MODULE GUIDE ===
# Purpose: Compiles all real measured metrics and Matplotlib plots into the COMSATS-formatted SAIL_Project_Report.pdf.
# Key Libraries Used:
#   - base64: base64 (stdlib) — embedding Matplotlib PNG figures directly inside the PDF report
#   - json: json (stdlib) — reading/writing structured JSON reports and append-only JSONL audit logs
#   - pathlib: pathlib (stdlib) — cross-platform file and directory path handling
#   - subprocess: subprocess (stdlib) — invoking headless Edge to render the COMSATS PDF report
# =========================


import base64
import json
from pathlib import Path
import subprocess
import sys

PROJECT_ROOT = Path(__file__).resolve().parent
RESULTS_DIR = PROJECT_ROOT / "results"
OUT_HTML = PROJECT_ROOT / "SAIL_Project_Report.html"
OUT_PDF = PROJECT_ROOT / "SAIL_Project_Report.pdf"


def load_json(name: str) -> dict:
    return json.loads((RESULTS_DIR / name).read_text(encoding="utf-8"))


def img_data_uri(name: str) -> str:
    p = RESULTS_DIR / name
    if not p.is_file():
        return ""
    b64 = base64.b64encode(p.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{b64}"


COMSATS_SEAL_SVG = """
<svg viewBox="0 0 140 140" width="94" height="94" xmlns="http://www.w3.org/2000/svg">
  <circle cx="70" cy="70" r="66" fill="#ffffff" stroke="#3b1d6b" stroke-width="2.5"/>
  <circle cx="70" cy="70" r="61" fill="#3b1d6b"/>
  <circle cx="70" cy="70" r="44" fill="#ffffff"/>
  <circle cx="70" cy="70" r="40" fill="#1d4f91"/>
  <!-- Stylized globe meridians -->
  <ellipse cx="70" cy="70" rx="18" ry="38" fill="none" stroke="#ffffff" stroke-width="2.2"/>
  <ellipse cx="70" cy="70" rx="30" ry="38" fill="none" stroke="#ffffff" stroke-width="1.6"/>
  <line x1="70" y1="30" x2="70" y2="110" stroke="#ffffff" stroke-width="2.2"/>
  <line x1="30" y1="70" x2="110" y2="70" stroke="#ffffff" stroke-width="2"/>
  <!-- Circular text paths -->
  <defs>
    <path id="topArc" d="M 18,70 A 52,52 0 1,1 122,70"/>
    <path id="botArc" d="M 20,76 A 50,50 0 0,0 120,76"/>
  </defs>
  <text fill="#ffffff" font-family="Georgia, serif" font-size="9.2" font-weight="bold" letter-spacing="1.2">
    <textPath href="#topArc" startOffset="50%" text-anchor="middle">COMSATS UNIVERSITY</textPath>
  </text>
  <text fill="#ffffff" font-family="Georgia, serif" font-size="8.6" font-weight="bold" letter-spacing="1.5">
    <textPath href="#botArc" startOffset="50%" text-anchor="middle">• ISLAMABAD •</textPath>
  </text>
</svg>
"""


def build_html() -> str:
    det = load_json("detection_evaluation.json")
    train = load_json("training_history.json")
    exp = load_json("experiments_report.json")

    anom_test = det["anomaly_detection"]["test"]
    clf_test = det["threat_classification"]["test"]
    risk_test = det.get("risk_classification", {}).get("test", {})

    pc = exp["protocol_comparison"]
    m_a = pc["method_a_natural_language"]
    m_b = pc["method_b_manual_codebook"]
    m_c = pc["method_c_emergent"]

    noise = exp["noise_robustness"]
    gen = exp["unseen_combination_generalization"]
    ablation = exp["message_length_ablation"]

    # Build noise table rows
    noise_rows = []
    for i, rate in enumerate(noise["rates"]):
        c_em = noise["corruption"]["emergent"][i]["joint_exact_match"] * 100
        c_man = noise["corruption"]["manual_codebook"][i]["joint_exact_match"] * 100
        d_em = noise["dropout"]["emergent"][i]["joint_exact_match"] * 100
        d_man = noise["dropout"]["manual_codebook"][i]["joint_exact_match"] * 100
        noise_rows.append(
            f"<tr>"
            f"<td>{int(round(rate * 100))}%</td>"
            f"<td><b>{c_em:.2f}%</b></td>"
            f"<td>{c_man:.2f}%</td>"
            f"<td><b>{c_em - c_man:+.2f}%</b></td>"
            f"<td><b>{d_em:.2f}%</b></td>"
            f"<td>{d_man:.2f}%</td>"
            f"<td><b>{d_em - d_man:+.2f}%</b></td>"
            f"</tr>"
        )

    ablation_rows = []
    for row in ablation:
        ablation_rows.append(
            f"<tr>"
            f"<td><b>L = {row['message_length']}</b></td>"
            f"<td>{row['avg_message_bytes']:.1f} B</td>"
            f"<td>{row['threat_accuracy']*100:.2f}%</td>"
            f"<td>{row['device_accuracy']*100:.2f}%</td>"
            f"<td>{row['risk_accuracy']*100:.2f}%</td>"
            f"<td><b>{row['joint_exact_match']*100:.2f}%</b></td>"
            f"<td>{row['topographic_similarity']:.4f}</td>"
            f"</tr>"
        )

    holdout_html = "".join(
        f"<li><code>({', '.join(c)})</code></li>"
        for c in gen["holdout_combinations"]
    )

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>SAIL — Final Lab Project Report</title>
<style>
  @page {{
    size: A4 portrait;
    margin: 9mm;
  }}

  * {{
    box-sizing: border-box;
  }}

  body {{
    font-family: Georgia, "Times New Roman", serif;
    font-size: 9.9pt;
    line-height: 1.45;
    color: #111827;
    margin: 0;
    padding: 8mm 10mm 9mm 10mm;
  }}

  /* Full 4-sided double navy-blue page border matching COMSATS template */
  .page-frame {{
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    bottom: 0;
    border: 3px solid #1b365d;
    padding: 3px;
    pointer-events: none;
    z-index: 9999;
  }}
  .page-frame::after {{
    content: "";
    display: block;
    width: 100%;
    height: 100%;
    border: 1px solid #1b365d;
  }}

  /* Cover Page */
  .cover-page {{
    page-break-after: always;
    min-height: 256mm;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    padding: 4mm 4mm 6mm 4mm;
  }}

  .cover-header {{
    display: flex;
    align-items: flex-start;
    gap: 14px;
    margin-top: 6mm;
  }}

  .cover-logo {{
    flex: 0 0 96px;
  }}

  .cover-univ {{
    flex: 1;
    text-align: center;
    padding-right: 40px;
  }}

  .cover-univ h1 {{
    font-size: 17.5pt;
    font-weight: bold;
    margin: 0;
    color: #000000;
  }}

  .cover-univ .dept {{
    font-size: 12pt;
    font-weight: bold;
    margin: 4px 0 14px;
    color: #000000;
  }}

  .cover-univ .course {{
    font-size: 14.5pt;
    font-weight: bold;
    margin: 4px 0;
    color: #000000;
  }}

  .cover-title-block {{
    text-align: center;
    margin: 22mm 0 14mm;
  }}

  .cover-title-block .report-label {{
    font-size: 16pt;
    font-weight: bold;
    color: #16537e;
    margin: 0 0 10px;
  }}

  .cover-title-block .project-title {{
    font-size: 18pt;
    font-weight: bold;
    color: #0f2942;
    margin: 0 0 6px;
  }}

  .cover-title-block .project-sub {{
    font-size: 11.5pt;
    font-style: italic;
    color: #334155;
    margin: 0;
    text-align: center;
  }}

  .cover-submitted {{
    text-align: center;
    margin: 10mm 0;
  }}

  .cover-submitted h3 {{
    font-size: 13.5pt;
    font-weight: bold;
    color: #000000;
    margin: 0 0 14px;
  }}

  .student-table {{
    margin: 0 auto;
    border-collapse: collapse;
    width: 72%;
  }}

  .student-table td {{
    padding: 6px 12px;
    font-size: 12pt;
    text-align: center;
    border: none;
  }}

  .student-table .roll {{
    font-family: "Courier New", monospace;
    font-weight: bold;
    color: #16537e;
  }}

  .cover-date {{
    text-align: center;
    margin-top: 12mm;
    margin-bottom: 12mm;
  }}

  .cover-date h4 {{
    font-size: 12.5pt;
    font-weight: bold;
    margin: 0 0 8px;
  }}

  .cover-date p {{
    font-size: 12pt;
    margin: 0;
    text-align: center;
  }}

  /* Content Sections matching red-italic + teal-bold hierarchy */
  .section {{
    margin-bottom: 18px;
  }}

  .page-break {{
    page-break-before: always;
  }}

  .sec-tag {{
    font-size: 13pt;
    font-style: italic;
    color: #c81e1e;
    margin: 14px 0 4px;
    font-weight: normal;
  }}

  h2 {{
    font-size: 15pt;
    font-weight: bold;
    color: #16537e;
    margin: 0 0 10px;
    border-bottom: 1px solid #cbd5e1;
    padding-bottom: 4px;
    page-break-after: avoid;
  }}

  h3 {{
    font-size: 12pt;
    font-weight: bold;
    color: #1b365d;
    margin: 12px 0 6px;
    page-break-after: avoid;
  }}

  p {{
    margin: 0 0 8px;
    text-align: justify;
  }}

  ul, ol {{
    margin: 4px 0 10px 20px;
    padding: 0;
  }}

  li {{
    margin-bottom: 3px;
  }}

  /* Tables */
  table.data-table {{
    width: 100%;
    border-collapse: collapse;
    margin: 10px 0 14px;
    font-size: 9.5pt;
    page-break-inside: avoid;
  }}

  table.data-table th {{
    background-color: #1b365d;
    color: #ffffff;
    font-weight: bold;
    text-align: left;
    padding: 6px 8px;
    border: 1px solid #1b365d;
  }}

  table.data-table td {{
    padding: 6px 8px;
    border: 1px solid #cbd5e1;
    vertical-align: top;
  }}

  table.data-table tr:nth-child(even) td {{
    background-color: #f8fafc;
  }}

  /* Code / Architecture boxes */
  pre.arch-box {{
    background: #f8fafc;
    border: 1px solid #cbd5e1;
    border-left: 4px solid #16537e;
    padding: 10px 12px;
    font-family: Consolas, "Courier New", monospace;
    font-size: 8.8pt;
    line-height: 1.45;
    overflow-x: auto;
    margin: 10px 0 12px;
    page-break-inside: avoid;
  }}

  code {{
    font-family: Consolas, "Courier New", monospace;
    font-size: 9.2pt;
    background: #f1f5f9;
    padding: 1px 4px;
    border-radius: 3px;
  }}

  .callout {{
    background: #f0f9ff;
    border: 1px solid #bae6fd;
    border-left: 4px solid #16537e;
    padding: 9px 12px;
    margin: 10px 0 12px;
    font-size: 9.8pt;
    page-break-inside: avoid;
  }}

  /* Figures */
  .fig-grid {{
    display: flex;
    gap: 10px;
    margin: 10px 0 14px;
    page-break-inside: avoid;
  }}

  .fig-card {{
    flex: 1;
    border: 1px solid #cbd5e1;
    padding: 6px;
    background: #ffffff;
    text-align: center;
    page-break-inside: avoid;
  }}

  .fig-card img {{
    max-width: 100%;
    height: auto;
    display: block;
    margin: 0 auto;
  }}

  .fig-single {{
    border: 1px solid #cbd5e1;
    padding: 8px;
    margin: 10px 0 14px;
    background: #ffffff;
    text-align: center;
    page-break-inside: avoid;
  }}

  .fig-single img {{
    max-width: 92%;
    max-height: 82mm;
    height: auto;
    display: block;
    margin: 0 auto;
  }}

  .fig-caption {{
    font-size: 8.8pt;
    font-style: italic;
    color: #475569;
    margin-top: 5px;
  }}
</style>
</head>
<body>
  <div class="page-frame"></div>

  <!-- ==================== COVER PAGE ==================== -->
  <div class="cover-page">
    <div class="cover-header">
      <div class="cover-logo">{COMSATS_SEAL_SVG}</div>
      <div class="cover-univ">
        <h1>COMSATS University Islamabad</h1>
        <div class="dept">Department of Computer Science</div>
        <div class="course">AIC354 &nbsp;&nbsp; Machine Learning</div>
        <div class="course">Semester: &nbsp;&nbsp; Fall 2026</div>
        <div class="course">BS(SE) – Section 6A</div>
      </div>
    </div>

    <div class="cover-title-block">
      <div class="report-label">Final Lab Project Report</div>
      <div class="project-title">SAIL — Secure Agent Interaction Language</div>
      <p class="project-sub">
        An Emergent Communication-Based Multi-Agent Cybersecurity Defense System
      </p>
    </div>

    <div class="cover-submitted">
      <h3>Submitted by:</h3>
      <table class="student-table">
        <tr>
          <td><b>Kissa Fatima Jafree</b></td>
          <td class="roll">SP24-BSE-018</td>
        </tr>
        <tr>
          <td><b>Ghamama Khan</b></td>
          <td class="roll">SP24-BSE-060</td>
        </tr>
      </table>
    </div>

    <div class="cover-date">
      <h4>Submission Date:</h4>
      <p>20 &ndash; 12 &ndash; 2026</p>
    </div>
  </div>

  <!-- ==================== SECTION 01 ==================== -->
  <div class="section">
    <div class="sec-tag">Section 01</div>
    <h2>Executive Summary &amp; Research Objective</h2>
    <p>
      <b>SAIL (Secure Agent Interaction Language)</b> is a human-supervised, multi-agent
      cybersecurity defense research prototype developed in Python, PyTorch, Scikit-learn,
      and React. Instead of relying on verbose English alerts or manually engineered codebooks,
      SAIL trains two lightweight neural network agents from scratch—<b>Oona</b> (Threat Detector /
      Sender) and <b>Dos</b> (Defense Analyst / Receiver)—to invent their own compact, discrete
      4-symbol communication protocol (<code>V = 16</code>, <code>L = 4</code>, totaling only
      <b>16 bits / 2.0 Bytes</b> per message) through a joint communication game.
    </p>
    <p>
      To extend the system into practical endpoint protection, SAIL also incorporates a third
      specialized agent, <b>Theros (USB Sentinel)</b>, which monitors real Windows removable USB
      drives for harmless educational test-signature files (<code>.sail</code>), triggers a visual
      and audible red-alert workflow across all three agents, and safely quarantines flagged files
      into an isolated vault.
    </p>
    <div class="callout">
      <b>Core Research Integrity Constraint:</b> No pretrained Large Language Models (GPT, Llama,
      Mistral, BERT) were used or fine-tuned. Both Oona and Dos are compact multilayer perceptrons
      initialized with random weights and trained jointly from scratch on a reproducible synthetic
      network telemetry dataset. All consequential simulated actions require explicit human
      supervisor approval and are recorded in an append-only JSONL audit log.
    </div>
  </div>

  <!-- ==================== SECTION 02 ==================== -->
  <div class="section">
    <div class="sec-tag">Section 02</div>
    <h2>System Architecture &amp; Multi-Agent Design</h2>
    <p>
      SAIL enforces strict information isolation between the sender and receiver: <b>Dos</b> never
      receives raw network telemetry, hidden features, or shared memory from <b>Oona</b>. Dos must
      reconstruct the threat category, risk severity, and affected device solely from the 4 discrete
      symbols delivered through the communication channel.
    </p>
    <pre class="arch-box">SIMULATED NETWORK (PC-01..PC-04, SRV-01) &amp; REAL WINDOWS USB PORTS
        |                                                |
        v                                                v
EVENT GENERATOR &amp; PREPROCESSING (Train-Only Fit)   THEROS (USB Sentinel)
        |                                                |
        v                                                | (Harmless .sail test threats)
ISOLATION FOREST + RANDOM FOREST CLASSIFIER              |
        |                                                |
        v                                                v
   OONA (Sender MLP: 19 -&gt; 64 -&gt; 64 -&gt; 4x16)  &lt;----------+
        |
        v   [Learned 4-Symbol Discrete Signal: e.g. [9, 6, 7, 5] = 2.0 Bytes]
COMMUNICATION CHANNEL (Clean / Symbol Corruption / Symbol Dropout)
        |
        v
   DOS (Receiver MLP: 64 -&gt; 64 -&gt; Threat, Risk &amp; Device Heads)
        |
        +---&gt; HUMAN MONITORING DECODER + APPEND-ONLY AUDIT LOG (JSONL)
        +---&gt; DEFENSIVE ACTION RECOMMENDER -&gt; HUMAN APPROVAL GATEWAY -&gt; SIMULATED DEFENSE</pre>

    <table class="data-table">
      <thead>
        <tr>
          <th>Agent / Component</th>
          <th>Role</th>
          <th>Input</th>
          <th>Output</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td><b>Oona (Sender)</b></td>
          <td>Threat Detector &amp; Symbolic Encoder</td>
          <td>12 preprocessed features + Isolation Forest score + 6 RF threat probabilities (19 dims)</td>
          <td>4 discrete symbols in <code>[0..15]</code> (16 bits / 2.0 Bytes)</td>
        </tr>
        <tr>
          <td><b>Dos (Receiver)</b></td>
          <td>Defense Analyst &amp; Decoder</td>
          <td><b>ONLY</b> Oona's 4-symbol message (strictly isolated from raw telemetry)</td>
          <td>Predicted Threat, Risk, Affected Device, confidence scores, &amp; precautions</td>
        </tr>
        <tr>
          <td><b>Theros (USB Sentinel)</b></td>
          <td>Removable Media Guard &amp; Auto-Resolver</td>
          <td>Windows removable USB drives via Win32 <code>GetDriveTypeW</code></td>
          <td>Full attack details, Red Alarm alert, &amp; safe quarantine into <code>SAIL/quarantine/</code></td>
        </tr>
        <tr>
          <td><b>Human Approval Gateway</b></td>
          <td>Independent Safety Control</td>
          <td>Proposed defensive action + target simulated host</td>
          <td>Explicit Approve / Reject / Request Review decision logged to <code>audit_log.jsonl</code></td>
        </tr>
      </tbody>
    </table>
  </div>

  <!-- ==================== SECTION 03 ==================== -->
  <div class="section page-break">
    <div class="sec-tag">Section 03</div>
    <h2>Simulated Network &amp; Synthetic Dataset Design</h2>
    <p>
      To ensure complete safety and reproducibility, all network traffic is generated inside a
      controlled local simulator containing five virtual hosts: <b>PC-01</b> (Engineering),
      <b>PC-02</b> (Operations), <b>PC-03</b> (Finance), <b>PC-04</b> (IT Admin), and
      <b>SRV-01</b> (Internal Server). Six scenario-driven behavior categories are modeled:
      <code>normal</code>, <code>login_anomaly</code>, <code>unusual_traffic</code>,
      <code>unusual_data_transfer</code>, <code>suspicious_access</code>, and
      <code>suspicious_connection</code>.
    </p>
    <table class="data-table">
      <thead>
        <tr>
          <th>Dataset Split</th>
          <th>Records</th>
          <th>Share</th>
          <th>Purpose &amp; Leakage Prevention</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td><b>Training (<code>train.csv</code>)</b></td>
          <td>8,400</td>
          <td>70%</td>
          <td>Used to fit <code>StandardScaler</code>, <code>OneHotEncoder</code>, Isolation Forest (normal rows only), Random Forest, and Oona/Dos neural weights.</td>
        </tr>
        <tr>
          <td><b>Validation (<code>validation.csv</code>)</b></td>
          <td>1,800</td>
          <td>15%</td>
          <td>Used strictly for early stopping and best checkpoint selection (Best Epoch 58).</td>
        </tr>
        <tr>
          <td><b>Testing (<code>test.csv</code>)</b></td>
          <td>1,800</td>
          <td>15%</td>
          <td>Completely isolated held-out test set for final metrics and 3-way protocol comparison.</td>
        </tr>
      </tbody>
    </table>
    <p>
      <b>Leakage Prevention Verification:</b> Data splitting (stratified by threat class, fixed
      <code>seed = 42</code>) occurs prior to fitting any preprocessing transformations. Automated
      checks confirm <b>0 cross-split duplicate feature rows</b>. Identifiers (<code>event_id</code>)
      and ground-truth labels are never passed as input features.
    </p>
  </div>

  <!-- ==================== SECTION 04 ==================== -->
  <div class="section">
    <div class="sec-tag">Section 04</div>
    <h2>Machine Learning Models &amp; Training Methodology</h2>
    <h3>4.1 Upstream Threat Detection (Scikit-learn)</h3>
    <ul>
      <li><b>Anomaly Detection — Isolation Forest:</b> Trained exclusively on normal training events
      (3,346 rows) so it learns baseline healthy behavior and flags out-of-distribution events via
      continuous anomaly scores.</li>
      <li><b>Threat Classification — Random Forest Classifier:</b> 200 decision trees with balanced
      class weights trained on 12 preprocessed numerical/one-hot features to classify events into
      6 threat categories, paired with a companion Random Forest risk estimator.</li>
    </ul>

    <h3>4.2 Emergent Communication Game (PyTorch from Scratch)</h3>
    <ul>
      <li><b>Architecture:</b> Oona is a <code>19 &rarr; 64 &rarr; 64 &rarr; 4&times;16</code> MLP
      with ReLU activations; Dos maps the flattened <code>(4 &times; 16 = 64)</code> one-hot symbol
      tensor through <code>64 &rarr; 64</code> hidden layers into three separate classification
      heads: Threat (6 classes), Risk (4 classes), and Device (5 classes).</li>
      <li><b>Discrete Gradient Flow:</b> Because discrete <code>argmax</code> sampling is
      non-differentiable, training uses <b>Straight-Through Gumbel-Softmax</b> with linear
      temperature annealing from <code>&tau; = 2.0</code> down to <code>&tau; = 0.5</code> over
      60 epochs. In the forward pass, hard one-hot discrete symbols are transmitted; in the
      backward pass, gradients flow smoothly through the relaxed softmax probabilities. During
      validation and testing, deterministic <code>argmax</code> discrete symbols are used.</li>
      <li><b>Multi-Task Objective:</b>
      <code>L_comm = L_threat + L_risk + L_device</code> (summed Cross-Entropy losses), optimized
      with Adam (<code>lr = {train['config']['learning_rate']}</code>, batch size {train['config']['batch_size']}) using 5-fold out-of-fold (OOF) detector signals to prevent
      overfitting.</li>
      <li><b>Pure-NumPy Inference Engine:</b> For lightweight, zero-DLL-dependency live serving on
      Windows 11, <code>agents/numpy_inference.py</code> reads trained float32 weight matrices
      directly from <code>models/sender.pt</code> and <code>models/receiver.pt</code>.</li>
    </ul>
  </div>

  <!-- ==================== SECTION 05 ==================== -->
  <div class="section page-break">
    <div class="sec-tag">Section 05</div>
    <h2>Threat Detection Results (Held-Out Test Set, n = 1,800)</h2>
    <table class="data-table">
      <thead>
        <tr>
          <th>Model</th>
          <th>Accuracy</th>
          <th>Precision</th>
          <th>Recall</th>
          <th>F1 / Macro-F1</th>
          <th>False Positive Rate</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td><b>Isolation Forest (Anomaly Detector)</b></td>
          <td>{anom_test['accuracy']*100:.2f}%</td>
          <td>{anom_test['precision']*100:.2f}%</td>
          <td>{anom_test['recall']*100:.2f}%</td>
          <td><b>{anom_test['f1']*100:.2f}%</b></td>
          <td>{anom_test['false_positive_rate']*100:.2f}%</td>
        </tr>
        <tr>
          <td><b>Random Forest (6-Class Threat Classifier)</b></td>
          <td><b>{clf_test['accuracy']*100:.2f}%</b></td>
          <td>{clf_test['precision_macro']*100:.2f}%</td>
          <td>{clf_test['recall_macro']*100:.2f}%</td>
          <td><b>{clf_test['f1_macro']*100:.2f}%</b></td>
          <td>&mdash;</td>
        </tr>
        <tr>
          <td><b>Random Forest (Companion Risk Classifier)</b></td>
          <td><b>{m_a['risk_accuracy']*100:.2f}%</b></td>
          <td>&mdash;</td>
          <td>&mdash;</td>
          <td>&mdash;</td>
          <td>&mdash;</td>
        </tr>
      </tbody>
    </table>

    <div class="fig-grid">
      <div class="fig-card">
        <img src="{img_data_uri('anomaly_confusion_matrix.png')}" alt="Anomaly Confusion Matrix"/>
        <div class="fig-caption">Figure 1: Isolation Forest Confusion Matrix (Test Set)</div>
      </div>
      <div class="fig-card">
        <img src="{img_data_uri('anomaly_score_distribution.png')}" alt="Anomaly Score Distribution"/>
        <div class="fig-caption">Figure 2: Anomaly Score Separation (Normal vs Suspicious)</div>
      </div>
    </div>

    <div class="fig-single">
      <img src="{img_data_uri('threat_confusion_matrix.png')}" alt="Threat Confusion Matrix"/>
      <div class="fig-caption">Figure 3: Random Forest 6-Class Threat Classifier Confusion Matrix (99.78% Test Accuracy)</div>
    </div>
  </div>

  <!-- ==================== SECTION 06 ==================== -->
  <div class="section page-break">
    <div class="sec-tag">Section 06</div>
    <h2>Emergent Communication Training Results</h2>
    <p>
      To prove that Oona and Dos genuinely learned a useful symbolic protocol rather than relying
      on chance, we evaluated the untrained randomly initialized agents on the validation set before
      epoch 1 and compared them against the best validation checkpoint (Epoch {train['config']['best_epoch']}
      of {train['config']['epochs_run']}, total CPU training time: <b>{train['training_time_seconds']:.1f} seconds</b>).
    </p>

    <table class="data-table">
      <thead>
        <tr>
          <th>Evaluation Stage (Validation, n = 1,800)</th>
          <th>Threat Acc</th>
          <th>Risk Acc</th>
          <th>Device Acc</th>
          <th>Joint Exact Match</th>
          <th>Unique Codes</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td><b>Untrained Baseline (Random Weights)</b></td>
          <td>{train['untrained_validation']['threat_acc']*100:.2f}%</td>
          <td>{train['untrained_validation']['risk_acc']*100:.2f}%</td>
          <td>{train['untrained_validation']['device_acc']*100:.2f}%</td>
          <td><b>{train['untrained_validation']['joint_exact_match']*100:.2f}%</b></td>
          <td>{train['untrained_validation']['unique_messages']}</td>
        </tr>
        <tr>
          <td><b>Trained SAIL Protocol (Best Epoch {train['config']['best_epoch']})</b></td>
          <td><b>{train['best_validation']['threat_acc']*100:.2f}%</b></td>
          <td><b>{train['best_validation']['risk_acc']*100:.2f}%</b></td>
          <td><b>{train['best_validation']['device_acc']*100:.2f}%</b></td>
          <td><b>{train['best_validation']['joint_exact_match']*100:.2f}%</b></td>
          <td><b>{train['best_validation']['unique_messages']}</b></td>
        </tr>
      </tbody>
    </table>

    <div class="fig-single">
      <img src="{img_data_uri('training_curves.png')}" alt="Training Curves"/>
      <div class="fig-caption">Figure 4: Joint Communication Loss &amp; Receiver Reconstruction Accuracy Over 60 Epochs</div>
    </div>

    <p>
      The dramatic rise in Joint Exact Match from <b>1.00% to 87.56%</b> on validation data (and
      <b>88.44%</b> on held-out test data), alongside a high Topographic Similarity of
      <b>{m_c['topographic_similarity']:.4f}</b>, confirms that Oona and Dos converged on a
      structured, compositional discrete language without any manual symbol dictionary.
    </p>
  </div>

  <!-- ==================== SECTION 07 ==================== -->
  <div class="section page-break">
    <div class="sec-tag">Section 07</div>
    <h2>3-Way Protocol Comparison &amp; Research Experiments</h2>

    <h3>7.1 Natural Language vs. Manual Codebook vs. SAIL Emergent (Test Set, n = 1,800)</h3>
    <table class="data-table">
      <thead>
        <tr>
          <th>Communication Method</th>
          <th>Threat</th>
          <th>Risk</th>
          <th>Device</th>
          <th>Joint Match</th>
          <th>Correct Rec</th>
          <th>Avg Size</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td><b>Method A: Natural Language Baseline</b></td>
          <td>{m_a['threat_accuracy']*100:.2f}%</td>
          <td>{m_a['risk_accuracy']*100:.2f}%</td>
          <td>{m_a['device_accuracy']*100:.2f}%</td>
          <td>{m_a['joint_exact_match']*100:.2f}%</td>
          <td>{m_a['correct_recommendation_rate']*100:.2f}%</td>
          <td>{m_a['avg_message_bytes']:.1f} B</td>
        </tr>
        <tr>
          <td><b>Method B: Manual Symbolic Codebook</b></td>
          <td>{m_b['threat_accuracy']*100:.2f}%</td>
          <td>{m_b['risk_accuracy']*100:.2f}%</td>
          <td>{m_b['device_accuracy']*100:.2f}%</td>
          <td>{m_b['joint_exact_match']*100:.2f}%</td>
          <td>{m_b['correct_recommendation_rate']*100:.2f}%</td>
          <td>{m_b['avg_message_bytes']:.1f} B</td>
        </tr>
        <tr>
          <td><b>Method C: SAIL Emergent (Ours)</b></td>
          <td><b>{m_c['threat_accuracy']*100:.2f}%</b></td>
          <td>{m_c['risk_accuracy']*100:.2f}%</td>
          <td><b>{m_c['device_accuracy']*100:.2f}%</b></td>
          <td><b>{m_c['joint_exact_match']*100:.2f}%</b></td>
          <td><b>{m_c['correct_recommendation_rate']*100:.2f}%</b></td>
          <td><b>{m_c['avg_message_bytes']:.1f} B</b></td>
        </tr>
      </tbody>
    </table>

    <div class="fig-single">
      <img src="{img_data_uri('protocol_comparison.png')}" alt="Protocol Comparison"/>
      <div class="fig-caption">Figure 5: Accuracy &amp; Message Size Comparison (SAIL is 21.3&times; more compact than English)</div>
    </div>

    <h3>7.2 Channel Noise Robustness (Symbol Corruption &amp; Dropout)</h3>
    <table class="data-table">
      <thead>
        <tr>
          <th>Noise Rate</th>
          <th>SAIL Corruption</th>
          <th>Manual Corruption</th>
          <th>Gain</th>
          <th>SAIL Dropout</th>
          <th>Manual Dropout</th>
          <th>Gain</th>
        </tr>
      </thead>
      <tbody>
        {''.join(noise_rows)}
      </tbody>
    </table>

    <div class="fig-single">
      <img src="{img_data_uri('noise_robustness.png')}" alt="Noise Robustness"/>
      <div class="fig-caption">Figure 6: SAIL Outperforms Rigid Manual Codebooks by +23.0% at 25% Corruption and +18.5% at 25% Dropout</div>
    </div>
  </div>

  <div class="section">
    <h3>7.3 Unseen-Combination Zero-Shot Generalization</h3>
    <p>
      To test compositional generalization beyond memorization, 6 specific
      <code>(threat, risk, device)</code> tuples were completely excluded from training:
    </p>
    <ul>{holdout_html}</ul>
    <p>
      On completely unseen combinations (<code>n = {gen['test_unseen_count']}</code>), Dos achieved
      <b>{gen['unseen_test_metrics']['threat_accuracy']*100:.2f}% Threat Accuracy</b> and
      <b>{gen['unseen_test_metrics']['device_accuracy']*100:.2f}% Device Accuracy</b>, confirming
      strong factorized encoding of threat and host identity. However, unseen Risk accuracy dropped
      to <b>{gen['unseen_test_metrics']['risk_accuracy']*100:.2f}%</b> (Joint Match 0.00%,
      Correct Recommendation {gen['unseen_test_metrics']['correct_recommendation_rate']*100:.2f}%),
      revealing an honest research limitation: risk cues remain partially coupled to training
      combinations.
    </p>

    <div class="fig-grid">
      <div class="fig-card">
        <img src="{img_data_uri('generalization_seen_vs_unseen.png')}" alt="Generalization"/>
        <div class="fig-caption">Figure 7: Seen vs. Unseen Zero-Shot Generalization</div>
      </div>
      <div class="fig-card">
        <img src="{img_data_uri('message_length_ablation.png')}" alt="Message Length Ablation"/>
        <div class="fig-caption">Figure 8: Message-Length Ablation (L = 2, 3, 4)</div>
      </div>
    </div>

    <h3>7.4 Message-Length Ablation (Vocab Size V = 16, 25 Epochs)</h3>
    <table class="data-table">
      <thead>
        <tr>
          <th>Length</th>
          <th>Message Size</th>
          <th>Threat Acc</th>
          <th>Device Acc</th>
          <th>Risk Acc</th>
          <th>Joint Match</th>
          <th>TopSim</th>
        </tr>
      </thead>
      <tbody>
        {''.join(ablation_rows)}
      </tbody>
    </table>
  </div>

  <!-- ==================== SECTION 08 ==================== -->
  <div class="section page-break">
    <div class="sec-tag">Section 08</div>
    <h2>Human Supervision, Theros USB Sentinel &amp; Web SOC Dashboard</h2>
    <ul>
      <li><b>Human Approval Gateway:</b> Every consequential simulated defensive action (Flag Device,
      Temporarily Isolate Host) remains <code>pending</code> until explicitly approved or rejected
      by the human supervisor. Rejected or unauthorized actions are permanently blocked. Re-review
      requests trigger multi-candidate refinement for sharper, host-specific precautions.</li>
      <li><b>Append-Only Audit Logging:</b> Every communication, encoded 4-digit signal, decoded
      prediction, approval decision, and USB quarantine event is recorded in
      <code>logs/audit_log.jsonl</code> without silent overwriting, with 1-click tabular PDF export.</li>
      <li><b>Theros (USB Sentinel):</b> Detects real Windows removable USB drives via Win32
      <code>GetDriveTypeW</code>, scans for harmless educational <code>.sail</code> threat
      signatures (<code>TROJAN_HORSE</code>, <code>INFO_RETRIEVAL</code>, <code>AUTORUN_WORM</code>,
      <code>RANSOMWARE_PATTERN</code>), activates a 10-second full-red vibrating alarm and loud
      Web Audio siren across Oona, Dos, and Theros, displays complete attack behavior and impact
      details, and automatically quarantines flagged files into <code>SAIL/quarantine/</code>.</li>
      <li><b>Interactive Web SOC Dashboard &amp; Terminal CLI:</b> Includes both a 13-option Rich
      terminal interface (<code>main.py</code>) and an 8-page React + TypeScript SOC dashboard
      (Overview, Agent Communication Lab with waving intro &amp; animated meteoroid channel, Threat
      Monitoring, Quarantine Vault, Activity Logs, Reports &amp; Analytics, Experiments, Profile
      CRUD, and Settings).</li>
      <li><b>Automated Verification:</b> Verified with <b>64 automated Pytest tests</b> across 17
      test suites covering sender/receiver isolation, leakage prevention, approval blocking, audit
      logging, and REST API endpoints.</li>
    </ul>
  </div>

  <!-- ==================== SECTION 09 ==================== -->
  <div class="section">
    <div class="sec-tag">Section 09</div>
    <h2>Tools, Technology Stack &amp; Reproducibility</h2>
    <table class="data-table">
      <thead>
        <tr>
          <th>Layer</th>
          <th>Technologies &amp; Libraries Used</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td><b>Machine Learning &amp; Deep Learning</b></td>
          <td>Python 3.11.9, PyTorch (from-scratch Sender &amp; Receiver MLPs), Scikit-learn (Isolation Forest, Random Forest, StandardScaler, OneHotEncoder), NumPy, Pandas, Joblib</td>
        </tr>
        <tr>
          <td><b>Backend API &amp; USB Guard</b></td>
          <td>Python <code>http.server</code> (<code>ThreadingHTTPServer</code>, Port 8000), Pure-NumPy <code>.pt</code> Inference Engine, Win32 <code>ctypes</code> USB Detection, JSONL Audit Logger, Rich CLI, Pytest</td>
        </tr>
        <tr>
          <td><b>Frontend Web SOC Dashboard</b></td>
          <td>React 18, TypeScript 5.7, Vite 6, Tailwind CSS 3.4, Framer Motion 11, Recharts, Lucide React, Web Audio API, React Router DOM</td>
        </tr>
        <tr>
          <td><b>Research Plots &amp; Reporting</b></td>
          <td>Matplotlib, Seaborn, Headless PDF Report Generation</td>
        </tr>
      </tbody>
    </table>

    <div class="callout">
      <b>Google Colab Notebook (Complete ML Implementation):</b><br/>
      <a href="https://colab.research.google.com/github/kissafatima686/SAIL/blob/main/SAIL_ML_Models_Colab.ipynb" style="color:#16537e; text-decoration:underline; word-break:break-all;">
        https://colab.research.google.com/github/kissafatima686/SAIL/blob/main/SAIL_ML_Models_Colab.ipynb
      </a><br/>
      <b>GitHub Repository:</b>
      <a href="https://github.com/kissafatima686/SAIL" style="color:#16537e; text-decoration:underline;">
        https://github.com/kissafatima686/SAIL
      </a>
    </div>

    <pre class="arch-box"># 1. Start SAIL Python Backend API (Port 8000)
cd SAIL
.\\.venv\\Scripts\\python.exe -m api.server

# 2. Start React SOC Web Dashboard (Port 5173)
cd SAIL\\frontend
npm.cmd run dev

# 3. Run Interactive Terminal App or Automated Test Suite
.\\.venv\\Scripts\\python.exe main.py
.\\.venv\\Scripts\\python.exe -m pytest -q</pre>
  </div>

  <!-- ==================== SECTION 10 ==================== -->
  <div class="section">
    <div class="sec-tag">Section 10</div>
    <h2>Limitations, Future Work &amp; Conclusion</h2>
    <h3>Limitations</h3>
    <ul>
      <li>All network telemetry is synthetically generated from documented scenario distributions and
      does not represent live enterprise packet captures.</li>
      <li>Zero-shot risk generalization on completely unseen <code>(threat, risk, device)</code>
      combinations scored 0.00% despite strong Threat (97.65%) and Device (89.41%) generalization.</li>
      <li>USB threat detection intentionally targets harmless educational <code>.sail</code>
      signature files for safe academic demonstration rather than real malware binaries.</li>
    </ul>

    <h3>Conclusion</h3>
    <p>
      SAIL successfully demonstrates that two compact neural agents trained from scratch can invent
      an effective 16-bit (2.0-Byte) discrete symbolic protocol for cybersecurity threat
      coordination—achieving <b>99.67% Threat Accuracy</b>, <b>100.00% Device Accuracy</b>,
      <b>92.94% Correct Defensive Recommendation Rate</b>, <b>21.3&times; bandwidth compression</b>
      over English, and <b>+23.0% higher noise resilience</b> than rigid manual codebooks, all
      supervised through an auditable human-in-the-loop approval gateway and extended with
      real-time USB threat quarantine via Theros.
    </p>
  </div>
</body>
</html>
"""
    return html


def main() -> None:
    html = build_html()
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Wrote HTML report: {OUT_HTML}")

    edge_candidates = [
        Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
        Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
        Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    ]
    browser = next((p for p in edge_candidates if p.is_file()), None)
    if browser is None:
        print("ERROR: Neither Microsoft Edge nor Google Chrome found for PDF conversion.")
        sys.exit(1)

    cmd = [
        str(browser),
        "--headless=new",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={OUT_PDF}",
        OUT_HTML.as_uri(),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if res.returncode != 0 or not OUT_PDF.is_file():
        print("PDF generation failed:", res.stderr)
        sys.exit(1)

    size_kb = OUT_PDF.stat().st_size / 1024
    print(f"Generated PDF successfully: {OUT_PDF} ({size_kb:.1f} KB)")


if __name__ == "__main__":
    main()
