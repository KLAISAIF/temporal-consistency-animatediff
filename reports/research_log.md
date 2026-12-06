# Research Log

## 2026-05-04

Goal:
- Set up the research workspace.
- Check whether the local environment can run the first AnimateDiff baseline.
- Prepare the first human-subject pilot prompt.

What I tried:
- Created the project structure.
- Added pilot prompts, full prompt battery, metric scripts, and annotation templates.

Result:
- Workspace is ready.
- Next step is to run `python scripts/environment_check.py`.

Notes:
- If no suitable GPU is available locally, run the same folder on RunPod, Vast.ai, or university HPC.

## 2026-05-11

Goal:
- Run the first AnimateDiff pilot videos on a rented Vast.ai RTX 3090 instance.
- Confirm that video generation and metric scripts work.
- Perform a first manual inspection of the pilot outputs.

What I tried:
- Generated three pilot videos: human, animal, and candle scene.
- Computed SSIM, LPIPS, CLIP similarity, and optical-flow proxy metrics.
- Manually inspected the three outputs for visible temporal consistency failures.

Result:
- The full pilot pipeline works.
- The animal video showed the clearest temporal instability, including body deformation and face inconsistency.
- The human video was stable but showed almost no motion, which is a failure relative to the prompt.
- The candle scene was visually stable and did not show a major temporal artifact.

Next:
- Treat "prompt under-motion" as an additional annotation note when the prompt asks for motion but the output is nearly static.
- Move to the full 36-video baseline generation after confirming the pilot files are backed up.

## 2026-06-01

Goal:
- Recompute all baseline metrics using the improved metric suite (LPIPS anchor-to-first, CLIP frame-to-frame, CLIP anchor-to-first, ArcFace identity for human prompts).
- Verify whether the new metrics resolve the metric–human disagreements observed in week 1.

What I tried:
- Rented an RTX 3090 on Vast.ai and ran `scripts/run_improved_metrics.py` over all 39 baseline videos.
- Downloaded the regenerated `metrics/` folder and `baseline_summary.csv` (now 17 columns, up from 12).
- Ran `scripts/regenerate_post_improved_analysis.py` locally to produce new worst-N CSVs, aggregate tables, and figures (3 new bar charts + 1 ArcFace per-prompt chart + 1 LPIPS-anchor worst-10 chart).
- Updated `professor_evidence_pack.md` and `annotations/failure_taxonomy.md`.
- Patched `scripts/compare_baseline_vs_carryover.py` to use the full metric set and apply Holm-Bonferroni correction + Wilcoxon signed-rank alongside the paired t-test.

Result:
- ArcFace detected faces in 10/13 human videos. The two lowest ArcFace scores (0.250 and 0.269) correspond exactly to the two videos that human inspection ranked worst (basketball slam dunk with the third-hand artifact; skateboarder with severe limb deformation). The 3 zero-detection cases all correspond to outputs the human rater independently flagged as failures.
- CLIP anchor-to-first stays high (0.969) for smooth-camera videos even when SSIM/flow rate them worst — this is direct evidence that pixel metrics over-penalize global camera motion, resolving the week-1 disagreement on `scene_smooth_simple_002`.
- LPIPS anchor-to-first adds a new ranking: `scene_smooth_simple_002`, `scene_smooth_detailed_002`, `human_smooth_detailed_002` are the top-3 worst perceptual drift cases. Pattern: smooth_camera dominates long-term drift on every metric.

Next:
- Manually annotate the worst 10–15 videos using the 6-category taxonomy (start with the new worst-N CSVs).
- Begin Layer 3 implementation: frame embedding carry-over.
- (Optional, separate run) Replace Farneback with RAFT for final thesis-quality flow metric.

## 2026-06-01 (later)

Goal:
- Finish manual failure annotations.
- Scaffold Layer 3 carry-over so it is ready for a GPU pilot.

What I tried:
- Annotated 12 videos against the 6-category taxonomy. Produced 24 structured rows
  in `annotations/failure_annotations.csv` (Structural Deformation × 8, Object/
  Identity Drift × 5, Extra Limb × 2, Prompt Under-Motion × 2, Texture Flicker × 2,
  Metric-Human Disagreement × 1, Metric-Human Agreement × 2).
- Discovered three sub-patterns added to `failure_taxonomy.md`:
  (1) leg ↔ tail confusion (bird + horse);
  (2) material / fluid drift (coffee → water);
  (3) anatomical micro-failures (missing finger, morphing fingers, beak morph) —
      systematic blind spot of the current metric suite;
  and a new metric-human disagreement sub-type (6c): camera zoom inflates
  ArcFace and LPIPS scores even when subject is stable (violinist case).
- Scaffolded Layer 3:
  * `reports/layer3_design_notes.md` — explains why IP-Adapter is used as the
    practical equivalent of the proposal's "frame t -> frame t+1" framing
    (AnimateDiff generates all 16 frames in parallel, not autoregressively).
  * `scripts/extract_frame_features.py` — pulls frame 0 of each baseline video
    as a reference PNG; optional DINO-v2 feature export for analysis.
  * `scripts/generate_carryover.py` — mirrors generate_baseline.py exactly,
    plus `pipe.load_ip_adapter(...)` and `pipe.set_ip_adapter_scale(lambda)`.
    Output filenames encode lambda for pairing.
  * `scripts/run_carryover_pilot.py` — runs 3 prompts (good anchor + 2 worst
    cases) at lambda ∈ {0.3, 0.5}; 6 videos total; then runs metrics. Designed
    as a smoke test before committing to the full 78-video ablation.
  * Updated `reports/carryover_experiment_design.md` as an operational runbook.

Result:
- Phase 3 (failure taxonomy) is functionally complete and well-supported by
  structured annotations + auto-metric mappings + 4 new findings.
- Layer 3 implementation is ready to run; estimated GPU cost for the pilot is
  €0.50-1.00, full ablation ~€2-3.

Next:
- Rent a GPU; `python scripts/extract_frame_features.py --all`; then
  `python scripts/run_carryover_pilot.py`.
- Manually inspect the 6 pilot GIFs (the bar: does carry-over change the output
  at all, and does it look better/worse on the basketball + horse cases?).
- If pilot passes: scale to full 78-video ablation and run statistical comparison.
- If pilot fails: tune lambda or fall back to direct motion-module injection
  (strategy C in layer3_design_notes.md).

## 2026-06-03 / 2026-06-04

Goal:
- Run Layer 3 carry-over end-to-end: 3-prompt pilot, then 78-video full ablation,
  then paired statistical comparison.

What I tried:
- Rented an RTX 3090 on Vast.ai (instance C.39280423).
- Hit one bug: IP-Adapter image_encoder stayed on CPU because load_ip_adapter()
  was called AFTER enable_model_cpu_offload(). Patched generate_carryover.py to
  swap the order. Documented in layer3_design_notes.md as a known diffusers gotcha.
- Pilot run: 3 prompts (good anchor, basketball, horse) × 2 lambdas (0.3, 0.5).
- Visual inspection of pilot: basketball lost the third-hand artifact and the
  duplicate basketball; horse moves normally with only minor leg residual; good
  anchor preserved.
- Full ablation: 39 prompts × 2 lambdas = 78 videos generated, then full 9-metric
  suite computed on all 78.
- Local statistical comparison via the patched compare_baseline_vs_carryover.py
  (Holm-Bonferroni across 9 metrics, paired t-test + Wilcoxon signed-rank).
- Wrote scripts/analyze_carryover_results.py to produce the per-prompt comparison
  CSV, summary table, and 4 new figures (metric_deltas, arcface_per_prompt,
  lpips_anchor_per_prompt, by_motion_type).

Result:
- **Both primary endpoints Holm-significant:**
  * LPIPS anchor-to-first: 0.234 -> 0.169 (-28%), p = 1.2e-05.
  * ArcFace identity (10 human prompts): 0.557 -> 0.653 (+17%), p = 8.6e-03.
- 7/9 secondary metrics also Holm-significant in the improving direction.
- Only metric trending wrong: CLIP prompt similarity -1.4% (not significant
  under Holm). Consistent with the expected IP-Adapter trade-off
  (reference-image bias slightly weakens text alignment).
- Total Vast cost for Layer 3: ~EUR 1.50 across pilot + full ablation + metrics.

Next:
- Update the demo HTML with Layer 3 results (charts + headline numbers).
- Update the research proposal docx to reflect the IP-Adapter choice and the
  6-category (was 5) taxonomy.
- Begin thesis writing — Phase 5 in the proposal timeline, but we have 10 weeks
  of slack to start early.
- Optional: RAFT optical flow upgrade for final-quality flow metric.

## 2026-06-04 / 2026-06-05  (Semester-2 extensions session)

Goal:
- Run four pre-registered extensions on top of the Layer 3 main result, to
  characterise robustness and dose-response of the carry-over intervention.
- Extensions: E1 RAFT-vs-Farneback, E2 lambda sweep (0.2 and 0.7), E3 middle-frame
  reference, E4 failure-targeted application (local-only).

What I tried (on Vast.ai over two sessions after recovering from infrastructure issues):
- Pre-registered success criteria written before any code execution
  (reports/semester2_extensions_plan.md).
- Scaffolded 5 scripts locally: compute_metrics_raft.py, run_lambda_sweep.py,
  run_middleframe_carryover.py, run_all_extensions_metrics.py, analyze_extensions.py.
- Hit infrastructure issues on Vast: two consecutive instances had CUDA driver
  too old for the latest auto-resolved PyTorch (12.0 driver vs PyTorch 2.12
  requiring 12.4). Fixed by pinning torch==2.4.1+cu118 + transformers==4.46.3 +
  diffusers==0.31.0 (which work together with the older driver). Updated
  requirements.txt with these pins to prevent recurrence.
- Lambda sweep: 78 new carry-over videos generated at lambda in {0.2, 0.7}.
- Middle-frame: 39 new carry-over videos generated at lambda=0.5 using frame 8.
- Extension metrics: RAFT on all 156 existing carry-over + 39 baseline videos +
  78 new lambda-sweep + 39 midframe videos; full 9-metric suite on the new
  78 lambda-sweep videos and 39 midframe videos.

Result (vs pre-registered criteria):
- **E1 — RAFT vs Farneback: WIN.** Spearman rho = 0.982 between estimators on
  baselines (p = 1.8e-28). Carry-over RAFT flow at lambda=0.5: 8.18 -> 4.41
  (-46%, p = 3.4e-06). Layer 3 conclusion confirmed under the higher-quality
  estimator. RAFT becomes the new headline flow metric for the thesis.
- **E2 — Lambda sweep: PARTIAL.** Curve is monotonic across lambda in [0.2, 0.7]
  with no peak observed. ArcFace delta rises from +0.042 (lambda=0.2) to +0.136
  (lambda=0.7). lambda=0.7 is the new candidate operating point but requires
  visual confirmation that motion is preserved.
- **E3 — Middle-frame vs Frame-0: NULL (defensible).** LPIPS slightly favours
  middle-frame on Wilcoxon (p=0.036) but does not survive Holm correction.
  ArcFace slightly favours frame-0 (not significant). Frame-0 retained as the
  default reference choice.
- **E4 — Failure-targeted application: WIN.** Effect-size ratio (predicted-bad /
  predicted-good) is 3.4x on LPIPS-anchor, 1.7x on ArcFace, 3.0x on flow error.
  All clear the pre-registered 1.5x threshold. The Sem-1 taxonomy is
  operationally predictive of where Layer 3 helps most. This is the strongest
  piece of methodology integration between the two semesters.

Documentation:
- reports/extensions_consolidated.md — full interpretation against pre-reg criteria.
- reports/sem2_addendum_extensions.docx — clean Word document, companion to
  proposal_addendum_layer3_completion.docx, generated by scripts/generate_sem2_addendum.js.
- Demo HTML updated with Sem-2 section + 4 extension cards + 4 new figures.

Next:
- User to perform visual check on 4 representative videos at lambda=0.7 vs lambda=0.5
  to decide the final operating point.
- If lambda=0.7 looks fine, lock as Sem-2 operating point; optionally extend
  sweep to lambda=0.85 to find the peak (~30 min Vast, ~EUR 0.50).
- If lambda=0.7 looks frozen, lock lambda=0.5 with a discussion note that the
  metric improvement at higher lambda comes from reduced motion.
- Begin thesis writing for both semesters in parallel.
