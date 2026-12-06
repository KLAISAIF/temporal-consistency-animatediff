from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt


ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
FIGURES = REPORTS / "figures"
OUTPUT = REPORTS / "professor_update_baseline_results.docx"


def add_heading(document: Document, text: str, level: int = 1) -> None:
    document.add_heading(text, level=level)


def add_bullets(document: Document, items: list[str]) -> None:
    for item in items:
        document.add_paragraph(item, style="List Bullet")


def add_table(document: Document, dataframe: pd.DataFrame, columns: list[str], headers: list[str]) -> None:
    table = document.add_table(rows=1, cols=len(columns))
    table.style = "Table Grid"
    for idx, header in enumerate(headers):
        table.rows[0].cells[idx].text = header
    for _, row in dataframe.iterrows():
        cells = table.add_row().cells
        for idx, column in enumerate(columns):
            value = row[column]
            if isinstance(value, float):
                cells[idx].text = f"{value:.3f}"
            else:
                cells[idx].text = str(value)


def add_image(document: Document, path: Path, caption: str) -> None:
    document.add_picture(str(path), width=Inches(6.2))
    paragraph = document.add_paragraph(caption)
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for run in paragraph.runs:
        run.italic = True
        run.font.size = Pt(9)


def main() -> int:
    metrics = pd.read_csv(ROOT / "metrics" / "baseline_summary.csv")
    metrics = metrics[~metrics["prompt_id"].str.startswith("pilot_")].copy()
    annotations = pd.read_csv(ROOT / "annotations" / "human_vs_auto_comparison.csv")
    motion = pd.read_csv(REPORTS / "aggregate_by_motion_type.csv")
    subject = pd.read_csv(REPORTS / "aggregate_by_subject_type.csv")
    worst_flow = pd.read_csv(REPORTS / "worst_10_by_flow_error.csv").head(6)
    worst_anchor = pd.read_csv(REPORTS / "worst_10_by_anchor_ssim.csv").head(6)

    document = Document()
    styles = document.styles
    styles["Normal"].font.name = "Calibri"
    styles["Normal"].font.size = Pt(10.5)

    title = document.add_heading("Baseline Temporal Consistency Evaluation in AnimateDiff", 0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle = document.add_paragraph("Professor update | 2026-05-12")
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER

    add_heading(document, "1. Summary", 1)
    document.add_paragraph(
        "The baseline stage is complete. I generated 36 AnimateDiff videos from a balanced prompt battery "
        "and computed automatic temporal consistency metrics for all outputs. I then manually inspected "
        "selected videos to check whether the automatic metrics agree with visible failures."
    )
    document.add_paragraph(
        "The main finding so far is that temporal failures are concentrated in foreground subject structure. "
        "Backgrounds often remain plausible and relatively static, while animals, humans, limbs, tails, beaks, "
        "hands, and sports objects morph or appear/disappear across frames."
    )

    add_heading(document, "2. Experimental Setup", 1)
    add_bullets(
        document,
        [
            "Model: AnimateDiff with fixed pretrained weights.",
            "Prompt battery: 36 prompts across subject type, motion type, and prompt complexity.",
            "Subject categories: human, animal, object/scene.",
            "Motion categories: static, smooth camera motion, dynamic action.",
            "Metrics: SSIM consecutive, SSIM anchor-to-first, LPIPS consecutive, CLIP prompt similarity, and optical-flow proxy error.",
            "Manual validation: selected videos were inspected to compare automatic rankings with human judgment.",
        ],
    )

    add_heading(document, "3. What The Automatic Metrics Mean", 1)
    metric_table = pd.DataFrame(
        [
            ["SSIM consecutive", "Neighboring-frame structural similarity", "High is better"],
            ["SSIM anchor-to-first", "Long-term drift from frame 1", "High is better"],
            ["LPIPS consecutive", "Perceptual frame-to-frame change", "Low is better"],
            ["CLIP prompt similarity", "Frame-level semantic match to prompt", "High is better"],
            ["Flow error proxy", "Motion predictability between frames", "Low is better"],
        ],
        columns=["metric", "meaning", "direction"],
    )
    add_table(document, metric_table, ["metric", "meaning", "direction"], ["Metric", "Meaning", "Good Direction"])

    add_heading(document, "4. Quantitative Results", 1)
    document.add_paragraph(
        "Smooth camera motion is the most unstable motion type by the current flow-error proxy. "
        "However, manual inspection shows that this metric can over-penalize global camera movement, "
        "so these numbers should be treated as ranking signals rather than final human-quality scores."
    )

    add_table(
        document,
        motion,
        ["motion_category", "ssim_anchor_mean", "lpips_consecutive_mean", "flow_error_proxy_mean"],
        ["Motion Type", "Anchor SSIM", "LPIPS", "Flow Error"],
    )
    document.add_paragraph()
    add_table(
        document,
        subject,
        ["subject_category", "ssim_anchor_mean", "lpips_consecutive_mean", "flow_error_proxy_mean"],
        ["Subject Type", "Anchor SSIM", "LPIPS", "Flow Error"],
    )

    document.add_page_break()
    add_heading(document, "5. Figures", 1)
    add_image(document, FIGURES / "avg_flow_error_by_motion_type.png", "Figure 1. Average flow error by motion type.")
    add_image(document, FIGURES / "avg_anchor_ssim_by_motion_type.png", "Figure 2. Average anchor-to-first SSIM by motion type.")
    add_image(document, FIGURES / "avg_flow_error_by_subject_type.png", "Figure 3. Average flow error by subject type.")
    add_image(document, FIGURES / "worst_10_by_flow_error.png", "Figure 4. Worst videos by flow error.")
    add_image(document, FIGURES / "worst_10_by_anchor_ssim.png", "Figure 5. Worst videos by anchor SSIM.")

    document.add_page_break()
    add_heading(document, "6. Worst Automatic Cases", 1)
    add_table(
        document,
        worst_flow,
        ["prompt_id", "subject_category", "motion_category", "ssim_anchor_mean", "lpips_consecutive_mean", "flow_error_proxy_mean"],
        ["Prompt ID", "Subject", "Motion", "Anchor SSIM", "LPIPS", "Flow Error"],
    )
    document.add_paragraph()
    add_table(
        document,
        worst_anchor,
        ["prompt_id", "subject_category", "motion_category", "ssim_anchor_mean", "lpips_consecutive_mean", "flow_error_proxy_mean"],
        ["Prompt ID", "Subject", "Motion", "Anchor SSIM", "LPIPS", "Flow Error"],
    )

    add_heading(document, "7. Human Vs Automatic Evaluation", 1)
    selected = annotations[
        [
            "prompt_id",
            "human_notes",
            "metric_agreement",
        ]
    ].copy()
    add_table(
        document,
        selected,
        ["prompt_id", "human_notes", "metric_agreement"],
        ["Video", "Human Observation", "Agreement"],
    )

    add_heading(document, "8. Failure Categories Observed", 1)
    add_bullets(
        document,
        [
            "Structural deformation: legs, hands, face, skateboard, or body shape morphs over time.",
            "Object/identity drift: animal head, tail, or beak changes across frames.",
            "Extra limb/object hallucination: extra hand or extra basketball appears temporarily.",
            "Prompt under-motion: the video is stable because little motion occurs, despite a motion prompt.",
            "Local texture/artifact: small unstable regions such as water circles appear.",
            "Metric-human disagreement: automatic scores do not always match visible severity.",
        ],
    )

    add_heading(document, "9. Interpretation", 1)
    document.add_paragraph(
        "The current results support the research direction. Automatic metrics are useful for selecting "
        "candidate failure cases, especially for animal videos where human inspection confirms body-part "
        "morphing, head/tail drift, and unstable legs. However, automatic metrics can overstate instability "
        "in visually coherent camera-motion scenes and understate semantic/object artifacts such as extra hands."
    )

    add_heading(document, "10. Next Steps", 1)
    add_bullets(
        document,
        [
            "Add CLIP frame-to-frame similarity to better capture semantic jumps.",
            "Add LPIPS anchor-to-first to measure long-term perceptual drift.",
            "Add ArcFace identity scoring for human-subject prompts.",
            "Decide whether to replace Farneback optical flow with RAFT for final reporting.",
            "Use the selected manual annotations to refine the failure taxonomy.",
        ],
    )

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    document.save(OUTPUT)
    print(f"Saved {OUTPUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

