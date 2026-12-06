# Temporal Consistency in Open Video Diffusion

**Diagnosing why AnimateDiff breaks across frames — then fixing it at inference time, without touching the model's weights.**

MSc Artificial Intelligence research activity, 2025–2026. Saif Klai.

---

## The short version

Open text-to-video models produce good individual frames and inconsistent sequences. A face drifts, a horse's leg merges into its tail, a basketball player grows a third hand. This project asks two questions in order:

1. **Can we measure it properly?** → a 9-metric evaluation pipeline and a failure taxonomy built from 39 generated clips.
2. **Can we fix it without retraining?** → an IP-Adapter carry-over intervention, evaluated against that baseline with paired statistics.

The answer to both is yes, and the measurement work is what makes the second answer credible.

### Headline result

Carry-over conditioning on frame 0, applied at inference to a frozen AnimateDiff, improves both pre-registered primary endpoints:

| Endpoint | Baseline | Carry-over (λ=0.5) | Change | p | Holm |
|---|---:|---:|---:|---:|:--:|
| LPIPS anchor-to-first ↓ | 0.234 | 0.169 | **−28%** | 1.2×10⁻⁵ | ✓ |
| ArcFace identity ↑ | 0.557 | 0.653 | **+17%** | 8.6×10⁻³ | ✓ |

7 of 9 metrics improved significantly under Holm–Bonferroni correction. The only metric trending the other way is CLIP-prompt similarity at −1.4% (not significant) — the expected trade-off when a reference image competes with the text prompt.

Total compute cost for the intervention: **≈ €1.50** of rented RTX 3090 time.

---

## The two findings that shaped the method

**No single metric measures temporal consistency.** Two clips make the case:

| | Mountain pan | Basketball dunk |
|---|---:|---:|
| SSIM anchor-to-first | **0.181** (worst in set) | 0.858 |
| LPIPS anchor-to-first | **0.470** (worst in set) | 0.130 |
| Optical flow error | **28.80** (worst in set) | 5.11 |
| CLIP anchor-to-first | 0.981 | 0.979 |
| ArcFace identity | n/a | **0.250** |
| Frames with a detected face | n/a | **6 / 16** |
| Human verdict | *no visible failure* | *severe* |

The pixel metrics call the mountain pan the worst clip in the battery, and it is fine — they cannot distinguish the frame moving from the content breaking. The same metrics call the basketball clip stable, and it has a hallucinated third hand — a defect too small, relative to the frame, to survive whole-frame averaging.

Two rules follow, and both are applied throughout the project:

- On camera-motion prompts, report **CLIP-anchor** beside the pixel metrics. If it stays above ~0.97 while they collapse, the signal is global motion, not drift.
- On human-subject prompts, report **ArcFace and its detection rate**. A detector that cannot find a face is reporting a quality failure, not a missing value.

---

## Method

Three layers, run in order.

**Layer 1 — baseline measurement.** A 39-prompt battery in a 3 × 3 × 2 factorial design: subject (human / animal / scene) × motion (static / smooth camera / dynamic action) × prompt complexity (simple / detailed), two prompts per cell, plus 3 pilot prompts. Every prompt carries a fixed seed, so generation is deterministic and the Layer 3 comparison is strictly paired.

Nine metrics over five dimensions:

| Dimension | Metric | Scale |
|---|---|---|
| Pixel structure | SSIM, consecutive + anchor-to-first | 0–1, higher better |
| Perception | LPIPS (VGG-16), consecutive + anchor-to-first | distance, lower better |
| Semantics | CLIP — prompt, frame-to-frame, anchor-to-first | cosine, higher better |
| Motion | Optical flow warping error (Farnebäck) | 0–255, lower better |
| Identity | ArcFace, anchor-to-first + detection rate | 0–1, higher better |

The *anchor-to-first* variants compare every frame to frame 0 rather than to its neighbour. Consecutive comparison is blind to slow drift: a clip can change imperceptibly at each step and still end up far from where it started. Four of the nine metrics exist specifically to catch that.

**Layer 2 — failure taxonomy.** 23 structured annotation rows across 13 clips, in six categories: structural deformation, object/identity drift, extra-limb hallucination, prompt under-motion, texture flicker, and metric–human disagreement. Two categories were added from the data; one from the original proposal was never observed and is recorded as such. Four recurring sub-patterns are documented, including a leg↔tail confusion seen independently on two unrelated animal prompts, and a class of anatomical micro-failures that **none of the nine metrics detect** — a stated blind spot rather than a silent one.

**Layer 3 — inference-time intervention.** AnimateDiff generates all 16 frames in one parallel U-Net pass, so the proposal's "inject frame *t* into frame *t+1*" framing has no point of application. It is adapted to IP-Adapter conditioning: frame 0 of the baseline becomes a visual reference injected into every cross-attention layer of the re-generation, at the same prompt and the same seed. No weights change.

### Pre-registered extensions

Success criteria were written before any extension code ran (`reports/semester2_extensions_plan.md`).

| | Question | Outcome |
|---|---|---|
| **E1** | Does the result hold under a better flow estimator? | **Confirmed.** RAFT vs Farnebäck rank clips at Spearman ρ = 0.982. Flow error 8.18 → 4.41 (−46%, p = 3.4×10⁻⁶). |
| **E2** | Dose–response over the IP-Adapter scale λ | **Partial.** Monotonic across λ ∈ [0.2, 0.7] with no peak found; ArcFace Δ rises +0.042 → +0.136. |
| **E3** | Is the middle frame a better reference than frame 0? | **Null, and reported as null.** Does not survive Holm. Frame 0 retained. |
| **E4** | Does the Layer-2 taxonomy predict where the fix helps? | **Confirmed.** Effect-size ratio of predicted-bad to predicted-good: 3.4× on LPIPS-anchor, 1.7× on ArcFace, 3.0× on flow error. |

E4 is the result that ties the two halves together: the diagnostic framework built in Layer 2 is **operationally predictive** of where the Layer 3 intervention does the most work.

---

## Repository layout

```
scripts/        generation, the 9-metric pipeline, carry-over, analysis
prompts/        the 39-prompt battery with per-prompt seeds
configs/        frozen generation settings
metrics/        per-clip metric JSON + aggregate summary CSVs
annotations/    failure taxonomy, 23 annotation rows, human-vs-metric comparison
reports/        both semester reports, figures, result tables
demo_for_professor/   self-contained interactive explainers (open in a browser)
```

Two of the explainers compute metrics live in the browser rather than describing them:

- `demo_for_professor/metric_bench.html` — drag a camera pan and watch SSIM collapse while a position-independent score does not; toggle a small artefact and watch SSIM fail to notice. Real SSIM and real block-matching optical flow, computed in-page.
- `demo_for_professor/anchor_metrics.html` — what anchor-to-first means, the four anchor metrics, and how Farnebäck recovers a displacement by fitting a quadratic to local brightness (including the case where it recovers the wrong direction).

**Generated videos are not tracked** — 644 MB across 234 clips. Regenerate them from the pinned prompts and seeds; that reproducibility is the point of the fixed-seed design.

---

## Reproducing

```bash
pip install -r requirements.txt
python scripts/environment_check.py
python scripts/run_baseline_batch.py          # 39 clips, ~20 min on an RTX 3090
python scripts/run_improved_metrics.py        # all 9 metrics
python scripts/summarize_metrics.py           # -> metrics/baseline_summary.csv
```

Then the intervention and its comparison:

```bash
python scripts/extract_frame_features.py --all
python scripts/generate_carryover.py
python scripts/compare_baseline_vs_carryover.py
```

**Version pins matter.** `requirements.txt` pins `torch==2.4.1+cu118`, `transformers==4.46.3`, `diffusers==0.31.0`. Newer releases need a CUDA driver more recent than most rented GPU instances ship with, and different `diffusers` versions change outputs slightly through floating-point reordering.

### Model configuration

| | |
|---|---|
| Base model | `emilianJR/epiCRealism` (SD-1.5 fine-tune) |
| Motion adapter | `guoyww/animatediff-motion-adapter-v1-5-2` |
| Scheduler | DDIM, 25 inference steps, CFG 7.5 |
| Output | 16 frames, 512 × 512, 8 fps |
| Adapter (Layer 3) | IP-Adapter, λ = 0.5 unless stated |

---

## Reports

- `reports/semester1_report.md` — the diagnostic framework (Layers 1–2)
- `reports/semester2_report.md` — the intervention and extensions (Layer 3)
- `reports/extensions_consolidated.md` — outcomes against the pre-registered criteria
- `reports/research_log.md` — the working log, including the failures and the infrastructure problems

---

## Limitations

Stated here because they are stated in the reports too.

- **One base model.** Everything is AnimateDiff with one SD-1.5 checkpoint. The taxonomy is not claimed to transfer to other architectures.
- **One seed per prompt.** Fixed seeds bought exact reproducibility and a paired comparison, at the cost of any estimate of variance across seeds for a given prompt.
- **One annotator.** The 23 annotation rows come from a single rater. Mitigated by a separate 1–5 scoring file compared against the automatic metrics, and by agreement between the worst-ranked clips and the most severe annotations — but it is not a multi-rater study.
- **A known metric blind spot.** Missing fingers, morphing beaks and instrument keys are invisible to all nine metrics. Detecting them needs an instrument this suite does not contain.
- **Farnebäck is a proxy.** Recorded as such in every metric file from the first run, and replaced by RAFT in E1, which confirmed the ranking held.

---

## Selected references

Guo et al., *AnimateDiff* (arXiv:2307.04725) · Ye et al., *IP-Adapter* (arXiv:2308.06721) · Yu et al., *AnimateZero* (arXiv:2312.03793) · Teed & Deng, *RAFT* (ECCV 2020) · Zhang et al., *LPIPS* (CVPR 2018) · Deng et al., *ArcFace* (CVPR 2019) · Radford et al., *CLIP* (ICML 2021)

Full bibliographies are in the two reports.
