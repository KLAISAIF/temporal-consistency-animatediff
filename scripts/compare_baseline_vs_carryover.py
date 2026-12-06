"""Compare baseline and carry-over metric outputs.

Runs paired tests on every metric in the improved suite and applies
Holm-Bonferroni correction for multiplicity. Also runs a non-parametric
Wilcoxon signed-rank test alongside the paired t-test, since several
metric distributions (LPIPS, flow error) are non-normal.

Direction convention: for each metric, "improved" means the carry-over
result moves in the direction of better temporal consistency.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.stats import ttest_rel, wilcoxon


ROOT = Path(__file__).resolve().parents[1]

# Each entry: metric key -> "higher_is_better" | "lower_is_better"
METRIC_KEYS = {
    "ssim_consecutive": "higher_is_better",
    "ssim_anchor_to_first": "higher_is_better",
    "lpips_consecutive": "lower_is_better",
    "lpips_anchor_to_first": "lower_is_better",
    "clip_prompt_similarity": "higher_is_better",
    "clip_frame_to_frame_similarity": "higher_is_better",
    "clip_anchor_to_first_similarity": "higher_is_better",
    "optical_flow_warping_error_proxy": "lower_is_better",
    "arcface_identity_anchor_to_first": "higher_is_better",
}

# Pre-specified primary endpoints (used for headline conclusion under Holm).
# All other metrics are secondary / exploratory.
PRIMARY_ENDPOINTS = (
    "lpips_anchor_to_first",
    "arcface_identity_anchor_to_first",
)


def metric_mean(data: dict, key: str) -> float | None:
    value = data.get(key)
    if isinstance(value, dict) and "mean" in value:
        return float(value["mean"])
    return None


def load_json_files(folder: Path) -> dict[str, dict]:
    loaded = {}
    for path in folder.glob("*_full_metrics.json"):
        data = json.loads(path.read_text(encoding="utf-8"))
        loaded[data["prompt_id"]] = data
    return loaded


def holm_bonferroni(pvalues: dict[str, float], alpha: float = 0.05) -> dict[str, bool]:
    """Holm-Bonferroni step-down. Returns {key: rejected_at_alpha}."""
    items = sorted([(p, key) for key, p in pvalues.items() if not np.isnan(p)])
    m = len(items)
    rejected: dict[str, bool] = {key: False for key in pvalues}
    for rank, (p, key) in enumerate(items):
        threshold = alpha / (m - rank)
        if p <= threshold:
            rejected[key] = True
        else:
            break  # step-down: stop at first non-rejection
    return rejected


def main() -> int:
    parser = argparse.ArgumentParser(description="Compare baseline and carry-over metric outputs.")
    parser.add_argument("--baseline-dir", default="metrics/baseline")
    parser.add_argument("--carryover-dir", default="metrics/carryover")
    parser.add_argument("--output", default="metrics/comparison_summary.json")
    parser.add_argument("--alpha", type=float, default=0.05,
                        help="Family-wise error rate for Holm-Bonferroni correction.")
    args = parser.parse_args()

    baseline_dir = ROOT / args.baseline_dir
    carryover_dir = ROOT / args.carryover_dir
    baseline = load_json_files(baseline_dir)
    carryover = load_json_files(carryover_dir)
    common_ids = sorted(set(baseline) & set(carryover))
    if not common_ids:
        raise ValueError("No matching prompt IDs found between baseline and carry-over metrics.")

    per_metric = {}
    pvals_t = {}
    pvals_wilcoxon = {}

    for key, direction in METRIC_KEYS.items():
        before, after = [], []
        for prompt_id in common_ids:
            b = metric_mean(baseline[prompt_id], key)
            a = metric_mean(carryover[prompt_id], key)
            if b is not None and a is not None:
                before.append(b)
                after.append(a)

        if len(before) < 2:
            per_metric[key] = {"status": "not enough paired values",
                               "direction": direction, "num_pairs": len(before)}
            continue

        before_arr = np.asarray(before)
        after_arr = np.asarray(after)
        delta = after_arr - before_arr
        improved = (delta.mean() > 0) if direction == "higher_is_better" else (delta.mean() < 0)

        t_stat, t_p = ttest_rel(before_arr, after_arr)
        try:
            w_stat, w_p = wilcoxon(before_arr, after_arr, zero_method="wilcox")
        except ValueError:  # all-zero differences
            w_stat, w_p = float("nan"), float("nan")

        pvals_t[key] = float(t_p)
        pvals_wilcoxon[key] = float(w_p)

        per_metric[key] = {
            "direction": direction,
            "baseline_mean": float(before_arr.mean()),
            "carryover_mean": float(after_arr.mean()),
            "delta_mean": float(delta.mean()),
            "improved_direction": bool(improved),
            "paired_t_statistic": float(t_stat),
            "paired_t_pvalue": float(t_p),
            "wilcoxon_statistic": float(w_stat) if not np.isnan(w_stat) else None,
            "wilcoxon_pvalue": float(w_p) if not np.isnan(w_p) else None,
            "num_pairs": len(before),
        }

    rejected_t = holm_bonferroni(pvals_t, alpha=args.alpha)
    rejected_w = holm_bonferroni(pvals_wilcoxon, alpha=args.alpha)
    for key in per_metric:
        per_metric[key]["holm_significant_t_test"] = bool(rejected_t.get(key, False))
        per_metric[key]["holm_significant_wilcoxon"] = bool(rejected_w.get(key, False))

    primary_significant = [
        k for k in PRIMARY_ENDPOINTS
        if per_metric.get(k, {}).get("holm_significant_t_test")
        and per_metric.get(k, {}).get("improved_direction")
    ]

    summary = {
        "num_matched_prompts": len(common_ids),
        "alpha_family_wise": args.alpha,
        "correction": "Holm-Bonferroni",
        "primary_endpoints": list(PRIMARY_ENDPOINTS),
        "primary_endpoints_significantly_improved": primary_significant,
        "metrics": per_metric,
    }

    output = ROOT / args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

