# Professor Evidence Pack

Date: 2026-06-04 (updated after Layer 3 full ablation)

## Headline Result

**All three project layers are complete. Layer 3 carry-over via IP-Adapter delivers statistically significant improvements on both pre-specified primary endpoints after Holm-Bonferroni correction:**

- **LPIPS anchor-to-first: −28%** (perceptual drift reduced), p = 1.2e-05, Holm ✅
- **ArcFace identity preservation: +17%**, p = 8.6e-03, Holm ✅
- **7 of 9 metrics significantly improved**, 1 unchanged, 1 small expected trade-off (CLIP-prompt −1.4%, not significant).

Detailed Layer 3 analysis: `layer3_results.md`.

## One-Sentence Background Result (Layers 1+2)

The baseline evaluation is complete with a strengthened metric suite (9 metrics, up from 5), the new perceptual / identity metrics independently confirm the manual failure annotations, and the multi-metric suite resolves the metric–human disagreements observed in week 1.

## Experiment Status

- Generated videos: 39 (36 prompt-battery + 3 pilots).
- Prompt design: 3 subject types × 3 motion types × 2 complexity levels × 2 prompts.
- Metrics computed for every video:
  - SSIM consecutive, SSIM anchor-to-first
  - LPIPS consecutive, **LPIPS anchor-to-first** *(new)*
  - CLIP prompt similarity, **CLIP frame-to-frame**, **CLIP anchor-to-first** *(new ×2)*
  - Optical-flow warping error (Farneback proxy; RAFT upgrade pending)
  - **ArcFace identity anchor-to-first** *(new, human prompts only)*
- Manual validation: 12 videos inspected against automatic scores.

## Main Quantitative Pattern (Updated)

Aggregating by motion category (averages across 13 videos each):

| Motion type    | SSIM anchor | LPIPS anchor | CLIP anchor | Flow error |
|---             |---:         |---:           |---:          |---:         |
| static         | 0.818       | 0.168         | 0.981        | 5.44        |
| dynamic_action | 0.738       | 0.215         | 0.972        | 7.77        |
| smooth_camera  | **0.552**   | **0.321**     | 0.969        | **12.15**   |

`smooth_camera` is the most unstable category on every pixel/perceptual metric — but CLIP anchor stays close to dynamic/static (0.969 vs 0.972 vs 0.981), confirming that **camera-motion videos look semantically coherent even when they look structurally unstable**. This resolves the major metric–human disagreement from week 1.

## ArcFace Identity Results (New)

For the 10 of 13 human videos where faces were detected (full 16/16 frames except basketball at 6/16):

| Rank | Prompt | ArcFace ↑ | Frames |
|---:|---|---:|---:|
| 1 | woman in blue jacket, window portrait | **0.914** | 16/16 |
| 2 | elderly man reading | 0.859 | 16/16 |
| 3 | man at desk, neutral expression | 0.753 | 16/16 |
| 4 | chef preparing vegetables, slow pan | 0.643 | 16/16 |
| 5 | dancer spinning in studio | 0.527 | 16/16 |
| 6 | musician with violin, zoom-in | 0.466 | 16/16 |
| 7 | woman standing in room | 0.456 | 16/16 |
| 8 | tennis player swinging racket | 0.436 | 16/16 |
| 9 | skateboarder jumping over rail | **0.269** | 16/16 |
| 10 | basketball slam dunk | **0.250** | **6/16** |

**The bottom-2 ArcFace ranking matches the bottom-2 of human manual inspection** (skateboarder = "severe blurred face, deformed limbs"; basketball = "third hand, extra basketball"). The basketball case also loses face detection in 10/16 frames — a failure signature that the old metrics completely missed.

3 of 13 human prompts had zero face detections (`pilot_human_001`, `human_smooth_simple_001`, `human_smooth_simple_002`). All three correspond to outputs the human rater flagged as failures (under-motion with bad teeth in two cases; small distant face in the third). **Detection failure is itself a quality signal.**

## Resolved Metric–Human Disagreements

| Case | Old metrics | New evidence | Resolution |
|---|---|---|---|
| `scene_smooth_simple_002` (mountain pan) — human said "fine" | Worst by SSIM-anchor (0.18), worst by flow error (28.8) | CLIP anchor 0.981 (very high) | CLIP confirms scene is semantically stable; pixel/flow metrics over-penalize global camera motion. **Human was right.** |
| `human_dynamic_simple_001` (basketball, extra hand) — human said "broken" | SSIM 0.86, LPIPS 0.08, flow 5.1 — all "stable" | ArcFace 0.250 + face lost 10/16 frames | ArcFace catches identity/structural failure that pixel metrics smooth over. **Human was right; old metric suite was the failure.** |

## Worst Ranked Videos (Updated)

![Avg flow error by motion type](figures/avg_flow_error_by_motion_type.png)

![Avg LPIPS anchor-to-first by motion type — NEW](figures/avg_lpips_anchor_by_motion_type.png)

![Avg CLIP anchor-to-first by motion type — NEW](figures/avg_clip_anchor_by_motion_type.png)

![ArcFace identity per human prompt — NEW](figures/arcface_identity_by_human_prompt.png)

![Worst 10 by LPIPS anchor — NEW](figures/worst_10_by_lpips_anchor.png)

![Worst 10 by flow error](figures/worst_10_by_flow_error.png)

![Worst 10 by anchor SSIM](figures/worst_10_by_anchor_ssim.png)

## Updated Failure Categories (6, was 5)

The improved metrics confirm the expanded taxonomy from week 1:

- **Structural Deformation** — limbs/objects morph (legs, hands, skateboard, basketball)
- **Object / Identity Drift** — feature changes across frames (beak, tail, face shape)
- **Extra Limb / Object Hallucination** — extra hand, duplicate basketball *(now flagged automatically by ArcFace + CLIP f2f)*
- **Prompt Under-Motion** — static output despite motion prompt *(now flagged by ArcFace detection failure)*
- **Local Texture Artifact** — small region-level artifacts (water circles)
- **Metric–Human Disagreement** — *resolved as a methodology finding*: pixel metrics over-penalize global camera motion, CLIP/ArcFace recover the human judgment

## Interpretation

The expanded metric suite delivers what the proposal hoped for: **complementary signals**. SSIM/LPIPS handle pixel structure, flow handles motion smoothness, CLIP handles semantic consistency, and ArcFace handles identity. Where these disagree, the disagreement itself is informative — it pinpoints which failure mode is active. The proposal's Layer 2 taxonomy now has automatic anchors for 4 of the 6 categories, not just qualitative descriptions.

## Immediate Next Steps

1. ~~Add CLIP frame-to-frame similarity~~ ✅ done
2. ~~Add LPIPS anchor-to-first~~ ✅ done
3. ~~Add ArcFace identity scoring~~ ✅ done
4. ~~Manually annotate the worst 10–15 videos using the 6-category taxonomy~~ ✅ done (24 rows across 13 videos)
5. ~~Begin Layer 3: implement frame embedding carry-over~~ ✅ **done** (full 78-video ablation, both primary endpoints Holm-significant)
6. Replace Farneback optical flow with RAFT — pending separate Vast run (cosmetic; would not change Layer 3 conclusions)
7. **Begin thesis writing.** All three layers have produced publishable results; the project is ~10 weeks ahead of the proposal timeline.
