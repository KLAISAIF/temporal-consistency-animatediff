import csv
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
METRICS = ROOT / "metrics" / "baseline_summary.csv"
ANNOTATIONS = ROOT / "annotations" / "human_vs_auto_comparison.csv"
REPORTS = ROOT / "reports"
FIGURES = REPORTS / "figures"


def load_metrics() -> pd.DataFrame:
    df = pd.read_csv(METRICS)
    numeric_columns = [
        "ssim_consecutive_mean",
        "ssim_anchor_mean",
        "lpips_consecutive_mean",
        "clip_prompt_similarity_mean",
        "flow_error_proxy_mean",
    ]
    for column in numeric_columns:
        df[column] = pd.to_numeric(df[column], errors="coerce")
    return df[~df["prompt_id"].str.startswith("pilot_")].copy()


def save_bar_chart(data: pd.DataFrame, x: str, y: str, title: str, ylabel: str, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(8, 4.8))
    ax.bar(data[x], data[y], color="#4c78a8")
    ax.set_title(title)
    ax.set_xlabel("")
    ax.set_ylabel(ylabel)
    ax.grid(axis="y", alpha=0.25)
    for label in ax.get_xticklabels():
        label.set_rotation(20)
        label.set_ha("right")
    fig.tight_layout()
    fig.savefig(path, dpi=180)
    plt.close(fig)


def save_horizontal_chart(data: pd.DataFrame, label_column: str, value_column: str, title: str, path: Path) -> None:
    plot_data = data.iloc[::-1].copy()
    fig, ax = plt.subplots(figsize=(9, 5.2))
    ax.barh(plot_data[label_column], plot_data[value_column], color="#f58518")
    ax.set_title(title)
    ax.set_xlabel(value_column.replace("_", " "))
    ax.grid(axis="x", alpha=0.25)
    fig.tight_layout()
    fig.savefig(path, dpi=180)
    plt.close(fig)


def write_csv(path: Path, rows: pd.DataFrame) -> None:
    rows.to_csv(path, index=False, quoting=csv.QUOTE_MINIMAL)


def make_figures(df: pd.DataFrame) -> dict[str, Path]:
    FIGURES.mkdir(parents=True, exist_ok=True)

    motion = (
        df.groupby("motion_category", as_index=False)
        .agg(
            ssim_anchor_mean=("ssim_anchor_mean", "mean"),
            lpips_consecutive_mean=("lpips_consecutive_mean", "mean"),
            flow_error_proxy_mean=("flow_error_proxy_mean", "mean"),
        )
        .sort_values("flow_error_proxy_mean", ascending=False)
    )
    subject = (
        df.groupby("subject_category", as_index=False)
        .agg(
            ssim_anchor_mean=("ssim_anchor_mean", "mean"),
            lpips_consecutive_mean=("lpips_consecutive_mean", "mean"),
            flow_error_proxy_mean=("flow_error_proxy_mean", "mean"),
        )
        .sort_values("flow_error_proxy_mean", ascending=False)
    )

    worst_flow = df.sort_values("flow_error_proxy_mean", ascending=False).head(10)
    worst_anchor = df.sort_values("ssim_anchor_mean", ascending=True).head(10)

    write_csv(REPORTS / "aggregate_by_motion_type.csv", motion)
    write_csv(REPORTS / "aggregate_by_subject_type.csv", subject)
    write_csv(REPORTS / "worst_10_by_flow_error.csv", worst_flow)
    write_csv(REPORTS / "worst_10_by_anchor_ssim.csv", worst_anchor)

    paths = {
        "motion_flow": FIGURES / "avg_flow_error_by_motion_type.png",
        "motion_anchor": FIGURES / "avg_anchor_ssim_by_motion_type.png",
        "subject_flow": FIGURES / "avg_flow_error_by_subject_type.png",
        "worst_flow": FIGURES / "worst_10_by_flow_error.png",
        "worst_anchor": FIGURES / "worst_10_by_anchor_ssim.png",
    }

    save_bar_chart(
        motion,
        "motion_category",
        "flow_error_proxy_mean",
        "Average Motion Error By Prompt Motion Type",
        "Flow error proxy lower is better",
        paths["motion_flow"],
    )
    save_bar_chart(
        motion.sort_values("ssim_anchor_mean"),
        "motion_category",
        "ssim_anchor_mean",
        "Average Long-Term Consistency By Motion Type",
        "Anchor SSIM higher is better",
        paths["motion_anchor"],
    )
    save_bar_chart(
        subject,
        "subject_category",
        "flow_error_proxy_mean",
        "Average Motion Error By Subject Type",
        "Flow error proxy lower is better",
        paths["subject_flow"],
    )
    save_horizontal_chart(
        worst_flow,
        "prompt_id",
        "flow_error_proxy_mean",
        "Worst 10 Videos By Motion Error",
        paths["worst_flow"],
    )
    save_horizontal_chart(
        worst_anchor,
        "prompt_id",
        "ssim_anchor_mean",
        "Worst 10 Videos By Anchor SSIM",
        paths["worst_anchor"],
    )
    return paths


def selected_examples_table() -> str:
    annotations = pd.read_csv(ANNOTATIONS)
    rows = []
    for _, row in annotations.iterrows():
        rows.append(
            "| `{}` | {} | {} |".format(
                row["prompt_id"],
                row["human_notes"],
                row["metric_agreement"],
            )
        )
    return "\n".join(rows)


def write_report(df: pd.DataFrame, paths: dict[str, Path]) -> None:
    motion = pd.read_csv(REPORTS / "aggregate_by_motion_type.csv")
    subject = pd.read_csv(REPORTS / "aggregate_by_subject_type.csv")
    worst_flow = pd.read_csv(REPORTS / "worst_10_by_flow_error.csv")
    worst_anchor = pd.read_csv(REPORTS / "worst_10_by_anchor_ssim.csv")

    most_unstable_motion = motion.iloc[0]
    most_unstable_subject = subject.iloc[0]

    report = f"""# Professor Evidence Pack

Date: 2026-05-12

## One-Sentence Result

The baseline experiment is complete: 36 AnimateDiff videos were generated and automatically evaluated, and manual inspection shows that foreground subject structure is the main failure area while backgrounds often remain plausible and static.

## Experiment Status

- Generated videos: {len(df)}
- Prompt design: 3 subject types x 3 motion types x 2 complexity levels x 2 prompts.
- Metrics: SSIM consecutive, SSIM anchor-to-first, LPIPS consecutive, CLIP prompt similarity, and optical-flow proxy error.
- Manual validation: selected videos were inspected to compare automatic scores with human judgments.

## Main Quantitative Pattern

- Most unstable motion type by flow error: `{most_unstable_motion['motion_category']}`.
- Most unstable subject type by flow error: `{most_unstable_subject['subject_category']}`.
- Worst automatic case by flow error: `{worst_flow.iloc[0]['prompt_id']}`.
- Worst automatic case by anchor SSIM: `{worst_anchor.iloc[0]['prompt_id']}`.

![Average flow error by motion type](figures/avg_flow_error_by_motion_type.png)

![Average anchor SSIM by motion type](figures/avg_anchor_ssim_by_motion_type.png)

![Average flow error by subject type](figures/avg_flow_error_by_subject_type.png)

## Worst Ranked Videos

![Worst 10 videos by flow error](figures/worst_10_by_flow_error.png)

![Worst 10 videos by anchor SSIM](figures/worst_10_by_anchor_ssim.png)

## Human Vs Automatic Evaluation

| Video | Human observation | Metric agreement |
|---|---|---|
{selected_examples_table()}

## Interpretation

The automatic metrics are useful for ranking candidate failure cases, especially for animal videos where human inspection confirms body-part morphing, head/tail drift, and unstable legs. However, some smooth camera videos receive very poor metric scores while appearing acceptable to a human viewer. This suggests that the optical-flow proxy and anchor SSIM can over-penalize global camera motion. Conversely, some severe semantic artifacts, such as extra hands or hallucinated basketballs, can be understated by the current metrics.

## Failure Categories Observed

- Structural deformation: legs, hands, face, skateboard, or body shape morphs over time.
- Object/identity drift: animal head, tail, or beak changes across frames.
- Extra limb/object hallucination: extra hand or extra basketball appears temporarily.
- Prompt under-motion: video is stable because little motion occurs, despite a motion prompt.
- Local texture/artifact: water circles or small unstable regions appear.
- Metric-human disagreement: automatic scores do not always match visible severity.

## Immediate Next Steps

- Add CLIP frame-to-frame similarity to better capture semantic jumps.
- Add LPIPS anchor-to-first to measure long-term perceptual drift.
- Add ArcFace identity scoring for human prompts.
- Decide whether to replace Farneback optical flow with RAFT for final reporting.
"""
    (REPORTS / "professor_evidence_pack.md").write_text(report, encoding="utf-8")


def main() -> int:
    REPORTS.mkdir(parents=True, exist_ok=True)
    df = load_metrics()
    paths = make_figures(df)
    write_report(df, paths)
    print(f"Saved figures in {FIGURES}")
    print(f"Saved report: {REPORTS / 'professor_evidence_pack.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

