"""Local-only analysis of the Semester-2 extensions, after the Vast download.

Reads:
  metrics/<pid>_raft_flow.json                          (E1: RAFT on baselines)
  metrics/carryover/<base>_raft_flow.json              (E1: RAFT on carry-over)
  metrics/carryover/<base>_full_metrics.json            (E2: full metrics on new lambdas)
  metrics/carryover_midframe/<base>_full_metrics.json   (E3: middle-frame results)
  metrics/baseline_summary.csv                          (E1 ranking + E4 selectivity)
  annotations/failure_annotations.csv                   (E4 failure-targeted)

Writes:
  reports/extension_E1_raft_comparison.csv
  reports/extension_E2_lambda_sweep.csv
  reports/extension_E2_lambda_sweep_summary.csv
  reports/extension_E3_midframe_vs_frame0.csv
  reports/extension_E4_failure_targeted.csv
  reports/extensions_consolidated.md
  reports/figures/ext_E1_raft_vs_farneback.png
  reports/figures/ext_E2_lambda_curve.png
  reports/figures/ext_E3_midframe_vs_frame0.png
  reports/figures/ext_E4_failure_targeted.png

Usage:
    python scripts/analyze_extensions.py
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import spearmanr, ttest_rel, wilcoxon

ROOT = Path(__file__).resolve().parents[1]
METRICS = ROOT / "metrics"
METRICS_CARRY = METRICS / "carryover"
METRICS_MID = METRICS / "carryover_midframe"
REPORTS = ROOT / "reports"
FIGS = REPORTS / "figures"
ANNOT = ROOT / "annotations" / "failure_annotations.csv"

PRIMARY = ("lpips_anchor_to_first", "arcface_identity_anchor_to_first")


def mean_field(d: dict, key: str) -> float | None:
    v = d.get(key)
    if isinstance(v, dict) and "mean" in v:
        return float(v["mean"])
    return None


def load_raft_flow(folder: Path) -> dict[str, float]:
    """Map filename-stem -> RAFT flow mean. Skips files lacking the field."""
    out: dict[str, float] = {}
    for p in folder.glob("*_raft_flow.json"):
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
            v = d.get("optical_flow_warping_error_RAFT")
            if isinstance(v, dict) and "mean" in v:
                stem = p.stem.replace("_raft_flow", "")
                out[stem] = float(v["mean"])
        except Exception as e:
            print(f"  skip {p.name}: {e}")
    return out


def load_full_metrics_dir(folder: Path) -> dict[str, dict]:
    """Map filename-stem -> dict of metric means."""
    out: dict[str, dict] = {}
    for p in folder.glob("*_full_metrics.json"):
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
            stem = p.stem.replace("_full_metrics", "")
            row = {"prompt_id": d.get("prompt_id"),
                   "num_frames": d.get("num_frames"),
                   "arcface_detected_frames": d.get("arcface_detected_frames")}
            for k in [
                "ssim_consecutive", "ssim_anchor_to_first",
                "lpips_consecutive", "lpips_anchor_to_first",
                "clip_prompt_similarity", "clip_frame_to_frame_similarity",
                "clip_anchor_to_first_similarity",
                "optical_flow_warping_error_proxy",
                "arcface_identity_anchor_to_first",
            ]:
                row[k] = mean_field(d, k)
            out[stem] = row
        except Exception as e:
            print(f"  skip {p.name}: {e}")
    return out


def parse_lambda(stem: str) -> tuple[str, float | None]:
    if "__lambda" in stem:
        pid, tag = stem.split("__lambda", 1)
        try:
            lam = int(tag[:3]) / 100.0
        except Exception:
            lam = None
        return pid, lam
    return stem, None


def holm_bonferroni(pvals: dict[str, float], alpha: float = 0.05) -> dict[str, bool]:
    items = sorted([(p, k) for k, p in pvals.items() if not np.isnan(p)])
    m = len(items)
    rej = {k: False for k in pvals}
    for rank, (p, k) in enumerate(items):
        if p <= alpha / (m - rank):
            rej[k] = True
        else:
            break
    return rej


# =====================================================================
# E1 -- RAFT vs Farneback comparison
# =====================================================================
def analyze_E1() -> dict:
    print("\n=== E1: RAFT vs Farneback ===")
    base_summary = pd.read_csv(METRICS / "baseline_summary.csv")
    base_raft = load_raft_flow(METRICS)
    carry_raft = load_raft_flow(METRICS_CARRY)

    if not base_raft:
        print("  No RAFT baseline files found — skipping E1.")
        return {}

    rows = []
    for _, r in base_summary.iterrows():
        pid = r["prompt_id"]
        if pid not in base_raft:
            continue
        rows.append({
            "prompt_id": pid,
            "subject_category": r["subject_category"],
            "motion_category": r["motion_category"],
            "farneback_mean": float(r["flow_error_proxy_mean"]),
            "raft_mean": base_raft[pid],
        })
    df = pd.DataFrame(rows)
    df.to_csv(REPORTS / "extension_E1_raft_comparison.csv", index=False)

    if len(df) >= 5:
        rho, p_spearman = spearmanr(df["farneback_mean"], df["raft_mean"])
        print(f"  Baseline Spearman ρ(Farneback, RAFT) = {rho:.3f}  (p = {p_spearman:.3g})")
    else:
        rho, p_spearman = float("nan"), float("nan")

    # Plot Farneback vs RAFT scatter for baselines
    fig, ax = plt.subplots(figsize=(7, 6))
    ax.scatter(df["farneback_mean"], df["raft_mean"], c="#1F3864", alpha=0.7,
               edgecolor="black", s=60)
    ax.set_xlabel("Farneback flow error (baseline)")
    ax.set_ylabel("RAFT flow error (baseline)")
    ax.set_title(f"E1: Farneback vs RAFT on baselines  (Spearman ρ={rho:.3f})",
                 fontsize=12, fontweight="bold", color="#1F3864")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(True, linestyle="--", alpha=0.4)
    plt.tight_layout()
    fig.savefig(FIGS / "ext_E1_raft_vs_farneback.png", dpi=140)
    plt.close(fig)

    # If carry-over RAFT files exist, compute the carry-over flow comparison
    carry_summary = {}
    if carry_raft:
        # Build per-prompt RAFT for carry-over at lambda=0.5 (the canonical comparison)
        baseline_pid_to_raft = base_raft
        carry_rows = []
        for stem, raft_val in carry_raft.items():
            pid, lam = parse_lambda(stem)
            if lam == 0.5 and pid in baseline_pid_to_raft:
                carry_rows.append({
                    "prompt_id": pid,
                    "baseline_raft": baseline_pid_to_raft[pid],
                    "carryover_raft_l050": raft_val,
                })
        if carry_rows:
            cdf = pd.DataFrame(carry_rows)
            cdf["delta"] = cdf["carryover_raft_l050"] - cdf["baseline_raft"]
            if len(cdf) >= 2:
                t_stat, t_p = ttest_rel(cdf["baseline_raft"], cdf["carryover_raft_l050"])
                w_stat, w_p = wilcoxon(cdf["baseline_raft"], cdf["carryover_raft_l050"])
                carry_summary = {
                    "n_pairs": int(len(cdf)),
                    "baseline_mean": float(cdf["baseline_raft"].mean()),
                    "carryover_mean": float(cdf["carryover_raft_l050"].mean()),
                    "delta_mean": float(cdf["delta"].mean()),
                    "t_p": float(t_p),
                    "wilcoxon_p": float(w_p),
                }
                print(f"  Carry-over RAFT vs baseline RAFT (lambda=0.5):"
                      f" {carry_summary['baseline_mean']:.2f} -> {carry_summary['carryover_mean']:.2f}"
                      f" (delta {carry_summary['delta_mean']:+.2f}, t-p={t_p:.3g}, w-p={w_p:.3g})")
    return {"spearman_rho": rho, "spearman_p": p_spearman, "carry_summary": carry_summary,
            "n_baseline": len(df)}


# =====================================================================
# E2 -- lambda sweep
# =====================================================================
def analyze_E2() -> dict:
    print("\n=== E2: Lambda sweep ===")
    base_summary = pd.read_csv(METRICS / "baseline_summary.csv").set_index("prompt_id")
    carry_metrics = load_full_metrics_dir(METRICS_CARRY)

    rows = []
    for stem, m in carry_metrics.items():
        pid, lam = parse_lambda(stem)
        if lam is None:
            continue
        if pid not in base_summary.index:
            continue
        b = base_summary.loc[pid]
        row = {
            "prompt_id": pid,
            "lambda": lam,
            "subject_category": b["subject_category"],
            "motion_category": b["motion_category"],
            "baseline_lpips_anchor": float(b["lpips_anchor_mean"]),
            "carryover_lpips_anchor": m["lpips_anchor_to_first"],
            "baseline_arcface": b["arcface_identity_anchor_mean"] if not pd.isna(
                b["arcface_identity_anchor_mean"]) else None,
            "carryover_arcface": m["arcface_identity_anchor_to_first"],
            "baseline_flow": float(b["flow_error_proxy_mean"]),
            "carryover_flow": m["optical_flow_warping_error_proxy"],
        }
        rows.append(row)
    df = pd.DataFrame(rows)
    df.to_csv(REPORTS / "extension_E2_lambda_sweep.csv", index=False)

    # Per-lambda summary: mean deltas on primary endpoints
    summary_rows = []
    for lam in sorted(df["lambda"].dropna().unique()):
        sub = df[df["lambda"] == lam]
        lpips_delta = (sub["carryover_lpips_anchor"] - sub["baseline_lpips_anchor"]).mean()
        arc_sub = sub.dropna(subset=["baseline_arcface", "carryover_arcface"])
        arc_delta = (arc_sub["carryover_arcface"] - arc_sub["baseline_arcface"]).mean() if len(arc_sub) > 0 else np.nan
        flow_delta = (sub["carryover_flow"] - sub["baseline_flow"]).mean()
        summary_rows.append({
            "lambda": lam, "n_prompts": len(sub),
            "lpips_anchor_delta_mean": round(lpips_delta, 4),
            "arcface_identity_delta_mean": round(arc_delta, 4) if not np.isnan(arc_delta) else None,
            "flow_error_delta_mean": round(flow_delta, 3),
            "n_arcface": len(arc_sub),
        })
    summary = pd.DataFrame(summary_rows).sort_values("lambda")
    summary.to_csv(REPORTS / "extension_E2_lambda_sweep_summary.csv", index=False)
    print(summary.to_string(index=False))

    # Plot lambda curve
    if len(summary) >= 2:
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
        ax1.plot(summary["lambda"], summary["lpips_anchor_delta_mean"], "o-",
                 color="#DC2626", linewidth=2, markersize=8)
        ax1.axhline(0, color="black", linewidth=0.5)
        ax1.set_xlabel("lambda (IP-Adapter scale)")
        ax1.set_ylabel("LPIPS-anchor delta (carry-over - baseline)")
        ax1.set_title("E2: LPIPS-anchor improvement vs lambda\n(more negative = bigger improvement)",
                      fontsize=11, fontweight="bold", color="#1F3864")
        ax1.grid(True, linestyle="--", alpha=0.4)
        ax1.spines["top"].set_visible(False)
        ax1.spines["right"].set_visible(False)

        ax2.plot(summary["lambda"], summary["arcface_identity_delta_mean"], "o-",
                 color="#16A34A", linewidth=2, markersize=8)
        ax2.axhline(0, color="black", linewidth=0.5)
        ax2.set_xlabel("lambda (IP-Adapter scale)")
        ax2.set_ylabel("ArcFace identity delta (carry-over - baseline)")
        ax2.set_title("E2: ArcFace identity improvement vs lambda\n(higher = bigger improvement)",
                      fontsize=11, fontweight="bold", color="#1F3864")
        ax2.grid(True, linestyle="--", alpha=0.4)
        ax2.spines["top"].set_visible(False)
        ax2.spines["right"].set_visible(False)
        plt.tight_layout()
        fig.savefig(FIGS / "ext_E2_lambda_curve.png", dpi=140)
        plt.close(fig)

    return {"lambda_summary": summary.to_dict("records"), "n_rows": len(df)}


# =====================================================================
# E3 -- middle-frame vs frame-0
# =====================================================================
def analyze_E3() -> dict:
    print("\n=== E3: Middle-frame vs Frame-0 (both at lambda=0.5) ===")
    frame0 = {k: v for k, v in load_full_metrics_dir(METRICS_CARRY).items()
              if parse_lambda(k)[1] == 0.5}
    midframe = load_full_metrics_dir(METRICS_MID)

    if not midframe:
        print("  No middle-frame files found — skipping E3.")
        return {}

    rows = []
    for stem, mid in midframe.items():
        pid, _ = parse_lambda(stem)
        # find the frame-0 equivalent
        match = next((v for k, v in frame0.items() if v["prompt_id"] == pid), None)
        if match is None:
            continue
        rows.append({
            "prompt_id": pid,
            "lpips_anchor_frame0": match["lpips_anchor_to_first"],
            "lpips_anchor_midframe": mid["lpips_anchor_to_first"],
            "arcface_frame0": match["arcface_identity_anchor_to_first"],
            "arcface_midframe": mid["arcface_identity_anchor_to_first"],
            "flow_frame0": match["optical_flow_warping_error_proxy"],
            "flow_midframe": mid["optical_flow_warping_error_proxy"],
        })
    df = pd.DataFrame(rows)
    df.to_csv(REPORTS / "extension_E3_midframe_vs_frame0.csv", index=False)

    # Paired tests on each primary endpoint
    results = {}
    for metric, lower_better in [("lpips_anchor", True), ("arcface", False)]:
        sub = df.dropna(subset=[f"{metric}_frame0", f"{metric}_midframe"])
        if len(sub) >= 2:
            f0 = sub[f"{metric}_frame0"].values
            mid = sub[f"{metric}_midframe"].values
            t_stat, t_p = ttest_rel(f0, mid)
            try:
                w_stat, w_p = wilcoxon(f0, mid)
            except Exception:
                w_stat, w_p = float("nan"), float("nan")
            results[metric] = {
                "n": len(sub),
                "frame0_mean": float(f0.mean()),
                "midframe_mean": float(mid.mean()),
                "delta": float((mid - f0).mean()),
                "t_p": float(t_p),
                "wilcoxon_p": float(w_p) if not np.isnan(w_p) else None,
            }
            improved = (results[metric]["delta"] < 0) if lower_better else (results[metric]["delta"] > 0)
            print(f"  {metric}: frame0={results[metric]['frame0_mean']:.4f},"
                  f" midframe={results[metric]['midframe_mean']:.4f},"
                  f" delta={results[metric]['delta']:+.4f},"
                  f" t-p={t_p:.3g}, w-p={results[metric]['wilcoxon_p']},"
                  f" midframe {'WINS' if improved else 'LOSES'}")

    # Plot
    if not df.empty:
        fig, axes = plt.subplots(1, 2, figsize=(12, 5))
        for ax, (metric, label) in zip(axes,
                                       [("lpips_anchor", "LPIPS anchor (lower=better)"),
                                        ("arcface", "ArcFace identity (higher=better)")]):
            sub = df.dropna(subset=[f"{metric}_frame0", f"{metric}_midframe"])
            ax.scatter(sub[f"{metric}_frame0"], sub[f"{metric}_midframe"],
                       c="#1F3864", alpha=0.6, edgecolor="black", s=55)
            lo = min(sub[f"{metric}_frame0"].min(), sub[f"{metric}_midframe"].min())
            hi = max(sub[f"{metric}_frame0"].max(), sub[f"{metric}_midframe"].max())
            ax.plot([lo, hi], [lo, hi], "k--", linewidth=0.8, label="frame0 = midframe")
            ax.set_xlabel(f"{metric} (frame-0 reference)")
            ax.set_ylabel(f"{metric} (middle-frame reference)")
            ax.set_title(label, fontsize=11, fontweight="bold", color="#1F3864")
            ax.legend(loc="best", fontsize=9)
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)
            ax.grid(True, linestyle="--", alpha=0.4)
        plt.tight_layout()
        fig.savefig(FIGS / "ext_E3_midframe_vs_frame0.png", dpi=140)
        plt.close(fig)
    return results


# =====================================================================
# E4 -- failure-targeted analysis (LOCAL, uses existing data)
# =====================================================================
def analyze_E4() -> dict:
    print("\n=== E4: Failure-targeted carry-over (selectivity analysis) ===")
    base = pd.read_csv(METRICS / "baseline_summary.csv")
    # Predicted-bad: anchor SSIM in lower half OR lpips_anchor in upper half OR annotated severe/high in any failure type
    median_ssim = base["ssim_anchor_mean"].median()
    median_lpips = base["lpips_anchor_mean"].median()
    annotated_bad: set[str] = set()
    if ANNOT.exists():
        ann = pd.read_csv(ANNOT)
        bad_types = {"Structural Deformation", "Object / Identity Drift",
                     "Extra Limb / Object Hallucination"}
        annotated_bad = set(ann.loc[ann["failure_type"].isin(bad_types) &
                                    ann["severity"].isin(["severe", "high"]),
                                    "prompt_id"].dropna().tolist())

    def is_predicted_bad(row) -> bool:
        if row["ssim_anchor_mean"] < median_ssim:
            return True
        if row["lpips_anchor_mean"] > median_lpips:
            return True
        if row["prompt_id"] in annotated_bad:
            return True
        return False

    base["predicted_bad"] = base.apply(is_predicted_bad, axis=1)
    print(f"  Predicted-bad: {base['predicted_bad'].sum()} / {len(base)} prompts")

    # Use the existing carry-over metrics at lambda=0.5 (main result)
    carry_metrics = load_full_metrics_dir(METRICS_CARRY)
    lam_05 = {v["prompt_id"]: v for k, v in carry_metrics.items() if parse_lambda(k)[1] == 0.5}

    rows = []
    for _, r in base.iterrows():
        pid = r["prompt_id"]
        if pid not in lam_05:
            continue
        c = lam_05[pid]
        rows.append({
            "prompt_id": pid,
            "predicted_bad": bool(r["predicted_bad"]),
            "subject_category": r["subject_category"],
            "motion_category": r["motion_category"],
            "delta_lpips_anchor": c["lpips_anchor_to_first"] - r["lpips_anchor_mean"],
            "delta_arcface": (c["arcface_identity_anchor_to_first"] - r["arcface_identity_anchor_mean"])
                             if c.get("arcface_identity_anchor_to_first") is not None
                             and not pd.isna(r["arcface_identity_anchor_mean"]) else None,
            "delta_flow_error": c["optical_flow_warping_error_proxy"] - r["flow_error_proxy_mean"],
        })
    df = pd.DataFrame(rows)
    df.to_csv(REPORTS / "extension_E4_failure_targeted.csv", index=False)

    summary = df.groupby("predicted_bad").agg(
        n=("prompt_id", "count"),
        mean_lpips_delta=("delta_lpips_anchor", "mean"),
        mean_arcface_delta=("delta_arcface", "mean"),
        mean_flow_delta=("delta_flow_error", "mean"),
    )
    print(summary.to_string())

    # Plot: deltas split by predicted_bad
    if not df.empty:
        fig, ax = plt.subplots(figsize=(8, 5))
        cats = [("Predicted GOOD", df[~df["predicted_bad"]]), ("Predicted BAD", df[df["predicted_bad"]])]
        x = np.arange(2)
        width = 0.35
        lpips_means = [c["delta_lpips_anchor"].mean() for _, c in cats]
        flow_means = [c["delta_flow_error"].mean() for _, c in cats]
        ax.bar(x - width / 2, lpips_means, width, label="ΔLPIPS-anchor (more negative=better)",
               color="#DC2626", edgecolor="#7F1D1D")
        ax.bar(x + width / 2, [f / 50 for f in flow_means], width,
               label="ΔFlow error / 50 (more negative=better)", color="#1F3864", edgecolor="black")
        ax.set_xticks(x)
        ax.set_xticklabels([c[0] for c in cats])
        ax.axhline(0, color="black", linewidth=0.5)
        ax.set_ylabel("Mean delta (carry-over - baseline)")
        ax.set_title("E4: Carry-over benefit, predicted-bad vs predicted-good prompts",
                     fontsize=11, fontweight="bold", color="#1F3864")
        ax.legend(loc="best", fontsize=9)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        plt.tight_layout()
        fig.savefig(FIGS / "ext_E4_failure_targeted.png", dpi=140)
        plt.close(fig)
    return summary.to_dict()


def write_consolidated_report(e1, e2, e3, e4) -> None:
    out = REPORTS / "extensions_consolidated.md"
    lines = [
        "# Semester-2 Extensions — Consolidated Results",
        "",
        "Generated by `scripts/analyze_extensions.py` after the Vast download.",
        "",
        "## E1 — RAFT vs Farneback",
        "",
        f"- Baseline Spearman rho(Farneback, RAFT) = {e1.get('spearman_rho', float('nan')):.3f}"
        f" (p = {e1.get('spearman_p', float('nan')):.3g})",
        f"- See `extension_E1_raft_comparison.csv` and `figures/ext_E1_raft_vs_farneback.png`.",
        "",
        "## E2 — Lambda sweep",
        "",
        f"- Total prompt-lambda rows analysed: {e2.get('n_rows', 0)}",
        "- See `extension_E2_lambda_sweep.csv`, `extension_E2_lambda_sweep_summary.csv`,"
        " and `figures/ext_E2_lambda_curve.png`.",
        "",
        "## E3 — Middle-frame vs Frame-0",
        "",
    ]
    for metric, info in (e3 or {}).items():
        lines.append(
            f"- **{metric}**: frame0={info['frame0_mean']:.4f},"
            f" midframe={info['midframe_mean']:.4f},"
            f" delta={info['delta']:+.4f},"
            f" t-p={info['t_p']:.3g},"
            f" Wilcoxon-p={info['wilcoxon_p']}"
        )
    lines += [
        "- See `extension_E3_midframe_vs_frame0.csv` and `figures/ext_E3_midframe_vs_frame0.png`.",
        "",
        "## E4 — Failure-targeted application",
        "",
        "- See `extension_E4_failure_targeted.csv` and `figures/ext_E4_failure_targeted.png`.",
        "",
        "## Interpretation against pre-registered criteria",
        "",
        "(Fill in after reading the numbers above. The pre-registered criteria are in"
        " `reports/semester2_extensions_plan.md`.)",
    ]
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"\nWrote {out}")


def main() -> int:
    REPORTS.mkdir(parents=True, exist_ok=True)
    FIGS.mkdir(parents=True, exist_ok=True)

    e1 = analyze_E1()
    e2 = analyze_E2()
    e3 = analyze_E3()
    e4 = analyze_E4()

    write_consolidated_report(e1, e2, e3, e4)
    print("\nAll extension analyses complete.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
