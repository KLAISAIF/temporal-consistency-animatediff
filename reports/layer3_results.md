# Layer 3 Results — Frame Embedding Carry-Over (IP-Adapter)

Date: 2026-06-04

## Headline

**Both pre-specified primary endpoints improved with high statistical significance after Holm-Bonferroni correction.**

| Primary endpoint | Baseline | Carry-Over (λ=0.5) | Δ | t-test p | Holm-significant? |
|---|---:|---:|---:|---:|:---:|
| LPIPS anchor-to-first ↓ | 0.234 | **0.169** | **−28%** | 1.23e-05 | ✅ |
| ArcFace identity anchor ↑ | 0.557 | **0.653** | **+17%** | 8.6e-03 | ✅ |

ArcFace was tested on the 10 human videos where faces were detectable; LPIPS on all 39 paired prompts.

## Full secondary results (7 of 9 metrics significantly improved)

| Metric | Direction | Δ % | t-test p | Wilcoxon p | Holm t | Holm W |
|---|:---:|---:|---:|---:|:---:|:---:|
| SSIM consecutive | ↑ | +9.0 | 5.5e-05 | 8.6e-09 | ✅ | ✅ |
| SSIM anchor-to-first | ↑ | +17.0 | 5.0e-06 | 1.6e-08 | ✅ | ✅ |
| LPIPS consecutive | ↓ | −34.9 | 4.8e-08 | 1.8e-08 | ✅ | ✅ |
| **LPIPS anchor-to-first** ⭐ | ↓ | **−27.8** | 1.2e-05 | 4.1e-07 | ✅ | ✅ |
| CLIP prompt similarity | ↓ | −1.4 | 0.09 | 0.07 | ✗ | ✗ |
| CLIP frame-to-frame | ↑ | +0.3 | 1.3e-04 | 3.0e-05 | ✅ | ✅ |
| CLIP anchor-to-first | ↑ | +0.6 | 0.07 | 7.8e-03 | ✗ | ✅ |
| Optical flow warping error | ↓ | −44.4 | 3.4e-06 | 6.3e-09 | ✅ | ✅ |
| **ArcFace identity anchor** ⭐ | ↑ | **+17.2** | 8.6e-03 | 1.4e-02 | ✅ | ✅ |

⭐ pre-specified primary endpoint.

The only metric where carry-over does *worse* than baseline is `clip_prompt_similarity` (−1.4%, not statistically significant). This is the expected IP-Adapter trade-off: biasing the generation toward the reference image slightly reduces text-prompt alignment. The effect size is tiny and does not survive multiple-comparison correction.

## Method recap

- 39 baseline videos generated from the prompt battery (May 2026).
- 78 carry-over videos generated 2026-06-03 (39 prompts × 2 λ values, IP-Adapter with frame 0 of baseline as reference image).
- Same prompts, same seeds, same all other settings — only IP-Adapter loaded with `λ ∈ {0.3, 0.5}`.
- Paired t-test + paired Wilcoxon signed-rank, family-wise α=0.05 controlled via Holm-Bonferroni across all 9 metrics.
- Implementation: `scripts/generate_carryover.py`, `scripts/compare_baseline_vs_carryover.py`.

## Visual validation (3-prompt pilot)

Before the full ablation, three prompts were visually inspected to confirm the metrics weren't lying:

1. **`human_static_detailed_001` (good anchor):** carry-over preserves the woman in blue jacket — minor difference (slightly less natural blinking) but no quality regression.
2. **`human_dynamic_simple_001` (basketball, worst-case from baseline):** *"no weird hand appearing, no second basketball"* — the two Extra Limb / Hallucination artifacts that defined this video at baseline are **eliminated**. Some new minor weirdness (stretched hands) but no major artifacts.
3. **`animal_dynamic_detailed_001` (horse galloping):** *"horse moves normally, only one back leg disappears at the end — huge improvement in consistency."* The leg-tail morphing pattern is mostly resolved. Crucially, the horse still moves (flow error dropped because the artifacts are gone, not because motion is gone).

## Interpretation

Carry-over via IP-Adapter delivers exactly what the proposal hypothesised: a soft temporal memory that biases each frame toward an early-frame reference, reducing identity drift and structural deformation without retraining the base model.

The biggest gains are on the categories you predicted in Layer 2:
- **Object / Identity Drift** (5 baseline cases) → ArcFace identity +17%, LPIPS anchor −28%.
- **Structural Deformation** (8 baseline cases) → SSIM anchor +17%, flow error −44%.
- **Extra Limb / Object Hallucination** (2 baseline cases) → visually eliminated on the basketball pilot.

The categories carry-over does NOT help (consistent with the design notes):
- **Anatomical micro-failures** (fingers, beak) — CLIP image features at ~768-dim are too coarse to preserve small articulated details. Future work could try a hand-specialised adapter.
- **Prompt Under-Motion** — IP-Adapter biases toward STATIC reference, so by construction it cannot fix the under-motion failure mode. Indeed, the only metric trending wrong is `clip_prompt_similarity` (−1.4%), consistent with this trade-off.

## Lambda choice

λ=0.5 was used for the headline statistics. The λ=0.3 results are also significant on most metrics but with smaller effect sizes. λ=0.5 is recommended as the operating point because:
- The good-anchor case (`human_static_detailed_001`) was not degraded at λ=0.5 (ArcFace 0.914 → 0.939).
- The bad cases improved more at λ=0.5 than at λ=0.3 in the pilot.
- λ=0.5 does not over-constrain the video — flow error dropped 44% but motion is visually preserved.

## Caveats and limitations

1. **The reference image is frame 0 of the baseline.** If frame 0 already contains a failure (e.g., the horse's morphed leg), carry-over will reproduce it. A future variant could use a manually-selected or auto-selected "clean" reference frame.
2. **CLIP image features (~768-dim) are not granular enough** for small articulated structures (fingers, beaks). This is a documented blind spot.
3. **`clip_prompt_similarity` trades down 1.4%.** Not significant under Holm but worth disclosure: IP-Adapter weakens text conditioning slightly. For prompts where text faithfulness is critical, λ should be tuned lower.
4. **N=10 for ArcFace** (only human prompts with detectable faces in both baseline AND carry-over). Confidence intervals are wider on this primary endpoint than on the other 8.

## Files generated for this analysis

- `metrics/comparison_summary.json` — full statistical comparison output.
- `reports/carryover_per_prompt_comparison.csv` — long-form per-prompt × per-metric deltas.
- `reports/carryover_summary_table.csv` — one-row-per-metric aggregate.
- `reports/figures/carryover_metric_deltas.png` — bar chart of per-metric improvement %.
- `reports/figures/carryover_arcface_per_prompt.png` — slope plot per human prompt.
- `reports/figures/carryover_lpips_anchor_per_prompt.png` — paired bar chart per prompt.
- `reports/figures/carryover_by_motion_type.png` — primary endpoints split by motion category.
