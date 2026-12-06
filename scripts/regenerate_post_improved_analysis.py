"""Regenerate worst-N CSVs, aggregate CSVs, and figure PNGs after the improved-metrics run.

Reads `metrics/baseline_summary.csv` (now with 7 metric columns + ArcFace) and emits:
    reports/worst_10_by_flow_error.csv
    reports/worst_10_by_anchor_ssim.csv
    reports/worst_10_by_lpips_anchor.csv        (NEW)
    reports/worst_10_by_clip_anchor.csv         (NEW)
    reports/worst_10_by_arcface_identity.csv    (NEW, human-only)
    reports/aggregate_by_motion_type.csv
    reports/aggregate_by_subject_type.csv
    reports/figures/avg_flow_error_by_motion_type.png
    reports/figures/avg_anchor_ssim_by_motion_type.png
    reports/figures/avg_flow_error_by_subject_type.png
    reports/figures/avg_lpips_anchor_by_motion_type.png         (NEW)
    reports/figures/avg_clip_anchor_by_motion_type.png          (NEW)
    reports/figures/arcface_identity_by_human_prompt.png        (NEW)
    reports/figures/worst_10_by_flow_error.png
    reports/figures/worst_10_by_anchor_ssim.png
    reports/figures/worst_10_by_lpips_anchor.png                (NEW)
"""

from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SUMMARY = ROOT / "metrics" / "baseline_summary.csv"
REPORTS = ROOT / "reports"
FIGS = REPORTS / "figures"

NUMERIC_METRICS = [
    "ssim_consecutive_mean",
    "ssim_anchor_mean",
    "lpips_consecutive_mean",
    "lpips_anchor_mean",
    "clip_prompt_similarity_mean",
    "clip_frame_to_frame_similarity_mean",
    "clip_anchor_similarity_mean",
    "flow_error_proxy_mean",
    "arcface_identity_anchor_mean",
]


def worst_n(df: pd.DataFrame, column: str, ascending: bool, n: int = 10) -> pd.DataFrame:
    """Return the worst-N rows for `column`. ascending=True means low values are worst."""
    sub = df.dropna(subset=[column]).copy()
    sub = sub.sort_values(column, ascending=ascending).head(n)
    return sub[["prompt_id", "subject_category", "motion_category", "complexity", column, "prompt"]]


def bar_chart(values: dict[str, float], title: str, xlabel: str, output: Path,
              color: str = "#2E5C99", invert_y: bool = False) -> None:
    fig, ax = plt.subplots(figsize=(8, 4.5))
    keys = list(values.keys())
    vals = [values[k] for k in keys]
    bars = ax.bar(keys, vals, color=color, edgecolor="#1F3864")
    ax.set_title(title, fontsize=12, fontweight="bold", color="#1F3864")
    ax.set_xlabel(xlabel)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    for bar, val in zip(bars, vals):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height(),
                f"{val:.3f}", ha="center", va="bottom", fontsize=9)
    if invert_y:
        ax.invert_yaxis()
    plt.tight_layout()
    fig.savefig(output, dpi=140)
    plt.close(fig)


def horizontal_bar_chart(labels: list[str], values: list[float], title: str, xlabel: str,
                          output: Path, color: str = "#DC2626") -> None:
    fig, ax = plt.subplots(figsize=(9, 5.5))
    y = range(len(labels))
    ax.barh(y, values, color=color, edgecolor="#7F1D1D")
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=9)
    ax.invert_yaxis()  # worst at top
    ax.set_title(title, fontsize=12, fontweight="bold", color="#1F3864")
    ax.set_xlabel(xlabel)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="x", linestyle="--", alpha=0.4)
    for i, v in enumerate(values):
        ax.text(v, i, f" {v:.3f}", va="center", fontsize=8)
    plt.tight_layout()
    fig.savefig(output, dpi=140)
    plt.close(fig)


def main() -> int:
    REPORTS.mkdir(parents=True, exist_ok=True)
    FIGS.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(SUMMARY)
    for col in NUMERIC_METRICS:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # --- Worst-N CSVs ---
    worst_specs = [
        ("worst_10_by_flow_error.csv", "flow_error_proxy_mean", False),  # high = worst
        ("worst_10_by_anchor_ssim.csv", "ssim_anchor_mean", True),       # low = worst
        ("worst_10_by_lpips_anchor.csv", "lpips_anchor_mean", False),    # high = worst
        ("worst_10_by_clip_anchor.csv", "clip_anchor_similarity_mean", True),  # low = worst
    ]
    for filename, column, ascending in worst_specs:
        worst_n(df, column, ascending).to_csv(REPORTS / filename, index=False)
        print(f"Wrote {filename}")

    # ArcFace worst (human-only, low score = worst identity preservation)
    human_with_arcface = df[df["arcface_identity_anchor_mean"].notna()].copy()
    if len(human_with_arcface) > 0:
        human_with_arcface = human_with_arcface.sort_values("arcface_identity_anchor_mean", ascending=True)
        cols = ["prompt_id", "subject_category", "motion_category", "complexity",
                "arcface_identity_anchor_mean", "arcface_detected_frames", "prompt"]
        human_with_arcface[cols].to_csv(REPORTS / "worst_10_by_arcface_identity.csv", index=False)
        print(f"Wrote worst_10_by_arcface_identity.csv ({len(human_with_arcface)} human videos with face detected)")

    # --- Aggregate CSVs ---
    agg_motion = df.groupby("motion_category")[NUMERIC_METRICS].mean().round(4)
    agg_subject = df.groupby("subject_category")[NUMERIC_METRICS].mean().round(4)
    agg_motion.to_csv(REPORTS / "aggregate_by_motion_type.csv")
    agg_subject.to_csv(REPORTS / "aggregate_by_subject_type.csv")
    print("Wrote aggregate_by_motion_type.csv and aggregate_by_subject_type.csv")

    # --- Bar charts: by motion type ---
    motion_means = df.groupby("motion_category")
    bar_chart(
        motion_means["flow_error_proxy_mean"].mean().to_dict(),
        "Avg Optical-Flow Warping Error by Motion Type (lower = more stable)",
        "motion category", FIGS / "avg_flow_error_by_motion_type.png",
        color="#DC2626")
    bar_chart(
        motion_means["ssim_anchor_mean"].mean().to_dict(),
        "Avg Anchor SSIM by Motion Type (higher = less drift)",
        "motion category", FIGS / "avg_anchor_ssim_by_motion_type.png",
        color="#16A34A")
    bar_chart(
        motion_means["lpips_anchor_mean"].mean().to_dict(),
        "Avg LPIPS Anchor-to-First by Motion Type (lower = less perceptual drift)",
        "motion category", FIGS / "avg_lpips_anchor_by_motion_type.png",
        color="#DC2626")
    bar_chart(
        motion_means["clip_anchor_similarity_mean"].mean().to_dict(),
        "Avg CLIP Anchor-to-First Similarity by Motion Type (higher = semantically stable)",
        "motion category", FIGS / "avg_clip_anchor_by_motion_type.png",
        color="#16A34A")

    # --- Bar chart: by subject type ---
    subject_means = df.groupby("subject_category")
    bar_chart(
        subject_means["flow_error_proxy_mean"].mean().to_dict(),
        "Avg Optical-Flow Warping Error by Subject Type",
        "subject category", FIGS / "avg_flow_error_by_subject_type.png",
        color="#DC2626")

    # --- ArcFace chart for human prompts ---
    if len(human_with_arcface) > 0:
        af = human_with_arcface.sort_values("arcface_identity_anchor_mean", ascending=False).copy()
        labels = [f"{r.prompt_id}  ({int(r.arcface_detected_frames)}/16 det)"
                  for _, r in af.iterrows()]
        values = af["arcface_identity_anchor_mean"].tolist()
        horizontal_bar_chart(
            labels, values,
            "ArcFace Identity Preservation per Human Prompt (higher = stable identity)",
            "ArcFace cosine similarity (frame 0 vs frame t)",
            FIGS / "arcface_identity_by_human_prompt.png",
            color="#0EA5E9")

    # --- Worst-10 horizontal bar charts ---
    chart_specs = [
        ("flow_error_proxy_mean", False,
         "worst_10_by_flow_error.png", "Worst 10 by Optical-Flow Warping Error"),
        ("ssim_anchor_mean", True,
         "worst_10_by_anchor_ssim.png", "Worst 10 by Anchor SSIM (low = severe drift)"),
        ("lpips_anchor_mean", False,
         "worst_10_by_lpips_anchor.png", "Worst 10 by LPIPS Anchor-to-First (perceptual drift)"),
    ]
    for column, ascending, fname, title in chart_specs:
        w = worst_n(df, column, ascending)
        horizontal_bar_chart(
            w["prompt_id"].tolist(), w[column].tolist(),
            title, column, FIGS / fname,
            color="#DC2626" if not ascending else "#D97706")
        print(f"Wrote figure: {fname}")

    print("\nAll regeneration done.")
    print(f"  CSVs:     {REPORTS}")
    print(f"  Figures:  {FIGS}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
