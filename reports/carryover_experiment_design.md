# Frame Embedding Carry-Over Experiment Design

This is the planned Layer 3 experiment. The full architectural reasoning and the
gap between the proposal and AnimateDiff's actual generation procedure are in
[`layer3_design_notes.md`](layer3_design_notes.md). This file is the operational
runbook.

## Baseline

Already generated: 39 videos in `videos_baseline/` with full metric coverage in
`metrics/baseline_summary.csv` (9 metrics per video).

## Carry-Over Variant

For each baseline video, generate a paired carry-over video with:
- **Same prompt, same seed, same scheduler, same num_frames, same resolution,
  same inference steps, same negative prompt.**
- Plus: **IP-Adapter** (CLIP-ViT-H image features) loaded onto the pipeline,
  conditioned on frame 0 of the baseline video.
- Plus: **`λ` carry-over strength** in `[0.3, 0.5]` (pilot range).

Mechanism, scripts, and rationale: see `layer3_design_notes.md`.

## Pilot — Run This First

```bash
# On a Vast.ai RTX 3090 (or equivalent):
python scripts/run_carryover_pilot.py
```

Generates 6 videos (3 prompts × 2 λ values), runs metrics, prints a manual-review
checklist. Expected GPU time: ~10-15 min.

## Full Ablation — Only if Pilot is Promising

If the pilot shows visible improvement on at least one target prompt:

```bash
# Loop generate_carryover.py over all 39 prompts at the best lambda.
# (Pilot result decides which lambda; if both lambdas help, run both.)
for id in $(cut -d, -f1 prompts/prompt_battery.csv | tail -n +2) \
          $(cut -d, -f1 prompts/pilot_prompts.csv | tail -n +2); do
  python scripts/generate_carryover.py --prompt-id "$id" --lambda 0.5 --skip-existing
done

# Compute metrics on all carry-over videos.
python scripts/run_improved_metrics.py    # adapt to scan videos_carryover/ — TODO

# Paired statistical comparison.
python scripts/compare_baseline_vs_carryover.py \
    --baseline-dir metrics \
    --carryover-dir metrics/carryover
```

## Comparison & Success Criterion

Run `scripts/compare_baseline_vs_carryover.py` (already updated 2026-06-01).

Primary endpoints (pre-specified):
- `lpips_anchor_to_first` — must DECREASE
- `arcface_identity_anchor_to_first` — must INCREASE

Family-wise α=0.05 via Holm-Bonferroni across all 9 metrics; paired t-test +
paired Wilcoxon signed-rank both reported.

**Report split by motion category** (static / smooth_camera / dynamic_action).
The week-1 violinist finding showed smooth_camera prompts confound ArcFace and
LPIPS due to camera zoom; do not aggregate over all categories blindly.

## Important Limitation

Do not train a new model. This is an inference-time experiment only. IP-Adapter
weights are loaded from the pretrained `h94/IP-Adapter` checkpoint and used as-is.

## Confounders to Watch For

1. **Reference frame may itself contain a failure.** If `animal_dynamic_detailed_001`
   frame 0 already shows the leg→tail issue, carry-over will faithfully reproduce it.
2. **High λ may freeze the video.** Watch for `flow_error_proxy` dropping FAR below
   baseline — that would indicate the model is over-constrained and the video has
   become almost static (which is a different failure).
3. **CLIP-based image features may leak prompt-like semantics.** Probably not an
   issue at λ ≤ 0.5; revisit if outputs look prompt-overfit.
