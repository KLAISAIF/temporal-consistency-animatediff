# Semester-2 Extensions — Plan and Pre-Registered Success Criteria

Date written: 2026-06-04 (before any extension experiment is run)

## Why pre-register

Layers 1, 2, and 3 are complete and produced a publishable positive result
(both primary endpoints survived Holm-Bonferroni). The extensions described
below are designed to strengthen the Semester-2 contribution by characterising
*how* and *when* carry-over helps. To keep the analysis honest and avoid
goalpost-moving after seeing the numbers, success criteria for each extension
are written here before any code runs.

A null result on any extension is acceptable and publishable — it becomes a
methodology finding rather than a positive result. The existing Layer 3 result
is the floor; nothing below depends on the extensions to be defendable.

## Extension scope (4 sub-experiments, one Vast session)

| Ext | Question | Compute |
|---|---|---|
| **E1 — RAFT upgrade** | Does swapping Farneback for RAFT change the flow-error rankings or the Layer 3 conclusion? | ~30 min, 156 videos re-scored |
| **E2 — λ sweep** | Is the chosen λ=0.5 actually the best, or is there a different sweet spot? Does the improvement curve plateau or peak? | ~60 min, 78 new videos at λ ∈ {0.2, 0.7} |
| **E3 — Reference-frame ablation** | Does using the middle frame (frame 8) instead of frame 0 change the result? | ~30 min, 39 new videos at λ=0.5 with middle-frame reference |
| **E4 — Failure-targeted application** | Can the Semester-1 taxonomy predict which prompts will benefit from carry-over? Does selective application beat uniform application in efficiency terms? | local-only analysis on existing data |

Estimated total compute: ~2 hours on RTX 3090, ~EUR 2-3.

## Pre-registered success criteria

### E1 — RAFT optical flow

**Hypothesis:** RAFT and Farneback rank videos similarly when both estimate
the same underlying flow. The Layer 3 conclusion (Holm-significant flow-error
reduction under carry-over) should hold under either estimator.

| Outcome | Verdict | What we report |
|---|---|---|
| RAFT rankings correlate with Farneback (Spearman ρ > 0.7) AND carry-over flow-error remains Holm-significant under RAFT | **WIN** — Layer 3 conclusion robust to flow estimator | Replace Farneback proxy with RAFT in all final-thesis numbers |
| RAFT rankings correlate with Farneback (ρ > 0.7) but carry-over no longer Holm-significant under RAFT | **PARTIAL** — Farneback may have overstated the effect | Report both; thesis discusses estimator sensitivity |
| RAFT rankings DISAGREE strongly with Farneback (ρ < 0.7) | **METHODOLOGY FINDING** | Document the divergence; thesis presents both as a flow-metric comparison study |

### E2 — λ sweep

**Hypothesis:** Carry-over benefit increases with λ up to some peak λ*, then
degrades as IP-Adapter over-constrains the video and reduces motion.

We will add λ ∈ {0.2, 0.7} to the existing λ ∈ {0.3, 0.5} for a 4-point curve.

| Outcome | Verdict | What we report |
|---|---|---|
| Primary endpoints (LPIPS-anchor, ArcFace) improve monotonically from λ=0.2 to a peak at λ ∈ {0.3, 0.5, 0.7} and degrade beyond | **WIN** — clean dose-response curve | Curve becomes a headline figure in Sem-2 report |
| Primary endpoints improve monotonically across all 4 λ — no peak observed within tested range | **PARTIAL** — λ=0.7 is the new operating point; consider extending sweep | Add λ=0.85 in a follow-up run before locking results |
| Flow error drops below baseline static-prompt average at λ=0.7 | **CONCERN** — over-constrained; video may be near-frozen | Visually inspect; report as a documented limit |
| Curve is flat (no λ matters) | **NULL** | Honest finding: "carry-over strength insensitive to λ in [0.2, 0.7]"; suggests injection saturates at low strength |

### E3 — Reference-frame ablation

**Hypothesis:** Frame 0 is a reasonable default but not necessarily optimal.
The middle frame (frame 8 of a 16-frame clip) may carry more representative
features of the full motion, leading to better long-term consistency.

| Outcome | Verdict | What we report |
|---|---|---|
| Middle-frame variant beats frame-0 variant on AT LEAST ONE primary endpoint after Holm correction (N=39 pairs at λ=0.5) | **WIN** — recommend middle-frame as the new default | Middle-frame becomes the operating choice for Sem-2 thesis numbers |
| Middle-frame is statistically equivalent to frame-0 (no Holm-significant difference on either primary endpoint) | **NULL — DEFENSIBLE DEFAULT** | Report: "frame 0 is a defensible default; reference-frame choice within {0, middle} does not materially affect the result" |
| Frame-0 wins on at least one primary endpoint | **WIN FOR ORIGINAL** | Report: "frame 0 is the empirically best reference, supporting the choice made in the main experiment" |

### E4 — Failure-targeted carry-over

**Hypothesis:** Carry-over helps most on prompts that exhibit Identity Drift,
Structural Deformation, or Extra-Limb Hallucination (per the Semester-1
taxonomy). It is neutral or harmful on prompts exhibiting Prompt Under-Motion.
A selective policy that applies carry-over only to "predicted-bad" prompts
should achieve most of the gain at a fraction of the compute.

**Predicted-bad set:** prompts whose baseline ArcFace < median, OR baseline
LPIPS-anchor > median, OR are manually annotated with Structural Deformation /
Object Drift / Extra Limb in `annotations/failure_annotations.csv`.
**Predicted-good set:** all other prompts.

| Outcome | Verdict | What we report |
|---|---|---|
| Predicted-bad set shows BIGGER carry-over improvement than predicted-good set (effect size ratio ≥ 1.5×) | **WIN** — taxonomy is predictive | Selective application recommended; ties Sem-1 and Sem-2 |
| Effect sizes are similar across both sets (ratio in [0.7, 1.5]) | **PARTIAL** — carry-over is broadly beneficial regardless of failure prediction | Report: "no need for selectivity; apply uniformly" |
| Predicted-good set shows BIGGER improvement | **SURPRISE** — taxonomy is anti-predictive | Worth investigating; could reveal a missing failure mode |

## Statistical methodology (applies to all extensions)

- Paired test per prompt (baseline vs variant for E2/E3; carry-over set A vs carry-over set B for E4)
- Both paired t-test AND paired Wilcoxon signed-rank reported
- Family-wise α = 0.05 controlled via Holm-Bonferroni across the 9 metrics within each extension
- Pre-specified primary endpoints throughout: `lpips_anchor_to_first` (lower=better) and `arcface_identity_anchor_to_first` (higher=better)

## Compute budget

| Item | Estimate |
|---|---|
| Vast.ai RTX 3090 instance, 1 session | ~2 hours active GPU |
| Estimated EUR cost | 2-3 |
| Hard cap | 10 EUR (stop and reassess if exceeded) |

## Out-of-scope for this round

- DINO encoder instead of CLIP for IP-Adapter (would require a custom adapter; cost-vs-novelty trade-off too high for the Sem-2 timeline)
- Cross-model port (CogVideoX, ModelScope) — separate ~2-day project
- Hyperparameter sweep beyond the 4 λ values
- λ × reference-frame factorial (would be 4 × 2 = 8 conditions; too many for one Vast session)
