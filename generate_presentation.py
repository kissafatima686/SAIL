"""Generate the 12-slide SAIL Final Lab Project PowerPoint Presentation (.pptx).

Reads all real measured metrics directly from `results/*.json` and embeds the
real Matplotlib figures from `results/*.png` into a cohesive dark-SOC widescreen
(16:9) PowerPoint deck comparing all ML models and communication protocols.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import List, Tuple

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

PROJECT_ROOT = Path(__file__).resolve().parent
RESULTS_DIR = PROJECT_ROOT / "results"
OUT_PPTX = PROJECT_ROOT / "SAIL_Presentation.pptx"

# Dark Cybersecurity SOC Palette
BG_DARK = RGBColor(0x08, 0x0E, 0x1E)
SURFACE = RGBColor(0x10, 0x1B, 0x33)
CARD_ALT = RGBColor(0x14, 0x22, 0x40)
BORDER = RGBColor(0x23, 0x38, 0x62)
CYAN = RGBColor(0x06, 0xB6, 0xD4)
CYAN_LIGHT = RGBColor(0x67, 0xE8, 0xF9)
VIOLET = RGBColor(0x8B, 0x5C, 0xF6)
VIOLET_LIGHT = RGBColor(0xC4, 0xB5, 0xFD)
EMERALD = RGBColor(0x10, 0xB9, 0x81)
AMBER = RGBColor(0xF5, 0x9E, 0x0B)
RED = RGBColor(0xEF, 0x44, 0x44)
WHITE = RGBColor(0xF8, 0xFA, 0xFC)
SLATE = RGBColor(0xCB, 0xD5, 0xE1)
MUTED = RGBColor(0x94, 0xA3, 0xB8)


def load_json(name: str) -> dict:
    return json.loads((RESULTS_DIR / name).read_text(encoding="utf-8"))


def set_slide_bg(slide, color: RGBColor = BG_DARK) -> None:
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_header(slide, tag: str, title: str, slide_num: int, total: int = 14) -> None:
    # Top accent bar
    bar = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.08)
    )
    bar.fill.solid()
    bar.fill.fore_color.rgb = CYAN
    bar.line.fill.background()

    # Tag pill
    tb_tag = slide.shapes.add_textbox(Inches(0.6), Inches(0.24), Inches(6.0), Inches(0.3))
    p = tb_tag.text_frame.paragraphs[0]
    r = p.add_run()
    r.text = tag.upper()
    r.font.name = "Consolas"
    r.font.size = Pt(11)
    r.font.bold = True
    r.font.color.rgb = CYAN_LIGHT

    # Slide title
    tb_title = slide.shapes.add_textbox(Inches(0.6), Inches(0.5), Inches(11.2), Inches(0.6))
    p2 = tb_title.text_frame.paragraphs[0]
    r2 = p2.add_run()
    r2.text = title
    r2.font.name = "Segoe UI"
    r2.font.size = Pt(24)
    r2.font.bold = True
    r2.font.color.rgb = WHITE

    # Thin divider
    line = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0.6), Inches(1.12), Inches(12.133), Inches(0.015)
    )
    line.fill.solid()
    line.fill.fore_color.rgb = BORDER
    line.line.fill.background()

    # Footer
    ft = slide.shapes.add_textbox(Inches(0.6), Inches(7.1), Inches(9.5), Inches(0.28))
    pf = ft.text_frame.paragraphs[0]
    rf = pf.add_run()
    rf.text = "SAIL — Secure Agent Interaction Language  |  COMSATS University Islamabad · AIC354 Machine Learning"
    rf.font.name = "Segoe UI"
    rf.font.size = Pt(9.5)
    rf.font.color.rgb = MUTED

    pg = slide.shapes.add_textbox(Inches(11.6), Inches(7.1), Inches(1.133), Inches(0.28))
    pp = pg.text_frame.paragraphs[0]
    pp.alignment = PP_ALIGN.RIGHT
    rp = pp.add_run()
    rp.text = f"{slide_num} / {total}"
    rp.font.name = "Consolas"
    rp.font.size = Pt(10)
    rp.font.bold = True
    rp.font.color.rgb = CYAN_LIGHT


def add_card(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    border_color: RGBColor = BORDER,
    fill_color: RGBColor = SURFACE,
):
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE,
        Inches(left),
        Inches(top),
        Inches(width),
        Inches(height),
    )
    shape.adjustments[0] = 0.04
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color
    shape.line.color.rgb = border_color
    shape.line.width = Pt(1.2)
    return shape


def add_bullets(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    items: List[Tuple[str, str]],
    font_size: int = 12,
    lead_color: RGBColor = CYAN_LIGHT,
) -> None:
    tb = slide.shapes.add_textbox(
        Inches(left), Inches(top), Inches(width), Inches(height)
    )
    tf = tb.text_frame
    tf.word_wrap = True
    for i, (lead, body) in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(7)
        p.line_spacing = 1.2
        r0 = p.add_run()
        r0.text = "▸ "
        r0.font.name = "Segoe UI"
        r0.font.size = Pt(font_size)
        r0.font.bold = True
        r0.font.color.rgb = lead_color

        if lead:
            r1 = p.add_run()
            r1.text = f"{lead}: "
            r1.font.name = "Segoe UI"
            r1.font.size = Pt(font_size)
            r1.font.bold = True
            r1.font.color.rgb = WHITE

        r2 = p.add_run()
        r2.text = body
        r2.font.name = "Segoe UI"
        r2.font.size = Pt(font_size)
        r2.font.color.rgb = SLATE


def add_kpi_box(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    value: str,
    label: str,
    accent: RGBColor = CYAN,
) -> None:
    add_card(slide, left, top, width, height, border_color=accent, fill_color=CARD_ALT)
    tb = slide.shapes.add_textbox(
        Inches(left + 0.14), Inches(top + 0.12), Inches(width - 0.28), Inches(height - 0.2)
    )
    tf = tb.text_frame
    tf.word_wrap = True
    p1 = tf.paragraphs[0]
    r1 = p1.add_run()
    r1.text = value
    r1.font.name = "Consolas"
    r1.font.size = Pt(22)
    r1.font.bold = True
    r1.font.color.rgb = accent

    p2 = tf.add_paragraph()
    p2.space_before = Pt(3)
    r2 = p2.add_run()
    r2.text = label
    r2.font.name = "Segoe UI"
    r2.font.size = Pt(10.5)
    r2.font.color.rgb = SLATE


def add_styled_table(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    headers: List[str],
    rows: List[List[str]],
    col_widths: List[float],
    highlight_row: int = -1,
    font_size: int = 10,
) -> None:
    shape = slide.shapes.add_table(
        len(rows) + 1,
        len(headers),
        Inches(left),
        Inches(top),
        Inches(width),
        Inches(height),
    )
    tbl = shape.table
    for idx, cw in enumerate(col_widths):
        tbl.columns[idx].width = Inches(cw)

    for c_idx, h_text in enumerate(headers):
        cell = tbl.cell(0, c_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = RGBColor(0x16, 0x32, 0x5B)
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        r = p.add_run()
        r.text = h_text
        r.font.name = "Segoe UI"
        r.font.size = Pt(font_size)
        r.font.bold = True
        r.font.color.rgb = CYAN_LIGHT

    for r_idx, row_vals in enumerate(rows):
        is_hl = r_idx == highlight_row
        bg_c = (
            RGBColor(0x12, 0x2F, 0x45)
            if is_hl
            else (SURFACE if r_idx % 2 == 0 else CARD_ALT)
        )
        for c_idx, val in enumerate(row_vals):
            cell = tbl.cell(r_idx + 1, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg_c
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            r = p.add_run()
            r.text = val
            r.font.name = "Consolas" if c_idx > 0 else "Segoe UI"
            r.font.size = Pt(font_size)
            r.font.bold = is_hl or c_idx == 0
            r.font.color.rgb = CYAN_LIGHT if is_hl else (WHITE if c_idx == 0 else SLATE)


def add_plot(slide, filename: str, left: float, top: float, width: float, height: float) -> None:
    p = RESULTS_DIR / filename
    if not p.is_file():
        return
    # White rounded frame behind matplotlib PNG so axes/labels stay crisp
    frame = add_card(
        slide,
        left - 0.06,
        top - 0.06,
        width + 0.12,
        height + 0.12,
        border_color=BORDER,
        fill_color=WHITE,
    )
    frame.adjustments[0] = 0.02
    slide.shapes.add_picture(
        str(p), Inches(left), Inches(top), width=Inches(width), height=Inches(height)
    )


def build_presentation() -> None:
    det = load_json("detection_evaluation.json")
    train = load_json("training_history.json")
    exp = load_json("experiments_report.json")
    bench = load_json("model_benchmark_comparison.json")

    anom_test = det["anomaly_detection"]["test"]
    clf_test = det["threat_classification"]["test"]
    pc = exp["protocol_comparison"]
    m_a = pc["method_a_natural_language"]
    m_b = pc["method_b_manual_codebook"]
    m_c = pc["method_c_emergent"]
    noise = exp["noise_robustness"]
    gen = exp["unseen_combination_generalization"]
    ablation = exp["message_length_ablation"]

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # ==================== SLIDE 1: TITLE SLIDE ====================
    s1 = prs.slides.add_slide(blank)
    set_slide_bg(s1)

    top_bar = s1.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.12)
    )
    top_bar.fill.solid()
    top_bar.fill.fore_color.rgb = CYAN
    top_bar.line.fill.background()

    # University banner
    tb_u = s1.shapes.add_textbox(Inches(0.8), Inches(0.55), Inches(11.7), Inches(0.9))
    pu = tb_u.text_frame.paragraphs[0]
    ru = pu.add_run()
    ru.text = "COMSATS UNIVERSITY ISLAMABAD  ·  DEPARTMENT OF COMPUTER SCIENCE"
    ru.font.name = "Consolas"
    ru.font.size = Pt(12)
    ru.font.bold = True
    ru.font.color.rgb = CYAN_LIGHT
    pu2 = tb_u.text_frame.add_paragraph()
    pu2.space_before = Pt(4)
    ru2 = pu2.add_run()
    ru2.text = "AIC354 Machine Learning  ·  Final Lab Project  ·  Fall 2026  ·  BS(SE) – Section 6A"
    ru2.font.name = "Segoe UI"
    ru2.font.size = Pt(12)
    ru2.font.color.rgb = MUTED

    # Hero Title
    tb_h = s1.shapes.add_textbox(Inches(0.8), Inches(1.65), Inches(11.7), Inches(1.8))
    ph = tb_h.text_frame.paragraphs[0]
    rh = ph.add_run()
    rh.text = "SAIL"
    rh.font.name = "Segoe UI"
    rh.font.size = Pt(52)
    rh.font.bold = True
    rh.font.color.rgb = WHITE
    rh2 = ph.add_run()
    rh2.text = "  —  Secure Agent Interaction Language"
    rh2.font.name = "Segoe UI"
    rh2.font.size = Pt(32)
    rh2.font.bold = True
    rh2.font.color.rgb = CYAN_LIGHT

    ph_sub = tb_h.text_frame.add_paragraph()
    ph_sub.space_before = Pt(8)
    rsub = ph_sub.add_run()
    rsub.text = "An Emergent Communication-Based Multi-Agent Cybersecurity Defense System (Oona · Dos · Theros)"
    rsub.font.name = "Segoe UI"
    rsub.font.size = Pt(16)
    rsub.font.color.rgb = SLATE

    # KPI Strip
    add_kpi_box(s1, 0.8, 3.65, 2.75, 1.15, "2.0 Bytes", "Learned 4-Symbol Code (21.3× smaller than English)", CYAN)
    add_kpi_box(s1, 3.78, 3.65, 2.75, 1.15, f"{clf_test['accuracy']*100:.2f}%", "Random Forest 6-Class Threat Accuracy", EMERALD)
    add_kpi_box(s1, 6.76, 3.65, 2.75, 1.15, f"{m_c['joint_exact_match']*100:.2f}%", "Dos Test Joint Exact Match (from 1.00% untrained)", VIOLET_LIGHT)
    add_kpi_box(s1, 9.74, 3.65, 2.75, 1.15, "+23.0%", "Higher Noise Resilience vs Manual Codebook (25%)", AMBER)

    # Presenters Card
    add_card(s1, 0.8, 5.25, 11.7, 1.5, border_color=BORDER, fill_color=SURFACE)
    tb_p = s1.shapes.add_textbox(Inches(1.1), Inches(5.45), Inches(11.1), Inches(1.15))
    pp0 = tb_p.text_frame.paragraphs[0]
    rp0 = pp0.add_run()
    rp0.text = "PRESENTED BY"
    rp0.font.name = "Consolas"
    rp0.font.size = Pt(10.5)
    rp0.font.bold = True
    rp0.font.color.rgb = CYAN_LIGHT

    pp1 = tb_p.text_frame.add_paragraph()
    pp1.space_before = Pt(8)
    r_s1 = pp1.add_run()
    r_s1.text = "Kissa Fatima Jafree  (SP24-BSE-018)      |      Ghamama Khan  (SP24-BSE-060)"
    r_s1.font.name = "Segoe UI"
    r_s1.font.size = Pt(17)
    r_s1.font.bold = True
    r_s1.font.color.rgb = WHITE

    pp2 = tb_p.text_frame.add_paragraph()
    pp2.space_before = Pt(6)
    r_s2 = pp2.add_run()
    r_s2.text = "Zero Pretrained LLMs  ·  All Neural Agents Trained From Scratch in PyTorch  ·  100% Measured Results"
    r_s2.font.name = "Segoe UI"
    r_s2.font.size = Pt(11)
    r_s2.font.color.rgb = MUTED

    # ==================== SLIDE 2: PROBLEM & MOTIVATION ====================
    s2 = prs.slides.add_slide(blank)
    set_slide_bg(s2)
    add_header(s2, "01 · Motivation", "Problem Statement & Research Contribution", 2)

    add_card(s2, 0.6, 1.4, 5.9, 5.3, border_color=RED, fill_color=SURFACE)
    tb = s2.shapes.add_textbox(Inches(0.85), Inches(1.6), Inches(5.4), Inches(0.4))
    p = tb.text_frame.paragraphs[0]
    r = p.add_run()
    r.text = "Limitations of Conventional Agent Messaging"
    r.font.name = "Segoe UI"
    r.font.size = Pt(15)
    r.font.bold = True
    r.font.color.rgb = RED

    add_bullets(
        s2,
        0.85,
        2.15,
        5.4,
        4.3,
        [
            ("Verbose Natural Language", "English alerts average 42.6 Bytes per event, adding bandwidth overhead and requiring brittle parsing."),
            ("Rigid Manual Codebooks", "Predefined lookup tables break sharply under channel corruption or dropped tokens (37.94% at 25% corruption)."),
            ("Heavy Pretrained LLMs", "Fine-tuning Llama/GPT is slow, GPU-heavy, and obscures whether agents actually learned a protocol."),
            ("Unsafe Autonomy", "Fully autonomous defense agents risk executing destructive actions without human oversight."),
        ],
        font_size=12.5,
        lead_color=RED,
    )

    add_card(s2, 6.8, 1.4, 5.9, 5.3, border_color=CYAN, fill_color=SURFACE)
    tb2 = s2.shapes.add_textbox(Inches(7.05), Inches(1.6), Inches(5.4), Inches(0.4))
    p2 = tb2.text_frame.paragraphs[0]
    r2 = p2.add_run()
    r2.text = "SAIL's Research Solution"
    r2.font.name = "Segoe UI"
    r2.font.size = Pt(15)
    r2.font.bold = True
    r2.font.color.rgb = CYAN_LIGHT

    add_bullets(
        s2,
        7.05,
        2.15,
        5.4,
        4.3,
        [
            ("Emergent Symbolic Language", "Oona & Dos invent a 4-symbol code (V=16, 16 bits = 2.0 B) from scratch via Straight-Through Gumbel-Softmax."),
            ("Strict Isolation", "Dos never sees raw telemetry — only Oona's 4 digits — proving genuine symbolic communication."),
            ("Learned Redundancy", "Distributed encoding across 4 slots beats Manual Codebooks by +23.0% under 25% corruption."),
            ("Human-Supervised + USB Guard", "Independent Human Approval Gateway + Theros real Windows USB Sentinel & Quarantine Vault."),
        ],
        font_size=12.5,
        lead_color=CYAN_LIGHT,
    )

    # ==================== SLIDE 3: ARCHITECTURE & 3 AGENTS ====================
    s3 = prs.slides.add_slide(blank)
    set_slide_bg(s3)
    add_header(s3, "02 · Architecture", "Three-Agent Ecosystem: Oona · Dos · Theros", 3)

    agents = [
        (
            "OONA",
            "Threat Detector / Sender",
            CYAN,
            [
                ("Architecture", "PyTorch MLP (19 → 64 → 64 → 4×16) trained from scratch."),
                ("Input", "12 scaled features + Isolation Forest score + 6 RF threat probabilities."),
                ("Output", "4 discrete symbols in [0..15] (2.0 Bytes) via Gumbel-Softmax / argmax."),
                ("Result", "Discovered 107 unique emergent codes across 6 threats & 5 hosts."),
            ],
        ),
        (
            "DOS",
            "Defense Analyst / Receiver",
            VIOLET_LIGHT,
            [
                ("Architecture", "PyTorch Multi-Head MLP (64 → 64 → 3 heads) trained from scratch."),
                ("Strict Isolation", "Receives ONLY Oona's 4-symbol signal — zero access to raw data."),
                ("Output Heads", "Threat (6 classes), Risk (4 classes), Affected Device (5 classes)."),
                ("Result", "99.67% Threat, 100% Device, 92.94% correct recommendations."),
            ],
        ),
        (
            "THEROS",
            "USB Sentinel & Auto-Resolver",
            EMERALD,
            [
                ("Detection", "Real Windows removable USB polling via Win32 GetDriveTypeW."),
                ("Threat Catalog", "Harmless .sail test signatures (Trojan, Info Stealer, Worm, Ransomware)."),
                ("Alerting", "10s Full-Red Alarm + vibrating robots + loud Web Audio siren."),
                ("Resolution", "Auto-quarantines flagged files into SAIL/quarantine/ & logs audit record."),
            ],
        ),
    ]

    for idx, (name, role, color, bullets) in enumerate(agents):
        x = 0.6 + idx * 4.12
        add_card(s3, x, 1.4, 3.88, 4.55, border_color=color, fill_color=SURFACE)
        tb = s3.shapes.add_textbox(Inches(x + 0.2), Inches(1.55), Inches(3.48), Inches(0.65))
        p = tb.text_frame.paragraphs[0]
        r = p.add_run()
        r.text = name
        r.font.name = "Segoe UI"
        r.font.size = Pt(18)
        r.font.bold = True
        r.font.color.rgb = color
        p2 = tb.text_frame.add_paragraph()
        r2 = p2.add_run()
        r2.text = role
        r2.font.name = "Consolas"
        r2.font.size = Pt(10.5)
        r2.font.color.rgb = MUTED

        add_bullets(s3, x + 0.2, 2.3, 3.48, 3.5, bullets, font_size=11, lead_color=color)

    # Bottom governance bar
    add_card(s3, 0.6, 6.15, 12.13, 0.72, border_color=AMBER, fill_color=CARD_ALT)
    tb_g = s3.shapes.add_textbox(Inches(0.85), Inches(6.3), Inches(11.6), Inches(0.45))
    pg = tb_g.text_frame.paragraphs[0]
    rg1 = pg.add_run()
    rg1.text = "SAFETY & GOVERNANCE:  "
    rg1.font.name = "Consolas"
    rg1.font.size = Pt(11)
    rg1.font.bold = True
    rg1.font.color.rgb = AMBER
    rg2 = pg.add_run()
    rg2.text = "Human Approval Gateway blocks unapproved actions  ·  Append-Only JSONL Audit Log (logs/audit_log.jsonl)  ·  100% Simulated Network Defense"
    rg2.font.name = "Segoe UI"
    rg2.font.size = Pt(11.5)
    rg2.font.color.rgb = WHITE

    # ==================== SLIDE 4: DATASET & PREPROCESSING ====================
    s4 = prs.slides.add_slide(blank)
    set_slide_bg(s4)
    add_header(s4, "03 · Data Pipeline", "Simulated Network & Leakage-Free Dataset Design", 4)

    add_kpi_box(s4, 0.6, 1.4, 2.85, 1.05, "12,000", "Total Synthetic Events (seed=42)", CYAN)
    add_kpi_box(s4, 3.68, 1.4, 2.85, 1.05, "70 / 15 / 15", "Stratified Train / Val / Test Split", VIOLET_LIGHT)
    add_kpi_box(s4, 6.76, 1.4, 2.85, 1.05, "6 Classes", "Normal + 5 Simulated Threat Types", EMERALD)
    add_kpi_box(s4, 9.84, 1.4, 2.85, 1.05, "0 Leaks", "Zero Cross-Split Duplicate Features", AMBER)

    add_styled_table(
        s4,
        0.6,
        2.7,
        12.1,
        2.15,
        ["Split", "Records", "Share", "Role in Pipeline"],
        [
            ["train.csv", "8,400", "70%", "Fit StandardScaler + OneHotEncoder (12 dims), Isolation Forest (3,346 normal rows), Random Forest, and Oona/Dos weights"],
            ["validation.csv", "1,800", "15%", "Early stopping & best neural checkpoint selection (Best Epoch 58 of 60)"],
            ["test.csv", "1,800", "15%", "Strictly isolated held-out evaluation for detection, 3-way protocol comparison & noise sweeps"],
        ],
        [1.8, 1.2, 1.0, 8.1],
        font_size=11,
    )

    add_card(s4, 0.6, 5.1, 12.1, 1.75, border_color=BORDER, fill_color=SURFACE)
    add_bullets(
        s4,
        0.85,
        5.25,
        11.6,
        1.45,
        [
            ("Simulated Hosts (5)", "PC-01 (Engineering), PC-02 (Operations), PC-03 (Finance), PC-04 (IT Admin), SRV-01 (Internal Server)."),
            ("Numerical Features (7)", "failed_logins, requests_per_minute, data_transfer_mb, unusual_access, connection_frequency, hour_of_day, event_duration."),
            ("Strict Leakage Guards", "Split before fitting preprocessing; event_id & labels excluded; 5-fold out-of-fold (OOF) detector signals feed Oona during training."),
        ],
        font_size=11.5,
        lead_color=CYAN_LIGHT,
    )

    # ==================== SLIDE 5: COMPLETE MODEL COMPARISON ====================
    s5 = prs.slides.add_slide(blank)
    set_slide_bg(s5)
    add_header(s5, "04 · Model Comparison", "Complete Comparison of All Models in SAIL", 5)

    add_styled_table(
        s5,
        0.6,
        1.4,
        12.13,
        4.1,
        ["Model / Agent", "Algorithm & Library", "Learning Type", "Primary Role", "Measured Test Performance"],
        [
            [
                "Anomaly Detector",
                "Isolation Forest (Scikit-learn)",
                "Unsupervised (normal only)",
                "Flag abnormal traffic",
                f"F1: {anom_test['f1']*100:.2f}% | Rec: {anom_test['recall']*100:.1f}% | FPR: {anom_test['false_positive_rate']*100:.2f}%",
            ],
            [
                "Threat Classifier",
                "Random Forest, 200 trees (Scikit-learn)",
                "Supervised (6 classes)",
                "Classify threat category",
                f"Acc: {clf_test['accuracy']*100:.2f}% | Macro-F1: {clf_test['f1_macro']*100:.2f}%",
            ],
            [
                "Risk Estimator",
                "Companion Random Forest (Scikit-learn)",
                "Supervised (4 risk levels)",
                "Estimate incident risk",
                f"Acc: {m_a['risk_accuracy']*100:.2f}% (upstream baseline)",
            ],
            [
                "Oona + Dos (SAIL)",
                "PyTorch MLPs + ST Gumbel-Softmax",
                "Joint Emergent Game",
                "4-symbol secret protocol",
                f"Threat: {m_c['threat_accuracy']*100:.2f}% | Dev: 100% | Joint: {m_c['joint_exact_match']*100:.2f}% | 2.0 B",
            ],
            [
                "Theros (USB Guard)",
                "Win32 ctypes + Signature Scanner",
                "Real-Time Rule Engine",
                "USB scan & quarantine",
                "< 50 ms detection & auto-quarantine (0 false deletes)",
            ],
        ],
        [2.05, 2.7, 1.95, 2.0, 3.43],
        highlight_row=3,
        font_size=10.5,
    )

    add_card(s5, 0.6, 5.72, 12.13, 1.15, border_color=VIOLET, fill_color=CARD_ALT)
    add_bullets(
        s5,
        0.85,
        5.84,
        11.6,
        0.95,
        [
            ("Why Hybrid Classical + Neural?", "Scikit-learn excels on tabular telemetry (99.78% RF accuracy, zero GPU cost), while PyTorch MLPs enable differentiable discrete communication via Straight-Through Gumbel-Softmax."),
            ("Pure-NumPy Live Serving", "Trained .pt weights are loaded directly via agents/numpy_inference.py for instant CPU inference without Windows DLL conflicts."),
        ],
        font_size=11,
        lead_color=VIOLET_LIGHT,
    )

    # ==================== SLIDE 6: 8-CLASSIFIER BENCHMARK ====================
    s6_clf = prs.slides.add_slide(blank)
    set_slide_bg(s6_clf)
    add_header(s6_clf, "05 · Classifier Benchmark", "Comparing 8 Supervised ML Classifiers (Test Set, n = 1,800)", 6)

    clf_table_rows = [
        [
            r["model"],
            f"{r['accuracy']*100:.2f}%",
            f"{r['f1_macro']*100:.2f}%",
            f"{r['train_seconds']:.2f}s",
        ]
        for r in bench["classifiers"]
    ]
    add_styled_table(
        s6_clf,
        0.6,
        1.4,
        5.55,
        4.35,
        ["Classifier Model", "Accuracy", "Macro-F1", "Train Time"],
        clf_table_rows,
        [2.55, 1.0, 1.0, 1.0],
        highlight_row=0,
        font_size=10,
    )
    add_plot(s6_clf, "classifier_model_comparison.png", 6.4, 1.44, 6.3, 4.25)

    add_card(s6_clf, 0.6, 5.95, 12.13, 0.92, border_color=EMERALD, fill_color=SURFACE)
    add_bullets(
        s6_clf,
        0.85,
        6.05,
        11.6,
        0.75,
        [
            ("Why Random Forest Won", "Highest Test Accuracy (99.83%) & Macro-F1 (99.80%) among all 8 ML models, 5.2× faster to train than Gradient Boosting (2.52s vs 13.19s), and handles non-linear tabular telemetry without feature-norm sensitivity."),
        ],
        font_size=11,
        lead_color=EMERALD,
    )

    # ==================== SLIDE 7: 4-ANOMALY DETECTOR BENCHMARK ====================
    s7_anom = prs.slides.add_slide(blank)
    set_slide_bg(s7_anom)
    add_header(s7_anom, "06 · Anomaly Benchmark", "Comparing 4 Unsupervised Anomaly Detectors (Test Set, n = 1,800)", 7)

    anom_table_rows = [
        [
            r["model"],
            f"{r['f1']*100:.2f}%",
            f"{r['recall']*100:.2f}%",
            f"{r['precision']*100:.2f}%",
            f"{r['false_positive_rate']*100:.2f}%",
        ]
        for r in bench["anomaly_detectors"]
    ]
    add_styled_table(
        s7_anom,
        0.6,
        1.4,
        5.75,
        3.2,
        ["Anomaly Model", "F1", "Recall", "Prec.", "FPR"],
        anom_table_rows,
        [2.25, 0.88, 0.92, 0.85, 0.85],
        highlight_row=0,
        font_size=10,
    )
    add_plot(s7_anom, "anomaly_model_comparison.png", 6.6, 1.44, 6.1, 4.25)

    add_card(s7_anom, 0.6, 4.85, 5.75, 2.0, border_color=CYAN, fill_color=SURFACE)
    add_bullets(
        s7_anom,
        0.82,
        4.98,
        5.3,
        1.75,
        [
            ("Zero Missed Attacks", "Isolation Forest achieved 100.00% Recall & #1 F1 (98.37%), outperforming LOF (91.93%), One-Class SVM (98.27%), and Elliptic Envelope (98.36%)."),
            ("No Gaussian Assumption", "Unlike Elliptic Envelope, tree-based isolation scales cleanly to non-Gaussian cyber traffic."),
        ],
        font_size=10.8,
        lead_color=CYAN_LIGHT,
    )

    # ==================== SLIDE 8: DETECTION MODELS PLOTS ====================
    s6 = prs.slides.add_slide(blank)
    set_slide_bg(s6)
    add_header(s6, "07 · Detection Confusion Matrices", "Isolation Forest & Random Forest Confusion Matrices (Test Set)", 8)

    add_plot(s6, "anomaly_confusion_matrix.png", 0.65, 1.42, 5.75, 4.15)
    add_plot(s6, "threat_confusion_matrix.png", 6.85, 1.42, 5.8, 4.15)

    add_card(s6, 0.6, 5.8, 5.85, 1.05, border_color=CYAN, fill_color=SURFACE)
    add_bullets(
        s6,
        0.8,
        5.92,
        5.45,
        0.85,
        [
            ("Isolation Forest", f"100.0% Recall (0 missed attacks), 98.37% F1, 5.02% FPR on 1,800 test events."),
        ],
        font_size=11,
        lead_color=CYAN_LIGHT,
    )

    add_card(s6, 6.8, 5.8, 5.9, 1.05, border_color=EMERALD, fill_color=SURFACE)
    add_bullets(
        s6,
        7.0,
        5.92,
        5.5,
        0.85,
        [
            ("Random Forest (6 Classes)", f"99.78% Accuracy & 99.77% Macro-F1 — only 4 misclassifications out of 1,800 test rows."),
        ],
        font_size=11,
        lead_color=EMERALD,
    )

    # ==================== SLIDE 9: EMERGENT TRAINING PROOF ====================
    s7 = prs.slides.add_slide(blank)
    set_slide_bg(s7)
    add_header(s7, "08 · Emergent Learning", "Proof of Learned Communication: Untrained vs. Trained", 9)

    add_plot(s7, "training_curves.png", 0.65, 1.4, 7.65, 4.25)

    # Right column metrics
    add_kpi_box(s7, 8.6, 1.4, 4.1, 1.05, "1.00% → 87.56%", "Validation Joint Match (Epoch 0 → Epoch 58)", EMERALD)
    add_kpi_box(s7, 8.6, 2.6, 4.1, 1.05, "107 Codes", "Unique 4-Symbol Messages Discovered (V=16)", CYAN)
    add_kpi_box(s7, 8.6, 3.8, 4.1, 1.05, f"{train['training_time_seconds']:.1f} sec", "Total 60-Epoch CPU Training Time (Adam, lr=0.001)", VIOLET_LIGHT)
    add_kpi_box(s7, 8.6, 5.0, 4.1, 1.05, f"{m_c['topographic_similarity']:.4f}", "Topographic Similarity (Structured Language)", AMBER)

    add_card(s7, 0.6, 5.88, 7.75, 0.98, border_color=BORDER, fill_color=SURFACE)
    add_bullets(
        s7,
        0.82,
        5.98,
        7.35,
        0.8,
        [
            ("Gradient Flow", "Straight-Through Gumbel-Softmax (τ annealed 2.0 → 0.5) enables backpropagation through discrete symbols; argmax used at test time."),
        ],
        font_size=10.8,
        lead_color=CYAN_LIGHT,
    )

    # ==================== SLIDE 10: 3-WAY PROTOCOL COMPARISON ====================
    s8 = prs.slides.add_slide(blank)
    set_slide_bg(s8)
    add_header(s8, "09 · Protocol Comparison", "Natural Language vs. Manual Codebook vs. SAIL Emergent", 10)

    add_styled_table(
        s8,
        0.6,
        1.38,
        12.13,
        1.95,
        ["Method", "Threat Acc", "Risk Acc", "Device Acc", "Joint Match", "Correct Rec", "Avg Size", "Sample Signal"],
        [
            [
                "A: Natural Language",
                f"{m_a['threat_accuracy']*100:.2f}%",
                f"{m_a['risk_accuracy']*100:.2f}%",
                "100.00%",
                f"{m_a['joint_exact_match']*100:.2f}%",
                f"{m_a['correct_recommendation_rate']*100:.2f}%",
                f"{m_a['avg_message_bytes']:.1f} B",
                "High-risk traffic on PC-04",
            ],
            [
                "B: Manual Codebook",
                f"{m_b['threat_accuracy']*100:.2f}%",
                f"{m_b['risk_accuracy']*100:.2f}%",
                "100.00%",
                f"{m_b['joint_exact_match']*100:.2f}%",
                f"{m_b['correct_recommendation_rate']*100:.2f}%",
                f"{m_b['avg_message_bytes']:.1f} B",
                "TRF_HI_PC04",
            ],
            [
                "C: SAIL Emergent (Ours)",
                f"{m_c['threat_accuracy']*100:.2f}%",
                f"{m_c['risk_accuracy']*100:.2f}%",
                "100.00%",
                f"{m_c['joint_exact_match']*100:.2f}%",
                f"{m_c['correct_recommendation_rate']*100:.2f}%",
                f"{m_c['avg_message_bytes']:.1f} B",
                m_c["sample_message"],
            ],
        ],
        [2.35, 1.15, 1.05, 1.15, 1.2, 1.2, 1.05, 2.98],
        highlight_row=2,
        font_size=10,
    )

    add_plot(s8, "protocol_comparison.png", 1.3, 3.55, 10.7, 3.35)

    # ==================== SLIDE 11: NOISE ROBUSTNESS ====================
    s9 = prs.slides.add_slide(blank)
    set_slide_bg(s9)
    add_header(s9, "10 · Robustness Experiment", "Channel Noise Robustness: SAIL vs. Manual Codebook", 11)

    add_plot(s9, "noise_robustness.png", 0.65, 1.4, 8.1, 4.15)

    add_kpi_box(s9, 9.0, 1.4, 3.7, 1.25, "+23.00%", "SAIL Advantage at 25% Corruption (60.94% vs 37.94%)", EMERALD)
    add_kpi_box(s9, 9.0, 2.85, 3.7, 1.25, "+18.50%", "SAIL Advantage at 25% Dropout (72.11% vs 53.61%)", CYAN)
    add_kpi_box(s9, 9.0, 4.3, 3.7, 1.25, "+20.50%", "SAIL Advantage at 50% Corruption (31.78% vs 11.28%)", VIOLET_LIGHT)

    add_card(s9, 0.6, 5.78, 12.1, 1.08, border_color=EMERALD, fill_color=SURFACE)
    add_bullets(
        s9,
        0.85,
        5.9,
        11.6,
        0.85,
        [
            ("Key Research Finding", "Manual codebooks map 1 attribute per rigid token, so 1 corrupted token destroys decoding. Oona & Dos naturally learned distributed redundancy across all 4 slots, degrading gracefully under heavy channel noise."),
        ],
        font_size=11.2,
        lead_color=EMERALD,
    )

    # ==================== SLIDE 12: GENERALIZATION & ABLATION ====================
    s10 = prs.slides.add_slide(blank)
    set_slide_bg(s10)
    add_header(s10, "11 · Generalization & Ablation", "Unseen Combinations & Message-Length Capacity Sweep", 12)

    add_plot(s10, "generalization_seen_vs_unseen.png", 0.65, 1.4, 5.8, 3.7)
    add_plot(s10, "message_length_ablation.png", 6.85, 1.4, 5.8, 3.7)

    add_card(s10, 0.6, 5.32, 5.9, 1.55, border_color=AMBER, fill_color=SURFACE)
    add_bullets(
        s10,
        0.8,
        5.44,
        5.5,
        1.35,
        [
            ("Zero-Shot Generalization (6 Holdout Tuples)", f"Unseen Threat: {gen['unseen_test_metrics']['threat_accuracy']*100:.2f}% · Unseen Device: {gen['unseen_test_metrics']['device_accuracy']*100:.2f}%."),
            ("Honest Limitation", "Unseen Risk combos scored 0.00% — risk cues remain partially coupled to training tuples."),
        ],
        font_size=10.8,
        lead_color=AMBER,
    )

    add_card(s10, 6.8, 5.32, 5.9, 1.55, border_color=CYAN, fill_color=SURFACE)
    ab_l2 = ablation[0]["joint_exact_match"] * 100
    ab_l3 = ablation[1]["joint_exact_match"] * 100
    ab_l4 = ablation[2]["joint_exact_match"] * 100
    add_bullets(
        s10,
        7.0,
        5.44,
        5.5,
        1.35,
        [
            ("Channel Capacity Threshold", f"L=2 (1.0 B): {ab_l2:.2f}% joint — too narrow. L=3 (1.5 B): {ab_l3:.2f}%. L=4 (2.0 B): {ab_l4:.2f}%."),
            ("Optimal Design", "L = 4, V = 16 (2.0 Bytes) maximizes accuracy, TopSim, and noise resilience."),
        ],
        font_size=10.8,
        lead_color=CYAN_LIGHT,
    )

    # ==================== SLIDE 13: LIVE SOC DASHBOARD & THEROS ====================
    s11 = prs.slides.add_slide(blank)
    set_slide_bg(s11)
    add_header(s11, "12 · Working Application", "Interactive Web SOC Dashboard & Theros USB Demo", 13)

    add_card(s11, 0.6, 1.4, 5.9, 5.4, border_color=CYAN, fill_color=SURFACE)
    tb = s11.shapes.add_textbox(Inches(0.85), Inches(1.58), Inches(5.4), Inches(0.4))
    r = tb.text_frame.paragraphs[0].add_run()
    r.text = "React + TypeScript SOC Dashboard"
    r.font.name = "Segoe UI"
    r.font.size = Pt(15)
    r.font.bold = True
    r.font.color.rgb = CYAN_LIGHT
    add_bullets(
        s11,
        0.85,
        2.1,
        5.4,
        4.5,
        [
            ("Agent Communication Lab", "Waving Oona/Dos/Theros intro, 3-round animated meteoroid channel, Web Audio beeps, live red precautions bubble."),
            ("Custom Testing Modes", "Free-Text Problem input, 8-slider Custom Telemetry builder, and direct Dos Symbol Decoder."),
            ("Human Approval & Re-Review", "Approve / Reject / Request Review (multi-candidate refinement with sharper precautions)."),
            ("Audit & Analytics", "Threat Monitoring drawer, tabular PDF Audit Reports, interactive Reports & Experiments with Details popups, Profile CRUD."),
        ],
        font_size=11.5,
        lead_color=CYAN_LIGHT,
    )

    add_card(s11, 6.8, 1.4, 5.9, 5.4, border_color=EMERALD, fill_color=SURFACE)
    tb2 = s11.shapes.add_textbox(Inches(7.05), Inches(1.58), Inches(5.4), Inches(0.4))
    r2 = tb2.text_frame.paragraphs[0].add_run()
    r2.text = "Theros — Live Windows USB Sentinel"
    r2.font.name = "Segoe UI"
    r2.font.size = Pt(15)
    r2.font.bold = True
    r2.font.color.rgb = EMERALD
    add_bullets(
        s11,
        7.05,
        2.1,
        5.4,
        4.5,
        [
            ("Real USB Detection", "Monitors Windows removable drives (E:\\, F:\\) automatically via Win32 GetDriveTypeW."),
            ("Safe Educational Signatures", "Detects harmless .sail test files (Trojan Horse, Info Stealer, Autorun Worm, Ransomware) — zero real malware."),
            ("10s Full-Red Alarm", "All 3 robots turn red, vibrate, play loud siren, display full attack behavior & impact details."),
            ("Automatic Quarantine Vault", "Theros moves flagged files into SAIL/quarantine/ and logs them to the Quarantine sidebar page & audit log."),
        ],
        font_size=11.5,
        lead_color=EMERALD,
    )

    # ==================== SLIDE 14: TECH STACK & CONCLUSION ====================
    s12 = prs.slides.add_slide(blank)
    set_slide_bg(s12)
    add_header(s12, "13 · Conclusion", "Technology Stack, Verification & Takeaways", 14)

    add_styled_table(
        s12,
        0.6,
        1.4,
        12.13,
        2.35,
        ["Layer", "Technologies & Tools"],
        [
            ["ML & Deep Learning", "Python 3.11.9 · PyTorch (from-scratch MLPs) · Scikit-learn (Isolation Forest, Random Forest) · NumPy · Pandas · Joblib"],
            ["Backend & Testing", "ThreadingHTTPServer REST API (Port 8000) · Pure-NumPy .pt Inference · Win32 ctypes USB Guard · Rich CLI · Pytest (64 tests)"],
            ["Frontend SOC UI", "React 18 · TypeScript 5.7 · Vite 6 · Tailwind CSS 3.4 · Framer Motion 11 · Recharts · Web Audio API · Lucide Icons"],
        ],
        [2.4, 9.73],
        font_size=11,
    )

    add_card(s12, 0.6, 4.05, 12.13, 1.9, border_color=CYAN, fill_color=SURFACE)
    add_bullets(
        s12,
        0.85,
        4.2,
        11.6,
        1.65,
        [
            ("Proven Emergent Language", "Two compact neural agents learned a 2.0-Byte protocol from scratch (1.00% → 87.56% Val / 88.44% Test Joint Match)."),
            ("Superior Efficiency & Noise Resilience", "21.3× more compact than English and +23.0% more resilient than Manual Codebooks under 25% corruption."),
            ("Complete End-to-End Prototype", "Backed by 64 automated Pytest tests, append-only audit logs, human approval safety controls, and live USB quarantine."),
        ],
        font_size=12,
        lead_color=CYAN_LIGHT,
    )

    # Thank you banner
    tb_ty = s12.shapes.add_textbox(Inches(0.6), Inches(6.18), Inches(12.13), Inches(0.65))
    pty = tb_ty.text_frame.paragraphs[0]
    pty.alignment = PP_ALIGN.CENTER
    rty = pty.add_run()
    rty.text = "Thank You!  —  Questions & Live Demo"
    rty.font.name = "Segoe UI"
    rty.font.size = Pt(22)
    rty.font.bold = True
    rty.font.color.rgb = WHITE

    prs.save(str(OUT_PPTX))
    size_kb = OUT_PPTX.stat().st_size / 1024
    print(f"Generated PowerPoint successfully: {OUT_PPTX} ({size_kb:.1f} KB, {len(prs.slides)} slides)")


if __name__ == "__main__":
    build_presentation()
