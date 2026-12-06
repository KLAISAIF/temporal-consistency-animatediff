"""Layer 3 analysis: build per-prompt comparison CSV + figures + summary tables.

Reads:
  metrics/baseline_summary.csv
  metrics/carryover/*_full_metrics.json
  metrics/comparison_summary.json

Writes:
  reports/carryover_per_prompt_comparison.csv     -- side-by-side per prompt at each lambda
  reports/carryover_summary_table.csv             -- aggregate baseline vs carryover with stats
  reports/figures/carryover_metric_deltas.png     -- bar chart of improvements per metric
  reports/figures/carryover_arcface_per_prompt.png -- ArcFace before/after per human prompt
  reports/figures/carryover_lpips_anchor_per_prompt.png -- LPIPS-anchor before/after per prompt
  reports/figures/carryover_by_motion_type.png    -- mean delta split by motion category
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BASELINE_CSV = ROOT / "metrics" / "baseline_summary.csv"
CARRY_DIR = ROOT / "metrics" / "carryover"
COMP_SUMMARY = ROOT / "metrics" / "comparison_summary.json"
REPORTS = ROOT / "reports"
FIGS = REPORTS / "figures"

METRIC_MEAN_KEYS = {
    "ssim_consecutive_mean": ("ssim_consecutive", "higher_is_better"),
    "ssim_anchor_mean": ("ssim_anchor_to_first", "higher_is_better"),
    "lpips_consecutive_mean": ("lpips_consecutive", "lower_is_better"),
    "lpips_anchor_mean": ("lpips_anchor_to_first", "lower_is_better"),
    "clip_prompt_similarity_mean": ("clip_prompt_similarity", "higher_is_better"),
    "clip_frame_to_frame_similarity_mean": ("clip_frame_to_frame_similarity", "higher_is_better"),
    "clip_anchor_similarity_mean": ("clip_anchor_to_first_similarity", "higher_is_better"),
    "flow_error_proxy_mean": ("optical_flow_warping_error_proxy", "lower_is_better"),
    "arcface_identity_anchor_mean": ("arcface_identity_anchor_to_first", "higher_is_better"),
}


def load_carryover_summary() -> pd.DataFrame:
    """Build a wide DataFrame: one row per (prompt_id, lambda), all metrics as columns."""
    rows = []
    for path in sorted(CARRY_DIR.glob("*_full_metrics.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        # Parse "prompt_id__lambdaXXX" from the json's video path
        video_stem = Path(data["video"]).stem  # e.g. "human_static_detailed_001__lambda050"
        base, lam_tag = video_stem.rsplit("__", 1)
        lam = float(f"0.{lam_tag.replace('lambda0', '').rstrip('0') or '0'}")
        # Simpler parse: lambdaXXX -> X.XX
        # lam_tag = "lambda050" => 0.50
        digits = lam_tag.replace("lambda", "")
        lam = int(digits) / 100.0
        row = {"prompt_id": data["prompt_id"], "lambda": lam}
        for csv_key, (json_key, _) in METRIC_MEAN_KEYS.items():
            val = data.get(json_key)
            if isinstance(val, dict) and "mean" in val:
                row[csv_key] = val["mean"]
            else:
                row[csv_key] = np.nan
        row["arcface_detected_frames"] = data.get("arcface_detected_frames", np.nan)
        rows.append(row)
    return pd.DataFrame(rows)


def build_comparison_csv(baseline: pd.DataFrame, carryover: pd.DataFrame) -> pd.DataFrame:
    """Long-form: prompt × lambda × metric, with baseline and carryover values + delta."""
    meta_cols = ["prompt_id", "subject_category", "motion_category", "complexity"]
    base_meta = baseline[meta_cols].copy()
    rows = []
    for _, brow in baseline.iterrows():
        pid = brow["prompt_id"]
        for lam in sorted(carryover["lambda"].unique()):
            crow = carryover[(carryover["prompt_id"] == pid) & (carryover["lambda"] == lam)]
            if crow.empty:
                continue
            crow = crow.iloc[0]
            for csv_key, (_, direction) in METRIC_MEAN_KEYS.items():
                b = brow.get(csv_key)
                c = crow.get(csv_key)
                if pd.isna(b) or pd.isna(c):
                    continue
                delta = c - b
                improved = (delta > 0) if direction == "higher_is_better" else (delta < 0)
                rows.append({
                    "prompt_id": pid,
                    "subject_category": brow["subject_category"],
                    "motion_category": brow["motion_category"],
                    "lambda": lam,
                    "metric": csv_key.replace("_mean", ""),
                    "baseline": round(b, 6),
                    "carryover": round(c, 6),
                    "delta": round(delta, 6),
                    "improved": improved,
                    "direction": direction,
                })
    return pd.DataFrame(rows)


def build_summary_table(comparison: pd.DataFrame, comp_summary: dict) -> pd.DataFrame:
    """One row per metric: baseline mean, carryover mean, delta, % change, Holm-significant."""
    rows = []
    for metric_key, metric_info in comp_summary["metrics"].items():
        if isinstance(metric_info, str):
            continue
        base = metric_info["baseline_mean"]
        carry = metric_info["carryover_mean"]
        delta = metric_info["delta_mean"]
        pct_change = (delta / base * 100) if base != 0 else np.nan
        rows.append({
            "metric": metric_key,
            "direction": metric_info["direction"],
            "baseline_mean": round(base, 5),
            "carryover_mean": round(carry, 5),
            "delta": round(delta, 5),
            "pct_change": round(pct_change, 2),
            "improved_direction": metric_info["improved_direction"],
            "paired_t_pvalue": f"{metric_info['paired_t_pvalue']:.3g}",
            "wilcoxon_pvalue": f"{metric_info['wilcoxon_pvalue']:.3g}",
            "holm_significant_t_test": metric_info["holm_significant_t_test"],
            "holm_significant_wilcoxon": metric_info["holm_significant_wilcoxon"],
            "num_pairs": metric_info["num_pairs"],
            "is_primary_endpoint": metric_key in comp_summary["primary_endpoints"],
        })
    return pd.DataFrame(rows)


def plot_metric_deltas(summary_table: pd.DataFrame, output: Path) -> None:
    """Bar chart: % change per metric, colored by Holm significance."""
    df = summary_table.copy()
    # Normalize sign so that "improvement" is always positive
    df["signed_pct"] = df.apply(
        lambda r: r["pct_change"] if r["direction"] == "higher_is_better" else -r["pct_change"],
        axis=1,
    )
    df = df.sort_values("signed_pct", ascending=False)

    colors = []
    for _, r in df.iterrows():
        if r["holm_significant_t_test"] and r["improved_direction"]:
            colors.append("#16A34A")  # green: significant improvement
        elif r["holm_significant_t_test"] and not r["improved_direction"]:
            colors.append("#DC2626")  # red: significant regression
        else:
            colors.append("#94A3B8")  # gray: not significant

    fig, ax = plt.subplots(figsize=(10, 5))
    labels = [m.replace("_to_first", "").replace("_similarity", "") for m in df["metric"]]
    bars = ax.barh(labels, df["signed_pct"], color=colors, edgecolor="#1F3864")
    ax.invert_yaxis()
    ax.set_xlabel("Improvement (%) — positive = better")
    ax.set_title("Layer 3 Carry-Over: Per-Metric Improvement vs Baseline\n(green = Holm-significant, gray = not significant)",
                 fontsize=12, fontweight="bold", color="#1F3864")
    ax.axvline(0, color="black", linewidth=0.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="x", linestyle="--", alpha=0.4)
    for bar, val in zip(bars, df["signed_pct"]):
        text_x = val + (0.5 if val >= 0 else -0.5)
        ax.text(text_x, bar.get_y() + bar.get_height() / 2,
                f"{val:+.1f}%", va="center",
                ha="left" if val >= 0 else "right", fontsize=9)
    plt.tight_layout()
    fig.savefig(output, dpi=140)
    plt.close(fig)


def plot_arcface_per_prompt(baseline: pd.DataFrame, carryover: pd.DataFrame, output: Path) -> None:
    """Slope plot: baseline ArcFace -> carryover ArcFace per human prompt at lambda=0.5."""
    carry_50 = carryover[carryover["lambda"] == 0.5]
    merged = baseline.merge(carry_50, on="prompt_id", suffixes=("_baseline", "_carryover"))
    merged = merged[merged["arcface_identity_anchor_mean_baseline"].notna()
                    & merged["arcface_identity_anchor_mean_carryover"].notna()]
    if merged.empty:
        return

    fig, ax = plt.subplots(figsize=(9, 6))
    for _, r in merged.iterrows():
        b = r["arcface_identity_anchor_mean_baseline"]
        c = r["arcface_identity_anchor_mean_carryover"]
        improved = c > b
        color = "#16A34A" if improved else "#DC2626"
        ax.plot([0, 1], [b, c], color=color, alpha=0.6, linewidth=1.5)
        ax.scatter([0, 1], [b, c], color=color, s=50, zorder=3, edgecolor="black", linewidth=0.5)
        ax.annotate(r["prompt_id"].replace("human_", "h_"), (1.02, c), fontsize=8, va="center")
    ax.set_xticks([0, 1])
    ax.set_xticklabels(["baseline", "carry-over (λ=0.5)"])
    ax.set_ylabel("ArcFace identity score (frame 0 vs frame t)")
    ax.set_title("ArcFace Identity Preservation: Baseline vs Carry-Over per Human Prompt\n(green = improved, red = regressed)",
                 fontsize=11, fontweight="bold", color="#1F3864")
    ax.set_xlim(-0.1, 1.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    plt.tight_layout()
    fig.savefig(output, dpi=140)
    plt.close(fig)


def plot_lpips_anchor_per_prompt(baseline: pd.DataFrame, carryover: pd.DataFrame, output: Path) -> None:
    """Per-prompt LPIPS-anchor before/after at lambda=0.5."""
    carry_50 = carryover[carryover["lambda"] == 0.5]
    merged = baseline.merge(carry_50, on="prompt_id", suffixes=("_baseline", "_carryover"))
    merged = merged.sort_values("lpips_anchor_mean_baseline", ascending=False)

    fig, ax = plt.subplots(figsize=(11, 9))
    y = np.arange(len(merged))
    width = 0.4
    ax.barh(y - width/2, merged["lpips_anchor_mean_baseline"], height=width,
            color="#94A3B8", label="baseline", edgecolor="#475569")
    ax.barh(y + width/2, merged["lpips_anchor_mean_carryover"], height=width,
            color="#16A34A", label="carry-over (λ=0.5)", edgecolor="#15803D")
    ax.set_yticks(y)
    ax.set_yticklabels(merged["prompt_id"], fontsize=8)
    ax.invert_yaxis()
    ax.set_xlabel("LPIPS anchor-to-first (lower = less drift)")
    ax.set_title("LPIPS Anchor: Baseline vs Carry-Over per Prompt (sorted by baseline severity)",
                 fontsize=11, fontweight="bold", color="#1F3864")
    ax.legend(loc="lower right")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="x", linestyle="--", alpha=0.4)
    plt.tight_layout()
    fig.savefig(output, dpi=140)
    plt.close(fig)


def plot_by_motion_type(comparison: pd.DataFrame, output: Path) -> None:
    """For the primary endpoints, show baseline vs carry-over split by motion category."""
    primary = ["lpips_anchor_to_first", "arcface_identity_anchor_to_first"]
    sub = comparison[comparison["metric"].isin(primary) & (comparison["lambda"] == 0.5)]

    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    for ax, metric in zip(axes, primary):
        s = sub[sub["metric"] == metric]
        grp = s.groupby("motion_category").agg(
            baseline=("baseline", "mean"),
            carryover=("carryover", "mean"),
        ).reset_index()
        x = np.arange(len(grp))
        width = 0.35
        ax.bar(x - width/2, grp["baseline"], width, label="baseline", color="#94A3B8",
               edgecolor="#475569")
        ax.bar(x + width/2, grp["carryover"], width, label="carry-over", color="#16A34A",
               edgecolor="#15803D")
        ax.set_xticks(x)
        ax.set_xticklabels(grp["motion_category"], fontsize=10)
        title = metric.replace("_", " ")
        better = "lower=better" if metric == "lpips_anchor_to_first" else "higher=better"
        ax.set_title(f"{title}\n({better})", fontsize=11, fontweight="bold")
        ax.legend()
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.grid(axis="y", linestyle="--", alpha=0.4)
    fig.suptitle("Primary Endpoints by Motion Category — Baseline vs Carry-Over (λ=0.5)",
                 fontsize=13, fontweight="bold", color="#1F3864", y=1.02)
    plt.tight_layout()
    fig.savefig(output, dpi=140, bbox_inches="tight")
    plt.close(fig)


def main() -> int:
    REPORTS.mkdir(parents=True, exist_ok=True)
    FIGS.mkdir(parents=True, exist_ok=True)

    baseline = pd.read_csv(BASELINE_CSV)
    carryover = load_carryover_summary()
    comp_summary = json.loads(COMP_SUMMARY.read_text(encoding="utf-8"))

    comparison = build_comparison_csv(baseline, carryover)
    comparison.to_csv(REPORTS / "carryover_per_prompt_comparison.csv", index=False)
    print(f"Wrote carryover_per_prompt_comparison.csv ({len(comparison)} rows)")

    summary = build_summary_table(comparison, comp_summary)
    summary.to_csv(REPORTS / "carryover_summary_table.csv", index=False)
    print(f"Wrote carryover_summary_table.csv ({len(summary)} metric rows)")

    plot_metric_deltas(summary, FIGS / "carryover_metric_deltas.png")
    print("Wrote figure: carryover_metric_deltas.png")
    plot_arcface_per_prompt(baseline, carryover, FIGS / "carryover_arcface_per_prompt.png")
    print("Wrote figure: carryover_arcface_per_prompt.png")
    plot_lpips_anchor_per_prompt(baseline, carryover, FIGS / "carryover_lpips_anchor_per_prompt.png")
    print("Wrote figure: carryover_lpips_anchor_per_prompt.png")
    plot_by_motion_type(comparison, FIGS / "carryover_by_motion_type.png")
    print("Wrote figure: carryover_by_motion_type.png")

    print("\nDone.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
