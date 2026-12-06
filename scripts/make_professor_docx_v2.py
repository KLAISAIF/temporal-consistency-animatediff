"""
Improved professor update report — Version 2
Styled with: colored section headings, navy/white tables, alternating row shading,
agreement color coding, key-findings callout, running header, and page-number footer.
"""
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
FIGURES = REPORTS / "figures"
OUTPUT = REPORTS / "professor_update_v2.docx"

# ── Colour palette ──────────────────────────────────────────────────────────────
NAVY_HEX   = "1F3864"
NAVY_RGB   = RGBColor(0x1F, 0x38, 0x64)
SKY_HEX    = "D6E4F0"
SKY_RGB    = RGBColor(0xD6, 0xE4, 0xF0)
STRIPE_HEX = "F5F8FC"
WHITE_HEX  = "FFFFFF"
WHITE_RGB  = RGBColor(0xFF, 0xFF, 0xFF)
GREEN_HEX  = "E2EFDA"   # good agreement
AMBER_HEX  = "FFF2CC"   # partial agreement
RED_HEX    = "FCE4D6"   # disagreement
GRAY_RGB   = RGBColor(0x55, 0x55, 0x55)
LGRAY_RGB  = RGBColor(0x90, 0x90, 0x90)


# ── XML helpers ─────────────────────────────────────────────────────────────────

def _set_cell_bg(cell, hex_color: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    for old in tcPr.findall(qn("w:shd")):
        tcPr.remove(old)
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tcPr.append(shd)


def _cell_margins(cell, top=60, bottom=60, left=100, right=100) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        tcMar.append(el)
    tcPr.append(tcMar)


def _para_bottom_border(para, color: str = "1F3864", size: str = "12") -> None:
    pPr = para._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    b = OxmlElement("w:bottom")
    b.set(qn("w:val"), "single")
    b.set(qn("w:sz"), size)
    b.set(qn("w:space"), "1")
    b.set(qn("w:color"), color)
    pBdr.append(b)
    pPr.append(pBdr)


def _add_footer_page_numbers(document: Document) -> None:
    section = document.sections[-1]
    footer = section.footer
    p = footer.paragraphs[0]
    p.clear()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    def _field_run(instr: str) -> OxmlElement:
        r = OxmlElement("w:r")
        rpr = OxmlElement("w:rPr")
        sz = OxmlElement("w:sz"); sz.set(qn("w:val"), "18")
        col = OxmlElement("w:color"); col.set(qn("w:val"), "909090")
        rpr.append(sz); rpr.append(col)
        r.append(rpr)
        fc1 = OxmlElement("w:fldChar"); fc1.set(qn("w:fldCharType"), "begin")
        it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = f" {instr} "
        fc2 = OxmlElement("w:fldChar"); fc2.set(qn("w:fldCharType"), "separate")
        fc3 = OxmlElement("w:fldChar"); fc3.set(qn("w:fldCharType"), "end")
        r.append(fc1); r.append(it); r.append(fc2); r.append(fc3)
        return r

    def _text_run(text: str) -> OxmlElement:
        r = OxmlElement("w:r")
        rpr = OxmlElement("w:rPr")
        sz = OxmlElement("w:sz"); sz.set(qn("w:val"), "18")
        col = OxmlElement("w:color"); col.set(qn("w:val"), "909090")
        rpr.append(sz); rpr.append(col)
        r.append(rpr)
        t = OxmlElement("w:t"); t.set(qn("xml:space"), "preserve"); t.text = text
        r.append(t)
        return r

    p._p.append(_text_run("Page "))
    p._p.append(_field_run("PAGE"))
    p._p.append(_text_run(" of "))
    p._p.append(_field_run("NUMPAGES"))


def _add_running_header(document: Document, text: str) -> None:
    section = document.sections[-1]
    header = section.header
    p = header.paragraphs[0]
    p.clear()
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = p.add_run(text)
    run.font.size = Pt(8.5)
    run.font.color.rgb = LGRAY_RGB
    run.italic = True
    _para_bottom_border(p, color="CCCCCC", size="6")


# ── Building blocks ─────────────────────────────────────────────────────────────

def section_heading(document: Document, number: str, title: str) -> None:
    p = document.add_paragraph()
    p.paragraph_format.space_before = Pt(16)
    p.paragraph_format.space_after  = Pt(6)
    r1 = p.add_run(f"{number}   ")
    r1.font.size = Pt(13); r1.font.bold = True; r1.font.color.rgb = NAVY_RGB
    r2 = p.add_run(title.upper())
    r2.font.size = Pt(13); r2.font.bold = True; r2.font.color.rgb = NAVY_RGB
    _para_bottom_border(p, color=NAVY_HEX, size="14")


def callout_box(document: Document, headline: str, bullets: list[str]) -> None:
    table = document.add_table(rows=1, cols=1)
    table.style = "Table Grid"
    cell = table.rows[0].cells[0]
    _set_cell_bg(cell, SKY_HEX)
    _cell_margins(cell, top=100, bottom=100, left=160, right=160)

    p0 = cell.paragraphs[0]
    p0.clear()
    r0 = p0.add_run(headline)
    r0.font.bold = True; r0.font.size = Pt(11); r0.font.color.rgb = NAVY_RGB
    p0.paragraph_format.space_after = Pt(4)

    for item in bullets:
        pb = cell.add_paragraph()
        rb = pb.add_run(f"  ●  {item}")
        rb.font.size = Pt(9.5); rb.font.color.rgb = GRAY_RGB
        pb.paragraph_format.space_after = Pt(2)

    document.add_paragraph().paragraph_format.space_after = Pt(2)


def styled_table(document: Document, dataframe: pd.DataFrame,
                 columns: list[str], headers: list[str]) -> None:
    t = document.add_table(rows=1, cols=len(columns))
    t.style = "Table Grid"
    # header row
    for idx, hdr in enumerate(headers):
        cell = t.rows[0].cells[idx]
        _set_cell_bg(cell, NAVY_HEX)
        _cell_margins(cell)
        p = cell.paragraphs[0]; p.clear()
        r = p.add_run(hdr)
        r.font.bold = True; r.font.color.rgb = WHITE_RGB; r.font.size = Pt(9)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    # data rows
    for row_i, (_, row) in enumerate(dataframe.iterrows()):
        cells = t.add_row().cells
        bg = STRIPE_HEX if row_i % 2 == 1 else WHITE_HEX
        for idx, col in enumerate(columns):
            _set_cell_bg(cells[idx], bg)
            _cell_margins(cells[idx])
            p = cells[idx].paragraphs[0]; p.clear()
            val = row[col]
            text = f"{val:.3f}" if isinstance(val, float) else str(val)
            r = p.add_run(text)
            r.font.size = Pt(9)
            if idx == 0:
                r.font.bold = True


def agreement_table(document: Document, dataframe: pd.DataFrame) -> None:
    t = document.add_table(rows=1, cols=3)
    t.style = "Table Grid"
    for idx, hdr in enumerate(["Video", "Human Observation", "Agreement"]):
        cell = t.rows[0].cells[idx]
        _set_cell_bg(cell, NAVY_HEX)
        _cell_margins(cell)
        p = cell.paragraphs[0]; p.clear()
        r = p.add_run(hdr)
        r.font.bold = True; r.font.color.rgb = WHITE_RGB; r.font.size = Pt(9)

    for _, row in dataframe.iterrows():
        agr = str(row["metric_agreement"]).lower()
        if "good agreement" in agr:
            bg = GREEN_HEX
        elif "partial" in agr:
            bg = AMBER_HEX
        else:
            bg = RED_HEX
        cells = t.add_row().cells
        for cell in cells:
            _set_cell_bg(cell, bg)
            _cell_margins(cell)
        for idx, col in enumerate(["prompt_id", "human_notes", "metric_agreement"]):
            p = cells[idx].paragraphs[0]; p.clear()
            r = p.add_run(str(row[col]))
            r.font.size = Pt(8.5)
            if idx == 0:
                r.font.bold = True; r.font.color.rgb = NAVY_RGB


def table_caption(document: Document, text: str) -> None:
    p = document.add_paragraph()
    r = p.add_run(text)
    r.italic = True; r.font.size = Pt(9); r.font.color.rgb = GRAY_RGB
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after  = Pt(3)


def add_figure(document: Document, path: Path, caption: str) -> None:
    p_img = document.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p_img.add_run()
    run.add_picture(str(path), width=Inches(5.9))
    p_cap = document.add_paragraph()
    r = p_cap.add_run(caption)
    r.italic = True; r.font.size = Pt(8.5); r.font.color.rgb = LGRAY_RGB
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_after = Pt(14)


def add_bullets(document: Document, items: list[str]) -> None:
    for item in items:
        p = document.add_paragraph(style="List Bullet")
        r = p.add_run(item)
        r.font.size = Pt(10)
        p.paragraph_format.space_after = Pt(3)


def body_para(document: Document, text: str) -> None:
    p = document.add_paragraph(text)
    p.paragraph_format.space_after = Pt(6)
    for r in p.runs:
        r.font.size = Pt(10.5)


# ── Main ────────────────────────────────────────────────────────────────────────

def main() -> int:
    metrics     = pd.read_csv(ROOT / "metrics" / "baseline_summary.csv")
    metrics     = metrics[~metrics["prompt_id"].str.startswith("pilot_")].copy()
    annotations = pd.read_csv(ROOT / "annotations" / "human_vs_auto_comparison.csv")
    motion      = pd.read_csv(REPORTS / "aggregate_by_motion_type.csv")
    subject     = pd.read_csv(REPORTS / "aggregate_by_subject_type.csv")
    worst_flow  = pd.read_csv(REPORTS / "worst_10_by_flow_error.csv").head(6)
    worst_anchor= pd.read_csv(REPORTS / "worst_10_by_anchor_ssim.csv").head(6)

    doc = Document()

    # Page margins
    for sec in doc.sections:
        sec.top_margin    = Cm(2.5)
        sec.bottom_margin = Cm(2.5)
        sec.left_margin   = Cm(3.0)
        sec.right_margin  = Cm(2.8)

    # Base font
    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(10.5)

    # Running header + footer
    _add_running_header(doc, "Temporal Consistency in AnimateDiff  •  Baseline Results  •  2026-05-12")
    _add_footer_page_numbers(doc)

    # ── Cover ──────────────────────────────────────────────────────────────────
    doc.add_paragraph().paragraph_format.space_after = Pt(30)

    tp = doc.add_paragraph()
    tp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tr = tp.add_run("Temporal Consistency Evaluation\nin AnimateDiff")
    tr.font.size = Pt(26); tr.font.bold = True; tr.font.color.rgb = NAVY_RGB

    sp = doc.add_paragraph()
    sp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sr = sp.add_run("Baseline Results — Professor Progress Update")
    sr.font.size = Pt(13); sr.font.color.rgb = GRAY_RGB

    dp = doc.add_paragraph()
    dp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    dr = dp.add_run("May 12, 2026")
    dr.font.size = Pt(11); dr.font.color.rgb = LGRAY_RGB

    doc.add_paragraph().paragraph_format.space_after = Pt(6)
    hr = doc.add_paragraph()
    _para_bottom_border(hr, color=NAVY_HEX, size="20")
    hr.paragraph_format.space_after = Pt(20)

    # ── Key findings callout ───────────────────────────────────────────────────
    callout_box(doc, "KEY FINDINGS AT A GLANCE", [
        "Smooth camera motion is the most unstable condition (avg flow error 12.9 vs 5.6 for static).",
        "Animal subjects show the most structural deformation: body parts morph, tails appear and disappear.",
        "Automatic metrics agree with human judgment in ~54% of inspected cases — manual review is essential.",
        "The model handles static/low-motion scenes well but fails when foreground objects must stay consistent during motion.",
        "New failure category identified: Prompt Under-Motion (stable output despite a motion prompt).",
    ])

    # ── 1. Summary ────────────────────────────────────────────────────────────
    section_heading(doc, "1", "Summary")
    body_para(doc,
        "The baseline evaluation stage is complete. 36 AnimateDiff videos were generated from a balanced "
        "prompt battery covering three subject types, three motion types, and two prompt complexity levels. "
        "Five automatic temporal consistency metrics were computed for all 39 videos (including 3 pilot outputs). "
        "13 videos were then manually inspected to validate whether automatic rankings align with visible failures."
    )
    body_para(doc,
        "The central finding is that temporal failures cluster around foreground subject structure. "
        "Backgrounds tend to remain plausible and relatively static, while animal bodies, human limbs, "
        "beaks, tails, and sports equipment morph or appear and disappear across frames. "
        "Crucially, automatic metrics do not always capture what human inspection finds most jarring: "
        "the worst-scoring video by automatic metrics looks visually coherent to a human, while "
        "some moderate-scoring videos contain severe hallucinated objects."
    )

    # ── 2. Setup ──────────────────────────────────────────────────────────────
    section_heading(doc, "2", "Experimental Setup")
    add_bullets(doc, [
        "Model: AnimateDiff with fixed pretrained weights — epiCRealism base, motion adapter v1.5.2.",
        "Prompt battery: 36 prompts — 3 subject types × 3 motion types × 2 complexity levels × 2 prompts.",
        "Subject categories: human, animal, object/scene.",
        "Motion categories: static, smooth camera motion, dynamic action.",
        "Resolution: 512 × 512 pixels | 16 frames | 8 FPS | seed fixed per prompt for reproducibility.",
        "Metrics: SSIM (consecutive + anchor-to-first), LPIPS, CLIP prompt similarity, flow error proxy.",
        "Manual validation: 13 videos selected from automatic worst-performers and pilot set.",
    ])

    # ── 3. Metrics reference ──────────────────────────────────────────────────
    section_heading(doc, "3", "Metrics Reference")
    metric_df = pd.DataFrame([
        ["SSIM consecutive",     "Structural similarity between adjacent frames",        "High (near 1.0)"],
        ["SSIM anchor-to-first", "Long-term drift away from the opening frame",           "High (near 1.0)"],
        ["LPIPS consecutive",    "Perceptual change between adjacent frames (VGG-based)", "Low"],
        ["CLIP prompt sim.",     "Semantic match of each frame to the text prompt",       "High"],
        ["Flow error proxy",     "Motion predictability across adjacent frames (Farneback)","Low"],
    ], columns=["m", "meaning", "good"])
    table_caption(doc, "Table 1. Automatic metrics used in this study.")
    styled_table(doc, metric_df, ["m", "meaning", "good"],
                 ["Metric", "What it measures", "Good direction"])
    doc.add_paragraph()

    # ── 4. Quantitative results ───────────────────────────────────────────────
    section_heading(doc, "4", "Quantitative Results")
    body_para(doc,
        "Smooth camera motion is the most unstable motion type across all three instability measures. "
        "This is counterintuitive: dynamic action has objectively larger frame-to-frame movement, "
        "yet it scores better. Manual inspection (Section 7) reveals that the flow-error proxy "
        "overestimates instability for global camera motion while missing foreground object artifacts. "
        "Human subjects score best overall; animals are the most vulnerable subject category."
    )
    table_caption(doc, "Table 2. Average metrics by motion type (36 non-pilot videos).")
    styled_table(doc, motion,
                 ["motion_category", "ssim_anchor_mean", "lpips_consecutive_mean", "flow_error_proxy_mean"],
                 ["Motion Type", "Anchor SSIM ↑", "LPIPS ↓", "Flow Error ↓"])
    doc.add_paragraph()
    table_caption(doc, "Table 3. Average metrics by subject type.")
    styled_table(doc, subject,
                 ["subject_category", "ssim_anchor_mean", "lpips_consecutive_mean", "flow_error_proxy_mean"],
                 ["Subject Type", "Anchor SSIM ↑", "LPIPS ↓", "Flow Error ↓"])
    doc.add_paragraph()

    # ── 5. Figures ────────────────────────────────────────────────────────────
    doc.add_page_break()
    section_heading(doc, "5", "Figures")
    add_figure(doc, FIGURES / "avg_flow_error_by_motion_type.png",
               "Figure 1. Average optical-flow proxy error by motion type. Lower is better. "
               "Smooth camera motion produces 2.3× more error than static scenes.")
    add_figure(doc, FIGURES / "avg_anchor_ssim_by_motion_type.png",
               "Figure 2. Average anchor-to-first SSIM by motion type. Higher is better. "
               "Smooth camera motion shows the greatest long-term drift from frame 1.")
    add_figure(doc, FIGURES / "avg_flow_error_by_subject_type.png",
               "Figure 3. Average optical-flow proxy error by subject type. "
               "Object/scene and animal categories are nearly identical; humans are more stable.")
    doc.add_page_break()
    add_figure(doc, FIGURES / "worst_10_by_flow_error.png",
               "Figure 4. Ten worst videos by flow error. Dominated by smooth camera motion prompts.")
    add_figure(doc, FIGURES / "worst_10_by_anchor_ssim.png",
               "Figure 5. Ten worst videos by anchor SSIM. Mix of smooth camera and animal prompts.")

    # ── 6. Worst automatic cases ──────────────────────────────────────────────
    doc.add_page_break()
    section_heading(doc, "6", "Worst Automatic Cases")
    table_caption(doc, "Table 4. Six worst videos by flow error.")
    styled_table(doc, worst_flow,
                 ["prompt_id", "subject_category", "motion_category",
                  "ssim_anchor_mean", "lpips_consecutive_mean", "flow_error_proxy_mean"],
                 ["Prompt ID", "Subject", "Motion", "Anchor SSIM", "LPIPS", "Flow Error"])
    doc.add_paragraph()
    table_caption(doc, "Table 5. Six worst videos by anchor SSIM.")
    styled_table(doc, worst_anchor,
                 ["prompt_id", "subject_category", "motion_category",
                  "ssim_anchor_mean", "lpips_consecutive_mean", "flow_error_proxy_mean"],
                 ["Prompt ID", "Subject", "Motion", "Anchor SSIM", "LPIPS", "Flow Error"])

    # ── 7. Human vs automatic ─────────────────────────────────────────────────
    doc.add_page_break()
    section_heading(doc, "7", "Human vs Automatic Evaluation")
    body_para(doc,
        "13 videos were manually inspected and compared to their automatic rankings. "
        "Row shading indicates the degree of agreement: "
        "green = good agreement, amber = partial agreement, red = disagreement."
    )
    body_para(doc,
        "Key disagreement cases: scene_smooth_simple_002 receives the worst automatic score overall "
        "(anchor SSIM 0.18, flow error 28.8) but looks visually coherent to a human viewer "
        "— the Farneback proxy is penalising global camera movement rather than real instability. "
        "Conversely, human_dynamic_simple_001 has a moderate automatic score (anchor SSIM 0.86) "
        "but a human inspector clearly sees a hallucinated third hand and extra basketball."
    )
    table_caption(doc, "Table 6. Human vs automatic evaluation for 13 selected videos.")
    agreement_table(doc, annotations[["prompt_id", "human_notes", "metric_agreement"]])

    # ── 8. Failure categories ─────────────────────────────────────────────────
    doc.add_page_break()
    section_heading(doc, "8", "Failure Categories Observed")
    body_para(doc,
        "Manual inspection identified six distinct failure types. "
        "These extend and refine the original taxonomy by adding Prompt Under-Motion "
        "and Metric–Human Disagreement as named categories."
    )
    fail_df = pd.DataFrame([
        ["Structural Deformation",
         "Legs, hands, face, or objects morph non-physically over time.",
         "animal_smooth_detailed_001\nhuman_dynamic_detailed_001"],
        ["Object / Identity Drift",
         "Subject head, tail, beak, or face identity changes across frames.",
         "animal_dynamic_detailed_001\nanimal_dynamic_simple_002"],
        ["Extra Limb / Object Hallucination",
         "Extra hands, basketballs, or other objects appear and disappear.",
         "human_dynamic_simple_001"],
        ["Prompt Under-Motion",
         "Output is near-static despite a motion prompt (speaking, walking, zoom).",
         "pilot_human_001"],
        ["Local Texture Artifact",
         "An isolated region shows shimmering, circular artifacts, or flickering.",
         "scene_smooth_detailed_002"],
        ["Metric–Human Disagreement",
         "Automatic scores over- or understate the human-visible severity of failure.",
         "scene_smooth_simple_002\nhuman_dynamic_simple_001"],
    ], columns=["type", "desc", "example"])
    table_caption(doc, "Table 7. Failure taxonomy — six categories observed during manual inspection.")
    styled_table(doc, fail_df, ["type", "desc", "example"],
                 ["Failure Type", "Description", "Example video(s)"])

    # ── 9. Interpretation ─────────────────────────────────────────────────────
    section_heading(doc, "9", "Interpretation")
    body_para(doc,
        "The baseline confirms that AnimateDiff handles low-motion and static scenes reasonably well "
        "but consistently fails to maintain foreground object structure during motion. "
        "Animals are the most vulnerable category: body-part morphing (legs, tails, beaks, heads) "
        "is systematic and clearly visible. Human prompts perform better on average but can produce "
        "hallucinated limbs or misplaced sports equipment."
    )
    body_para(doc,
        "A key insight from manual inspection is that the Farneback optical-flow proxy overestimates "
        "instability for global camera motion, producing false positives in the smooth camera category. "
        "At the same time, it misses semantic object artifacts such as extra hands, which score moderately "
        "because the pixel-level background remains stable. This dual failure motivates upgrading to "
        "RAFT optical flow and adding CLIP frame-to-frame similarity and LPIPS anchor-to-first."
    )

    # ── 10. Next steps ────────────────────────────────────────────────────────
    section_heading(doc, "10", "Next Steps")
    add_bullets(doc, [
        "Complete manual annotations for the 10–15 worst-performing videos.",
        "Add Prompt Under-Motion as a formal sixth category to the failure taxonomy.",
        "Add CLIP frame-to-frame similarity to detect semantic discontinuity between frames.",
        "Add LPIPS anchor-to-first to measure long-term perceptual drift.",
        "Add ArcFace identity scoring for all human-subject prompts.",
        "Replace the Farneback flow proxy with RAFT for final thesis reporting.",
        "Begin the carry-over injection experiment once the taxonomy annotation is complete.",
    ])

    # Save
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(OUTPUT))
    print(f"Saved: {OUTPUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
