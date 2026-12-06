# DIAGNOSTIC ANALYSIS OF TEMPORAL INCONSISTENCY IN OPEN VIDEO DIFFUSION

## A Multi-Metric Taxonomy of AnimateDiff Failure Modes

**Semester 1 Research Report**
**Master of Science in Artificial Intelligence**
**Academic Year 2025 – 2026**

---

| Field | Details |
|---|---|
| Project Title | Diagnostic Analysis of Temporal Inconsistency in Open Video Diffusion |
| Author | Klai Saif |
| Report Type | Semester 1 Progress Report |
| Research Stage | Layer 1 (Baseline Pipeline) — Layer 2 (Failure Taxonomy) |
| Target Model | AnimateDiff (SD-1.5 base + Motion Adapter v1.5.2) |
| Data | 39 generated video clips × 16 frames × 512×512 |
| Metrics | SSIM, LPIPS, CLIP (×3), Optical Flow (Farneback), ArcFace — 9 total |
| Programming Language | Python 3.12, PyTorch 2.4.1, Diffusers 0.31 |
| Compute | Vast.ai RTX 3090 instances (pay-per-hour) |

---

## Abstract

Open-source text-to-video diffusion models such as AnimateDiff have made high-quality video synthesis available to the broader research community, but they suffer from temporal inconsistency that limits their usability for any application requiring recognisable subjects across frames. The community still lacks a systematic, mechanistically-grounded picture of what fails, how often, and why — most prior evaluations report a single aggregate score or rely on qualitative inspection of a handful of clips.

This Semester 1 report addresses that gap by building, validating, and applying a diagnostic framework for temporal consistency in AnimateDiff. The framework has three components, all delivered: (i) a balanced 39-prompt evaluation battery designed as a 3×3×2 factorial over subject type (human / animal / scene), motion type (static / smooth camera / dynamic action), and prompt complexity (simple / detailed); (ii) a 9-metric evaluation pipeline that combines pixel-structural similarity (SSIM, consecutive and anchor-to-first), perceptual similarity (LPIPS, consecutive and anchor-to-first), semantic similarity (CLIP-prompt, CLIP frame-to-frame, CLIP anchor-to-first), motion smoothness (optical-flow warping error), and identity preservation (ArcFace, on human prompts); and (iii) a 6-category failure taxonomy with 4 recurring sub-patterns, supported by 23 structured manual annotations across 13 representative videos.

Two of the headline findings change how the metric suite is interpreted. First, the apparent worst-case video by pixel and flow metrics — a smooth mountain camera pan — turns out to look entirely acceptable to a human viewer; CLIP anchor-to-first stays at 0.981 throughout, confirming the disagreement is a metric artefact and not a video failure. Second, the videos that pixel metrics rate as stable include some of the most visually broken outputs, such as a basketball player with a third hand and a duplicate basketball; the ArcFace metric and its detection-failure rate catch what the pixel metrics miss. Three additional findings emerged from the manual annotations and are documented as project contributions: a recurring leg→tail confusion across two unrelated animal prompts, a material-drift sub-pattern observed on a fluid-pouring prompt, and a class of anatomical micro-failures (missing fingers, morphing instrument keys) that all nine metrics fail to detect.

The semester deliverables include the full evaluation pipeline (Python), the prompt battery (CSV), the per-video metric outputs (JSON), the failure taxonomy document, the structured annotation file, and this report. The framework is designed as a re-usable baseline against which any inference-time intervention can be evaluated. Semester 2 will use this framework to evaluate the IP-Adapter-based frame-embedding carry-over intervention proposed in the original research plan, plus four pre-registered robustness extensions.

---

## Table of Contents

1. Introduction and Motivation
2. Literature Review
3. Project Architecture and Methodology
4. Stage 1 — Prompt Battery and Baseline Generation
5. Stage 2 — Multi-Metric Evaluation Pipeline
6. Stage 3 — Failure Taxonomy and Manual Annotation
7. Experimental Results and Analysis
8. Discussion
9. Conclusion and Semester 1 Deliverables
10. Future Work — Semester 2 Roadmap
11. References

---

# 1. Introduction and Motivation

## 1.1 Where Open Video Diffusion Stands

AnimateDiff [Guo et al., 2023] is the most widely-used open-source text-to-video framework. It can produce visually appealing single frames but routinely fails on the temporal axis. A character's face shifts subtly across frames. A horse galloping across a meadow grows or loses a tail. A basketball player attempting a slam-dunk somehow ends up with three hands. These are not edge cases. They appear in the majority of dynamic-action clips, and they are the reason open video diffusion is not yet usable for any application that requires recognisable subjects across time.

This semester's project asks a deliberately limited question: **before we try to fix the problem, can we measure it properly?** The premise is that the open research community has been weak on systematic evaluation of temporal consistency. Most evaluations report a small number of aggregate metrics across an unbalanced prompt set, then move on to architecture proposals. Few characterise *what specifically goes wrong*. None that we know of map automatic metrics to the failure modes the metrics are supposed to detect. Closing that diagnostic gap is the contribution of this report.

## 1.2 The Specific Problem Statement

The thesis problem can be framed as three sub-questions, each of which has driven one stage of the work.

**First, evaluation breadth.** A single metric such as SSIM or CLIP-prompt similarity does not cover the space of things that can go wrong in a video. A 16-frame clip can be pixel-stable but semantically inconsistent (the subject's identity drifts), or semantically stable but locally broken (an extra limb appears in two frames). Any evaluation framework that claims to measure "temporal consistency" needs metrics that span pixel structure, perceptual quality, semantic content, motion smoothness, and identity preservation. None of those is a substitute for any of the others.

**Second, failure characterisation.** Once we have multi-metric scores, we need a way to translate them into human-meaningful failure categories. The original research proposal listed five candidate categories — Identity Drift, Structural Deformation, Texture Flicker, Prompt Override, Temporal Attention Collapse. Whether these survive contact with real generated outputs is itself an empirical question.

**Third, metric–human alignment.** Automatic metrics are useful if and only if they rank videos similarly to how a human viewer would. When they disagree, the disagreement itself is information: it tells us where the metric suite is blind, and where to add coverage. The proposal flagged this as a risk; this report shows it is a productive finding.

## 1.3 Project Goals (Semester 1 Scope)

The proposal lays out three sequential methodology layers. Semester 1 covers Layers 1 and 2; Semester 2 covers Layer 3 (the intervention) and four pre-registered extensions.

The specific Semester-1 deliverables are:

1. **Build a reproducible baseline-generation pipeline** that produces a fixed number of AnimateDiff videos from a designed prompt battery, with all stochastic inputs (seed, scheduler, inference steps) pinned for reproducibility.
2. **Implement a 9-metric evaluation pipeline** covering pixel-structural, perceptual, semantic, motion, and identity dimensions. Save per-video JSON outputs and an aggregate CSV.
3. **Annotate 10–15 representative videos manually** against a structured failure taxonomy, with each row capturing the failure type, severity, frame range, and possible cause.
4. **Identify recurring failure sub-patterns** that the proposal's 5-category taxonomy does not yet capture.
5. **Resolve the most prominent metric–human disagreement cases** by triangulating between metrics, then explain mechanistically why each metric disagrees.
6. **Produce a metric–taxonomy mapping**: for each of the documented failure categories, list which of the 9 metrics catches it (and which does not).
7. **Hand a ready-to-use evaluation framework to Semester 2**, so the carry-over intervention can be evaluated against the same baseline using paired statistical comparisons.

These goals trace a path from a single prompt to a fully-annotated, multi-metric diagnostic framework. Each one is concrete and each one is delivered in this report.

## 1.4 Scope and Delimitations

A clean scope makes the contribution easier to defend. The following are deliberately out of scope for Semester 1.

- **Only one base model.** All experiments use AnimateDiff with the `emilianJR/epiCRealism` SD-1.5 base and the `guoyww/animatediff-motion-adapter-v1-5-2` motion adapter. We do not claim that the failure taxonomy generalises to ModelScope, CogVideoX, or Stable Video Diffusion. Cross-model generalisation is a possible Semester-2 extension but is not committed.
- **Only 16-frame clips at 512×512.** These are the AnimateDiff defaults. Longer clips (e.g. 64-frame extensions via clip-stitching) and higher resolutions raise distinct issues (motion-module memory, VRAM cost) that we do not address.
- **No fine-tuning.** Both the base model and the motion adapter are used with their public pretrained weights. We do not LoRA-tune for any specific subject or domain.
- **Open-source models only.** The work focuses on AnimateDiff because that is what the open research community uses and can modify. Closed proprietary video models are not benchmarked because their per-frame outputs and internals are not accessible.
- **No human study with multiple raters.** The manual annotations are produced by a single annotator (the author) using a structured rubric. Inter-rater reliability is acknowledged as a methodological weakness; it is mitigated by the multi-metric triangulation discussed in §7.
- **No video-quality metrics that require ground truth.** Metrics like FVD [Unterthiner et al., 2019] need a target distribution of real videos to compare against. We focus on within-clip temporal-consistency metrics because the failure we want to diagnose is *within a generated clip*, not the distance from a reference distribution.

## 1.5 Contributions

The novel contributions of this Semester-1 work are:

1. **A balanced 39-prompt evaluation battery** spanning a 3×3×2 factorial design (subject × motion × complexity) plus 3 pilot prompts, with deterministic seeds for full reproducibility. Released as a CSV alongside the report.
2. **A 9-metric evaluation pipeline** that extends the 5 metrics specified in the original proposal with 3 CLIP variants and 1 LPIPS variant, all motivated by gaps the original suite leaves uncovered.
3. **A 6-category failure taxonomy with 4 recurring sub-patterns**, derived empirically from the manual annotations rather than imposed top-down from the proposal. Two of the six categories were added during the annotation process.
4. **A documented mechanistic mapping** from each failure category to the automatic metrics that detect it, including explicit identification of three failure types that the metric suite is blind to.
5. **Resolution of two metric–human disagreement classes**: global-motion over-penalisation (where pixel metrics confuse camera pan with content drift) and small-artefact under-penalisation (where pixel metrics smooth over locally severe failures). Both have implications for any future evaluation work in this area.
6. **A reusable framework, fully delivered**: the codebase, prompt battery, raw per-video metric outputs, taxonomy document, annotation CSV, and analysis scripts are all packaged for Semester 2 and for future students.

---

# 2. Literature Review

## 2.1 Diffusion Models for Image and Video Synthesis

Modern image and video generation rests on the denoising diffusion framework. Ho et al. [2020] established DDPM as a tractable training objective: a Markov chain progressively corrupts data with Gaussian noise, and a neural network is trained to reverse one step at a time. Score-based formulations [Song & Ermon, 2019] arrived at the same algorithm from a continuous-time stochastic-differential-equation perspective. The practical breakthrough for image synthesis came from operating in a latent space [Rombach et al., 2022]: rather than denoising in pixel space, a VAE encodes images to a smaller latent, the diffusion process runs there, and a VAE decoder maps the result back. This Latent Diffusion Model (LDM) is the basis of Stable Diffusion and remains the dominant open-source image-generation architecture as of 2026.

Extending diffusion to video is non-trivial. Naively running an image diffusion model frame-by-frame produces independently-good frames with no temporal coherence. Three architectural strategies dominate the literature.

**Inflated 3D convolutions.** Video Diffusion Models [Ho et al., 2022] and Imagen Video [Ho et al., 2022b] insert 3D convolutional blocks that operate on space and time jointly. This requires retraining the entire model on video data, which is expensive.

**Motion modules.** AnimateDiff [Guo et al., 2023] takes a different path: train a small motion-modelling module that can be inserted into any pretrained 2D image diffusion model, leaving the image weights frozen. The motion module is a 1D temporal-attention block placed between the existing 2D spatial-attention blocks of the U-Net. This lets the same motion adapter be combined with any compatible SD-1.5 checkpoint, dramatically widening the accessible community.

**Pretrained-on-video architectures.** Stable Video Diffusion [Blattmann et al., 2023] is trained on video from scratch with dedicated spatio-temporal attention. It produces noticeably better temporal coherence but requires orders of magnitude more compute than AnimateDiff and is less amenable to community modification of its motion module specifically.

This project targets AnimateDiff specifically because it is the most accessible open video model and because its modular architecture — frozen image weights, separable motion adapter — makes ablation and analysis tractable. The same diagnostic framework could in principle be applied to ModelScope or CogVideoX, but doing so is a separate project.

## 2.2 AnimateDiff Architecture in Detail

Three properties of AnimateDiff matter for the evaluation work in this report.

First, **all frames are generated in parallel**. The U-Net forward pass takes a 5-D tensor of shape `(batch, channels, frames, height, width)`. There is no autoregressive loop in which frame `t+1` is conditioned on a generated frame `t`. Temporal coherence is provided entirely by the motion module's 1-D temporal attention across the frame dimension. This is important for Semester 2: the proposal's "inject frame t features into frame t+1 generation" framing has no natural mapping onto AnimateDiff's parallel pipeline, which is why we adapt it to IP-Adapter conditioning.

Second, **the motion module is shallow**. It is a stack of 1-D temporal-attention blocks (with positional encodings across the 16-frame axis), interleaved with the existing 2-D spatial attention. This is enough to produce smooth small motions and consistent backgrounds, but it cannot reliably propagate complex subject features across more than a handful of frames. The empirical failures we document in §7 are consistent with this architectural limitation.

Third, **the base-model checkpoint matters**. We use `emilianJR/epiCRealism`, an SD-1.5 fine-tune optimised for photorealistic outputs. The motion adapter `guoyww/animatediff-motion-adapter-v1-5-2` is the official AnimateDiff release for SD-1.5. We hold both fixed across all experiments. This is a methodological commitment: the goal is to characterise the failure modes of *this configuration*, not to chase a different combination of base + motion adapter that might fail differently.

## 2.3 Related Work on AnimateDiff Improvement

A small but growing line of work proposes methods to improve temporal consistency in AnimateDiff specifically. The most directly relevant to this project is **AnimateZero** [Yu et al., 2023], which targets the same problem from a different direction. AnimateZero modifies the AnimateDiff architecture itself: it decouples the original temporal-attention block into a spatial-appearance component and a temporal-motion component, and replaces global temporal attention with a "positional-corrected window attention" that biases later frames toward the first frame's appearance. The result is a model that animates a given still image while preserving its appearance.

The framing is informative for the present project for two reasons. First, it confirms that the AnimateDiff community has identified the same family of failures — identity drift away from the opening frame, structural inconsistency under motion — that this diagnostic framework documents systematically in §7. Second, it shows that the most common existing solution to those failures involves changing the AnimateDiff architecture. By contrast, the Semester-2 intervention proposed by our project uses a fully external plug-in (IP-Adapter) with no modification to the AnimateDiff weights. The Semester-2 report returns to AnimateZero as the closest prior work for comparison.

SparseCtrl [Guo et al., 2024] takes yet another approach: sparse keyframe conditioning with a dedicated control encoder. This is more invasive than either AnimateZero or our work because it requires training a separate control module. It is not directly comparable to a frozen-weight inference-time intervention.

## 2.4 Temporal Consistency Metrics

A surprising amount of the video-generation literature still relies on Fréchet Video Distance [Unterthiner et al., 2019], which compares the distribution of generated clips to a reference distribution. FVD is a useful population-level metric but tells us nothing about the consistency of a specific clip. For within-clip temporal consistency, several metric families are relevant.

**Pixel-structural metrics.** SSIM [Wang et al., 2004] compares two images using local luminance, contrast, and structure statistics. Applied frame-to-frame, it captures sudden pixel-level changes — a face that suddenly reorients, a limb that morphs. Applied anchor-to-first, it captures long-term drift from the opening frame. SSIM is fast, well-understood, and easy to compute, which is why we include both variants. Its known weakness is that it over-penalises global motion (e.g. a smooth camera pan) and under-penalises spatially small artefacts.

**Perceptual metrics.** LPIPS [Zhang et al., 2018] uses a pretrained image-classification network (VGG-16 in our case, following the standard setup) to compare image patches in a learned feature space. It correlates better with human perception than SSIM, especially for textures and small-scale details. We compute both consecutive (frame `t` vs `t+1`) and anchor-to-first (frame `0` vs `t`) variants.

**Semantic metrics.** CLIP [Radford et al., 2021] is a contrastive vision-language model whose image encoder maps any image into a 512-dim semantic space. We use three CLIP variants. *CLIP-prompt similarity* measures whether each frame still semantically matches the input text prompt. *CLIP frame-to-frame* compares consecutive frame embeddings to detect semantic discontinuity. *CLIP anchor-to-first* compares the embedding of frame `t` to that of frame `0`, capturing long-term semantic drift. These are particularly valuable when pixel and perceptual metrics over-react to legitimate camera motion (see §7.4).

**Motion-smoothness metrics.** A natural way to test temporal consistency is to estimate the optical flow between consecutive frames, warp the earlier frame forward using the flow, and compare the warped frame to the actual next frame. If the motion model captures real continuity, the warping error is small. We use Farneback's classical dense optical flow [Farnebäck, 2003] in this Semester 1 work, with an explicit upgrade to the modern RAFT estimator [Teed & Deng, 2020] planned for Semester 2. Both estimators have established literature support; RAFT is more accurate but heavier.

**Identity metrics.** For human-subject clips, ArcFace [Deng et al., 2019] is the de facto standard face-identity embedding. It is trained with an additive angular-margin loss on millions of face images and produces a 512-dim identity vector. We compute the cosine similarity between frame 0's face embedding and each subsequent frame's, then average. The detection-rate side-effect — how many frames have a detectable face at all — turns out to be its own quality signal (§7.5).

No prior work that we are aware of combines these five metric families into a single evaluation pipeline for AnimateDiff specifically. The closest reference, the VBench benchmark [Huang et al., 2023], evaluates a different model family (ModelScope and successors) on a related but different metric set, and does not produce per-video failure taxonomies.

## 2.5 Identity-Aware Metrics for Generative Video

The use of ArcFace for evaluating generative model outputs has become standard in face-generation work (StyleGAN family) but is less common in video generation, partly because most video-diffusion benchmarks have not focused on human-subject prompts. The principal limitation we identify in §8 — ArcFace inflation under camera zoom — is, as far as we can tell, not documented in the published literature for AnimateDiff-style models. It is a useful methodological finding that any future video evaluator should be aware of.

For non-human subjects (animals, objects, scenes), there is no widely-adopted identity-preservation metric. CLIP frame-to-frame partially fills the gap by measuring semantic continuity, but it is too coarse to catch (for example) the leg→tail confusion we document in §8. This is a real limitation of the open metric suite and one of the project's documented findings: anatomical micro-failures and small-scale identity changes evade all current automatic metrics.

## 2.6 Failure Taxonomies in Prior Work

Several papers have proposed informal failure taxonomies for video diffusion. The AnimateDiff release notes themselves [Guo et al., 2023] mention "flickering" and "structural inconsistency" as known limitations but do not systematise. The VBench taxonomy [Huang et al., 2023] is organised around evaluation dimensions (subject consistency, background consistency, motion smoothness, dynamic degree, aesthetic quality, imaging quality) but does not enumerate concrete failure modes. Industry blog posts and academic talks frequently mention "morphing limbs" and "identity drift" but treat them as known caveats rather than measurable phenomena.

The 6-category taxonomy we develop in §6 is the first attempt we are aware of to systematically catalogue AnimateDiff failure modes with a mechanistic mapping to specific automatic metrics. The four sub-patterns documented in §8 are likewise novel contributions of this Semester-1 work.

---

# 3. Project Architecture and Methodology

## 3.1 Three-Layer Methodology

The project follows a three-layer plan laid out in the original research proposal. Each layer is a self-contained piece of work but the layers feed each other.

```
Layer 1 — Baseline Quantitative Analysis
   |    39-prompt battery + AnimateDiff generation + 9-metric evaluation
   v
Layer 2 — Failure Taxonomy
   |    Manual annotation of representative videos against a structured rubric;
   |    discovery of recurring sub-patterns; mapping from each category to its
   |    metric signature.
   v
Layer 3 — Inference-Time Intervention (Semester 2)
        IP-Adapter-based frame-embedding carry-over; statistical comparison
        against the Layer 1 baseline using Holm-Bonferroni correction.
```

This Semester-1 report covers Layers 1 and 2 in full. Layer 3 is previewed in §10 and is the subject of the Semester-2 report.

## 3.2 Scope of Layers 1 and 2

The boundary between Layer 1 and Layer 2 is methodological, not technical. Layer 1 is *quantitative*: every step produces a number, a JSON file, a CSV row. The output of Layer 1 is a ranking of all 39 videos along every metric dimension. Layer 2 is *qualitative-with-structure*: the annotator watches representative videos and produces structured text descriptions against a six-category rubric, with an explicit field for the suspected mechanistic cause of each observation.

This split is deliberate. The Layer 1 quantitative ranking tells us *which* videos to watch; the Layer 2 qualitative annotation tells us *what to see* and *what kind of failure it is*. Doing Layer 1 without Layer 2 produces a heap of numbers without interpretation; doing Layer 2 without Layer 1 produces a list of impressions without prioritisation.

## 3.3 Mathematical Framework

Let `P = {p_1, ..., p_N}` be the prompt battery (`N = 39`). For each prompt `p_i`, the AnimateDiff pipeline produces a 16-frame clip `V_i = (f_{i,1}, ..., f_{i,16})`, each frame `f_{i,k}` being a 512×512 RGB image. Generation is deterministic given the seed `s_i` recorded in the prompt CSV, the negative prompt (fixed across all generations), the scheduler (DDIM, fixed timestep-spacing and beta-schedule), and the number of inference steps (25).

For each clip `V_i` we compute a set of metric tensors. For metric `m`, the tensor has the shape suited to the metric's natural granularity:

- *Consecutive metrics* (SSIM-consec, LPIPS-consec, CLIP-f2f, flow-error) produce a vector of length 15: one value per adjacent frame pair.
- *Anchor-to-first metrics* (SSIM-anchor, LPIPS-anchor, CLIP-anchor) produce a vector of length 15: one value per `(frame 0, frame k)` pair for `k = 1..15`.
- *Prompt-aligned metrics* (CLIP-prompt) produce a vector of length 16: one value per frame.
- *Identity metrics* (ArcFace) produce a vector of variable length (only frames in which a face is detected), plus a scalar `n_detected_frames` summarising detection rate.

Each vector is reduced to a small summary `{mean, std, min, max}` and persisted in a per-video JSON. The aggregate evaluation CSV holds the per-video mean for every metric.

## 3.4 Data Flow

The pipeline runs in two phases.

**Generation phase.** For each prompt `p_i`:
1. Load AnimateDiff pipeline once (cached across prompts).
2. Set the random seed from the prompt CSV.
3. Run the pipeline with fixed `(num_inference_steps, guidance_scale, num_frames, height, width)`.
4. Save the resulting 16 frames as both an MP4 (for downstream processing) and a GIF (for human visual inspection).
5. Save a metadata JSON next to the video recording the prompt, seed, scheduler config, and generation timestamp.

**Evaluation phase.** For each video:
1. Read all 16 frames into memory.
2. Compute SSIM (consecutive + anchor) using `scikit-image`.
3. Compute LPIPS (consecutive + anchor) using the `lpips` PyPI package with VGG-16 backbone.
4. Compute CLIP embeddings for each frame and the prompt using `transformers` `CLIPModel`; derive prompt similarity, frame-to-frame similarity, and anchor-to-first similarity.
5. Compute Farneback optical flow between each consecutive frame pair and derive the warping error.
6. If the prompt is a human-subject prompt, run InsightFace's RetinaFace+ArcFace stack on each frame; compute the cosine similarity between frame 0's embedding and each subsequent embedding; record the detection-rate.
7. Save all metric outputs as a single JSON file `metrics/<prompt_id>_full_metrics.json`.
8. After all videos are processed, an aggregation script reads every JSON and writes `metrics/baseline_summary.csv` with one row per video and one column per metric mean.

This data flow is implemented in `scripts/generate_baseline.py`, `scripts/compute_metrics_full.py`, `scripts/run_baseline_batch.py`, `scripts/run_improved_metrics.py`, and `scripts/summarize_metrics.py`. The same `compute_metrics_full.py` is reused unchanged in Semester 2 for evaluating the carry-over videos, ensuring the comparison is on identical metric definitions.

## 3.5 Technology Stack

| Component | Choice | Version |
|---|---|---|
| Deep-learning framework | PyTorch (CUDA 11.8) | 2.4.1 |
| Diffusion models | HuggingFace `diffusers` | 0.31.0 |
| Transformer / CLIP | HuggingFace `transformers` | 4.46.3 |
| Pixel-structural metric | `scikit-image` SSIM | 0.26 |
| Perceptual metric | `lpips` (VGG backbone) | 0.1.4 |
| Optical flow | OpenCV Farneback | 4.13 |
| Face identity | `insightface` (RetinaFace + ArcFace) | 1.0.1 |
| Video I/O | `imageio`, `imageio-ffmpeg`, OpenCV | latest |
| Data manipulation | `pandas`, `numpy` | 3.0 / 2.4 |
| Plotting | `matplotlib` | latest |
| Compute platform | Vast.ai (RTX 3090, 24 GB VRAM) | — |

The Python pins were validated empirically after several iterations of Vast.ai instance setup; they are recorded in `requirements.txt` with comments explaining why each upper bound exists. The principal reason for the pins is that the most recent torch/transformers/diffusers releases (torch 2.12, transformers 5.x, diffusers 0.38) require a newer NVIDIA driver than most of the Vast.ai instance pool ships with.

---

# 4. Stage 1 — Prompt Battery and Baseline Generation

## 4.1 Prompt Battery Design

A good evaluation set must be balanced: any over-representation of a particular subject or motion category would bias the aggregate metrics. The prompt battery follows a 3×3×2 factorial design.

**Subject axis (3 values).** *Human*, *animal*, *object / scene*. Humans matter because of identity preservation. Animals are the most temporally-difficult class observed in informal pilots (limbs, tails, fur all evolve fast). Scenes test whether the model can hold a stable environment under camera motion.

**Motion axis (3 values).** *Static* (no significant motion expected), *smooth camera* (slow pan, slow zoom — the subject is still but the framing moves), *dynamic action* (jumping, galloping, dancing, etc.). Each is a distinct failure regime: static prompts expose flicker and texture inconsistency; smooth-camera prompts expose anchor-drift and metric over-penalisation; dynamic prompts expose structural deformation and limb morphing.

**Complexity axis (2 values).** *Simple* (a short noun phrase or short clause) and *detailed* (a longer prompt with lighting, mood, and secondary attributes). This is the smallest axis but it lets us check whether richer prompts produce more coherent or less coherent outputs.

The factorial design gives 3 × 3 × 2 = 18 cells. We use 2 prompts per cell, giving 36 prompts. We add 3 hand-chosen pilot prompts that were used during initial setup. Final total: **39 prompts**.

The prompt CSV (`prompts/prompt_battery.csv`) records, for each prompt, its ID, subject category, motion category, complexity, the prompt text, and the seed. Seeds are integer-coded with a leading digit per subject (1xx for human, 2xx for animal, 3xx for scene) to make them mnemonic during debugging.

Example rows:

| prompt_id | subject | motion | complexity | text | seed |
|---|---|---|---|---|---|
| human_static_simple_001 | human | static | simple | A man sitting at a desk, facing the camera, neutral expression | 101 |
| animal_dynamic_detailed_001 | animal | dynamic | detailed | A horse galloping across a meadow, dust rising from the ground, strong sunlight | 211 |
| scene_smooth_simple_002 | scene | smooth_camera | simple | A slow camera pan across a mountain landscape | 306 |

## 4.2 AnimateDiff Configuration and Reproducibility

All generations use the following fixed configuration, recorded in `configs/baseline_config.json`:

| Setting | Value |
|---|---|
| Base model | `emilianJR/epiCRealism` (SD-1.5 fine-tune) |
| Motion adapter | `guoyww/animatediff-motion-adapter-v1-5-2` |
| Scheduler | DDIMScheduler, beta_schedule=linear, steps_offset=1, clip_sample=False, timestep_spacing=linspace |
| Number of inference steps | 25 |
| Guidance scale (CFG) | 7.5 |
| Number of frames | 16 |
| Resolution | 512 × 512 |
| FPS for export | 8 |
| Negative prompt | "low quality, worst quality, distorted, deformed" |
| Per-prompt seed | From the prompt CSV |

Reproducibility is ensured by:
1. The seed is set via `torch.Generator(device="cuda").manual_seed(seed)` immediately before the pipeline call.
2. The scheduler config is reloaded from the base model's checkpoint to avoid silent differences across `diffusers` versions.
3. Both `pipe.enable_vae_slicing()` and `pipe.enable_vae_tiling()` are enabled to keep peak VRAM under 24 GB; these do not affect numerical outputs.
4. `pipe.enable_model_cpu_offload()` is used to spill non-active modules to CPU, again without affecting outputs.

A practical note on reproducibility: the same prompt + same seed + same model + same `diffusers` version produces bit-identical outputs across runs. Different `diffusers` versions occasionally produce subtly different outputs because of internal floating-point reordering, which is why the version is pinned in `requirements.txt`.

## 4.3 Generation Pipeline

`scripts/generate_baseline.py` is a single-prompt generator. It takes `--prompt-id`, loads the prompt row, builds the pipeline once, and writes the MP4, GIF, and metadata JSON to `videos_baseline/`. `scripts/run_baseline_batch.py` is the batch wrapper: it loops over every prompt in both `prompt_battery.csv` and `pilot_prompts.csv`, with a `--skip-existing` flag that lets a batch be resumed after an interruption (a Vast.ai instance going down, say).

Each video takes roughly 25–30 seconds on an RTX 3090 with the offload settings above. The full 39-video battery is therefore ~20 minutes of GPU time. The actual May 2026 run took longer (closer to an hour) because the model weights and scheduler config were downloaded fresh on the rented instance; subsequent runs on a warm instance hit ~20 minutes consistently.

## 4.4 Output Format and Storage

Each video produces three files:

- `videos_baseline/<prompt_id>.mp4` — the canonical video, used by every downstream metric script.
- `videos_baseline/<prompt_id>.gif` — a smaller, viewable version used for manual inspection in File Explorer.
- `videos_baseline/<prompt_id>.json` — a metadata JSON recording the prompt, the seed, the full generation config, and the generation timestamp.

The `prompt_id` follows the convention `<subject>_<motion>_<complexity>_<###>` so files sort meaningfully in any directory listing.

After generation, the directory contains 39 MP4s, 39 GIFs, and 39 JSONs (117 files total). Combined storage is approximately 80 MB.

---

# 5. Stage 2 — Multi-Metric Evaluation Pipeline

## 5.1 Why Nine Metrics

The original research proposal lists five metrics: LPIPS, SSIM, optical-flow warping error, CLIP similarity (prompt-aligned), and ArcFace identity. During the pilot phase it became clear that the proposal's set leaves three gaps.

*The first gap is long-term drift.* SSIM and LPIPS consecutive measure frame-to-frame change but say nothing about whether the cumulative drift over 15 frame transitions has carried the video far from its starting point. A clip can have low frame-to-frame change at every step but a large total displacement — exactly the silent-drift failure mode we want to catch. To close this gap we add **SSIM anchor-to-first** and **LPIPS anchor-to-first**.

*The second gap is semantic continuity.* CLIP-prompt similarity measures whether each frame matches the *prompt*, not whether each frame matches its *neighbours*. A frame can be highly prompt-similar but semantically discontinuous with the previous one (a different camera angle on the same subject, say, that the model has decided to switch to mid-clip). To close this gap we add **CLIP frame-to-frame similarity**.

*The third gap is semantic anchor drift.* Analogous to the pixel/perceptual case, we want a long-term semantic-drift measurement. We add **CLIP anchor-to-first similarity**.

The final suite is 9 metrics: 2 SSIM, 2 LPIPS, 3 CLIP, 1 optical flow, 1 ArcFace. Each is justified below.

## 5.2 Pixel-Structural Metrics

**SSIM consecutive.** For each pair `(f_{i,k}, f_{i,k+1})`, we compute SSIM at default settings (data range 255, channel axis 2 — i.e. comparing RGB channels independently and averaging). The mean across the 15 consecutive pairs is the per-video SSIM-consec score. Higher is better; the empirically observed range across baseline videos is 0.35 (worst, scene_smooth_simple_002) to 0.97 (best, several static prompts).

**SSIM anchor-to-first.** Same SSIM call, but every frame `k = 1..15` is compared to `f_{i,0}`. The mean across these 15 anchor-pair scores is the SSIM-anchor score. Lower than SSIM-consec on average (around 0.70 across the battery), because long-term drift accumulates.

These two metrics together let us distinguish *gradual drift* (high SSIM-consec, low SSIM-anchor) from *abrupt change* (low SSIM-consec).

## 5.3 Perceptual Metrics

**LPIPS consecutive.** LPIPS computes the perceptual distance using activations of a pretrained image classifier. We use VGG-16 (LPIPS default) on linearly-scaled `[-1, 1]` inputs on GPU. The library handles its own normalisation. Each consecutive pair is fed through; the per-video score is the mean of the 15 distances. Lower is better; observed range 0.04 to 0.29.

**LPIPS anchor-to-first.** Same call structure, every frame vs frame 0, mean of 15. Higher than LPIPS-consec on average (~0.23 across the battery), reflecting long-term perceptual drift.

A note on the VGG-vs-AlexNet choice: AlexNet is faster but less aligned with human perception in our pilot tests. We use VGG throughout for consistency with the LPIPS paper's reported best configuration.

## 5.4 Semantic Metrics

All three CLIP metrics use `openai/clip-vit-base-patch32` via HuggingFace `transformers`. The choice of patch-32 (rather than patch-14 large) is purely for speed; the metric distinguishes failure cases sharply enough at base scale.

**CLIP prompt similarity.** For each frame, compute the image embedding; for the prompt, compute the text embedding (each is unit-normalised). The cosine similarity between them is the per-frame score; the per-video score is the mean across 16 frames. Observed range 0.27 to 0.37.

**CLIP frame-to-frame.** For each consecutive pair of frame embeddings (also unit-normalised), compute cosine similarity. Per-video score is the mean across 15 consecutive pairs. Observed range 0.98 to 0.997 — a narrow range because CLIP embeddings are unit vectors and adjacent video frames share most of their content; small differences in this range are still meaningful (see §7).

**CLIP anchor-to-first.** Each `(frame 0, frame k)` embedding pair, cosine similarity, mean across 15 anchor pairs. Observed range 0.92 to 0.99.

The narrow numerical range of the CLIP f2f and CLIP anchor metrics is acknowledged as a presentation challenge, not a measurement weakness. The discriminatory power is real (the disagreement-resolution finding in §7.4 hinges on a CLIP-anchor difference of 0.06 between the worst-flow-error video and the median).

## 5.5 Motion Smoothness

**Optical flow warping error.** Between each consecutive pair `(f_{i,k}, f_{i,k+1})`, compute dense optical flow using OpenCV's `calcOpticalFlowFarneback`. Use the flow to warp `f_{i,k}` forward to a predicted `f̂_{i,k+1}`. Compute the mean absolute pixel difference between `f̂_{i,k+1}` and the actual `f_{i,k+1}`. Average across 15 pairs. Lower is better; observed range 2.6 to 28.8.

Farneback is acknowledged as a proxy: it is faster than RAFT but less accurate, particularly on the smooth-camera prompts where the motion field is uniform and global. The per-video metric JSON includes the note `"Replace with RAFT for final thesis results."` This upgrade is planned for Semester 2 as extension E1 and is one of the contributions of that work.

## 5.6 Identity Preservation

**ArcFace identity (human prompts only).** For each video whose `subject_category` is `human`, run InsightFace's `buffalo_l` model pack (RetinaFace detector + ArcFace recognition). For each frame, the detector returns zero or more face bounding boxes; we take the largest box and pass its crop through ArcFace to get a 512-dim identity vector. We then compute the cosine similarity between frame 0's vector and each subsequent vector with a detected face, and record the mean.

We also record the **detection-rate**, defined as the number of frames in which the detector found at least one face. This is *also* a quality signal: if the detector fails on a frame, that frame's face is sufficiently broken that ArcFace can't engage. Three of the thirteen human videos in the battery have a detection-rate of 0 — for all three the human inspection independently flagged the face as broken. Detection-rate is therefore included in the per-video JSON.

On non-human prompts the script writes a sentinel value indicating ArcFace was not applicable.

## 5.7 Pipeline Implementation

The full pipeline is `scripts/compute_metrics_full.py`. Its CLI is single-video: `--video <path> --prompt-id <id> [--with-arcface] [--skip-clip] [--skip-lpips] [--output <path>]`. The flags allow the caller to run the metric subset they need (useful when debugging a single metric). The batch wrapper `scripts/run_improved_metrics.py` iterates over every prompt and calls `compute_metrics_full.py` for each.

The output is a single JSON per video with the structure:

```
{
  "video": "...",
  "prompt_id": "...",
  "prompt": "...",
  "num_frames": 16,
  "metric_notes": { ... },
  "ssim_consecutive": { "mean": ..., "std": ..., "min": ..., "max": ... },
  "ssim_anchor_to_first": { ... },
  "lpips_consecutive": { ... },
  "lpips_anchor_to_first": { ... },
  "clip_prompt_similarity": { ... },
  "clip_frame_to_frame_similarity": { ... },
  "clip_anchor_to_first_similarity": { ... },
  "optical_flow_warping_error_proxy": { ... },
  "arcface_identity_anchor_to_first": { ... },
  "arcface_detected_frames": ...
}
```

After all 39 videos are scored, `scripts/summarize_metrics.py` reads every JSON and writes `metrics/baseline_summary.csv`. This CSV is the source of all aggregate analyses in §7.

One important pipeline-engineering decision: each video is processed in its own subprocess (a fresh Python interpreter per video). This adds some startup overhead (~10 s per video for model reloading) but isolates failures — a single video that crashes the metric script does not kill the rest of the batch. On a 39-video run the total overhead is acceptable (~6 minutes added) in exchange for the robustness.

---

# 6. Stage 3 — Failure Taxonomy and Manual Annotation

## 6.1 Original 5-Category Taxonomy

The research proposal defined five candidate failure categories:

1. **Identity Drift** — the subject's appearance gradually changes without a prompt-level reason.
2. **Structural Deformation** — non-physical changes in object or scene geometry: limb morphing, boundary instability.
3. **Texture Flicker** — high-frequency oscillations in surface appearance.
4. **Prompt Override** — frames that appear to re-condition on the prompt rather than the previous context, causing sudden jumps.
5. **Temporal Attention Collapse** — the model effectively disregards earlier frames and regenerates content from noise.

This was the taxonomy at the start of annotation. During annotation, two additional categories emerged that the original five did not cover well, and one of the original categories (Temporal Attention Collapse) was not observed at all in the baseline battery.

## 6.2 Empirical Extension to 6 Categories

Two categories were added during annotation:

**Extra Limb / Object Hallucination.** Observed twice (basketball player gains a third hand; duplicate basketball appears near the basket). This is qualitatively different from Structural Deformation: the geometry of any individual limb is plausible, but an additional limb has appeared from nowhere. The mechanism is also different — instead of insufficient temporal modelling of an existing structure, the failure is one of overproduction: the model has generated more of a concept than the prompt called for.

**Prompt Under-Motion.** Observed twice (the speaking-woman pilot produces a near-still face; the horse-galloping prompt produces something closer to walking with small hops). The pixel and flow metrics rate these as *stable* because not much is moving, when in fact the failure is that the prompt requested motion and the model did not produce it. This category has unusual metric signatures (very high SSIM-consec, very low flow error) that are misleading without the category label.

Of the proposal's five, **Temporal Attention Collapse** was not observed. We retain it in the taxonomy document as a hypothesised category to revisit during Semester 2 in case the carry-over intervention introduces it.

The final six categories are: Identity Drift, Structural Deformation, Extra Limb / Object Hallucination, Prompt Under-Motion, Texture Flicker / Local Artefact, and Metric–Human Disagreement. The last is technically a methodology finding rather than a failure of the model, but it is sufficiently distinct from the others — and important enough for downstream evaluation work — that it has earned its own slot.

## 6.3 Sub-Pattern Discovery

In addition to the six top-level categories, four recurring sub-patterns surfaced during annotation that warrant their own labels:

**Leg ↔ Tail Confusion** (a sub-type of Object / Identity Drift). The model loses the distinction between a back leg and a tail, often morphing one into the other across frames. Observed independently in two unrelated animal prompts (bird taking off; horse galloping). The recurrence across distinct subjects suggests an architectural failure rather than a one-off case.

**Material / Fluid Drift** (a sub-type of Object / Identity Drift). Observed on the coffee-pouring prompt: the dark coffee in the source cup transforms into a clear water-like liquid mid-pour, while the cup itself still shows coffee. This is a texture-identity failure rather than a geometric one and probably has a distinct mechanism.

**Anatomical Micro-Failures** (a sub-type of Structural Deformation). Small articulated structures — fingers, beaks, instrument keys — fail systematically. Pixel and perceptual metrics do not catch these because the affected region is too small relative to the whole frame.

**Zoom-Inflation of ArcFace and LPIPS** (a sub-type of Metric–Human Disagreement). Camera zoom-in inflates LPIPS-anchor and degrades ArcFace identity scores even when the subject is genuinely stable. This has methodology implications for any future evaluation under camera-motion prompts.

These sub-patterns are recorded in `annotations/failure_taxonomy.md` alongside the six top-level categories.

## 6.4 Annotation Methodology

The structured annotation file is `annotations/failure_annotations.csv`. Each row is one failure observation with the schema:

| Column | Description |
|---|---|
| video_id | The file identifier (matches the MP4 stem). |
| prompt_id | The prompt identifier (typically the same). |
| frame_start | First frame in which the failure is visible. |
| frame_end | Last frame. |
| failure_type | One of the six top-level categories. |
| severity | One of {none, low, medium, high, severe}. |
| description | Free-text description of what is seen. |
| possible_cause | The annotator's best guess at the mechanism. |

Annotation was done with the GIF open in the default Windows Photos viewer, watched at native speed (8 fps loop, so each cycle is 2 seconds). Each video was watched at least three times before a row was written, and severity was calibrated against two anchor cases (the woman-in-blue-jacket clip as the "no failure" anchor; the basketball clip as the "severe" anchor).

A single annotator produced all 23 rows, which is a methodological weakness inherited from the single-author project structure. The weakness is mitigated three ways: (i) each annotation row contains a free-text description that can be cross-checked; (ii) the per-video metric scores provide an independent quantitative anchor; (iii) the most-annotated videos overlap with the most-confident metric flags (i.e. the worst videos by SSIM-anchor are the same videos with the most severe-category annotations), suggesting the annotation is at least internally consistent with the quantitative measurements.

## 6.5 The 23 Annotation Rows

The annotation file contains 23 rows across 13 videos, covering all six failure categories plus the two "good anchor" cases (woman in blue jacket; candle scene). Distribution by category:

| Category | Rows | Videos |
|---|---:|---|
| Structural Deformation | 9 | basketball, skateboarder, woman speaking, bird, horse, golden retriever, dancer, elderly man, violinist |
| Object / Identity Drift | 4 | bird (leg→tail), horse (leg→tail), coffee (material), dancer (face) |
| Extra Limb / Object Hallucination | 2 | basketball, skateboarder |
| Prompt Under-Motion | 2 | woman speaking, horse galloping |
| Texture Flicker / Local Artefact | 2 | woman speaking (teeth), elderly man (book page) |
| Metric–Human Disagreement | 2 | mountain pan, violinist (zoom inflation) |
| Metric–Human Agreement (good anchor) | 2 | woman in blue jacket, candle |

Each row in the table is one row per video: no category records two observations of the same
type on the same clip.

The "Metric–Human Agreement" rows are recorded because they anchor the severity scale: knowing what an unambiguously-good output looks like makes the "severe" ratings on broken outputs more defensible.

The full CSV is included as a deliverable. A representative row, lightly reformatted:

> `human_dynamic_simple_001, frames 1–16, Extra Limb / Object Hallucination, severe. An extra hand appears around the player's body and a duplicate basketball materialises near the net before disappearing. Possible cause: cross-attention over-produces prompt concepts (hand, ball) without spatial constraint.`

---

# 7. Experimental Results and Analysis

## 7.1 Aggregate Metric Distributions

Across the 39-prompt battery, the aggregate-by-motion-type means are:

| Motion category | SSIM-anchor | LPIPS-anchor | CLIP-anchor | Flow error |
|---|---:|---:|---:|---:|
| Static | 0.818 | 0.168 | 0.981 | 5.44 |
| Dynamic action | 0.738 | 0.215 | 0.972 | 7.77 |
| Smooth camera | **0.552** | **0.321** | 0.969 | **12.15** |

Smooth-camera motion is the most unstable category on every pixel/perceptual metric. The pattern is robust across the 13 prompts per motion type. The same picture holds when we aggregate by subject type, except CLIP-anchor stays close across all three subjects (0.969 to 0.981), confirming that the smooth-camera "instability" is not a content-drift problem but a metric-sensitivity problem (more on this in §7.4).

By subject category, animals are the most unstable on flow error and SSIM-anchor; humans benefit from being the only category that has the ArcFace identity score, which provides an independent corroboration of structural failures.

## 7.2 Worst-N Rankings

We compute four worst-10 lists, ranked respectively by flow error (high = bad), SSIM-anchor (low = bad), LPIPS-anchor (high = bad), and ArcFace identity (low = bad, human prompts only). The lists overlap substantially but not completely, which is itself a finding: different metrics surface different worst cases.

The single video that appears at the top of *every* pixel/flow worst list is `scene_smooth_simple_002` ("a slow camera pan across a mountain landscape"). Its scores are striking:

| Metric | Value | Rank |
|---|---:|---|
| SSIM-anchor | 0.181 | worst |
| LPIPS-anchor | 0.470 | worst |
| Flow error | 28.80 | worst |
| CLIP-anchor | 0.981 | among the best for smooth_camera |

The split between pixel/flow (terrible) and CLIP-anchor (excellent) is the clearest case of metric–human disagreement in the battery. Manual inspection confirms the video looks fine to a human viewer: the camera pans smoothly over a stable mountain scene with no deformation. This case is the empirical basis for the disagreement-resolution discussion in §7.4 and for the addition of CLIP-anchor to the metric suite.

The worst case by ArcFace identity is a different video entirely: `human_dynamic_simple_001` (basketball slam-dunk), with an ArcFace score of 0.250 and a detection rate of 6 out of 16 frames. The pixel metrics consider this video stable (SSIM-anchor 0.858, LPIPS-anchor 0.130, flow error 5.11) — none of them are unusual for a dynamic-action prompt. ArcFace alone catches the failure that human inspection rates as the most severe in the entire battery.

The worst case by LPIPS-anchor is a near-tie between the mountain pan and `scene_smooth_detailed_002` (coastal-town aerial). Both are smooth-camera scenes; both score well on CLIP-anchor; neither is rated as a real failure by human inspection. This reinforces the smooth-camera-overpenalisation finding.

## 7.3 Failure Category Frequencies

From the 23 annotation rows, the frequency of each top-level category is:

```
Structural Deformation:         9 rows (9 distinct videos)
Object / Identity Drift:        4 rows (4 distinct videos)
Extra Limb / Hallucination:     2 rows (2 distinct videos)
Prompt Under-Motion:            2 rows (2 distinct videos)
Texture Flicker:                2 rows (2 distinct videos)
Metric-Human Disagreement:      2 rows (2 distinct videos)
Metric-Human Agreement (good):  2 rows (2 distinct videos)
```

Two patterns stand out. First, Structural Deformation dominates: it is the most common category by a wide margin and the only one observed across all three subject types (humans, animals, scenes). Second, Extra Limb / Hallucination is restricted to human-action prompts where the prompt contains repeated body-part concepts (hands, basketball). This restriction is suggestive of the mechanism: the model is over-producing prompt-conditioned content without spatial coherence constraints. Whether the same mechanism appears under different prompt phrasings is an open question.

## 7.4 Metric–Human Disagreement: Resolution

Two disagreement types are documented and resolved.

**Type A — Global-motion over-penalisation.** Pixel metrics (SSIM, flow error) and the LPIPS perceptual metric all over-react to legitimate global camera motion. The mountain-pan case (`scene_smooth_simple_002`) is the cleanest example: every pixel/flow metric rates it as the worst case in the battery, but human inspection finds no failure and CLIP-anchor confirms the content is stable.

The mechanism is straightforward: SSIM and LPIPS compare images at fixed spatial locations, so any global translation of the image (which is what a camera pan is) shows up as a maximum-magnitude difference at every pixel that is not in the unchanged background. Farneback flow handles small displacements well but degrades on large global flows, inflating the warping error. CLIP, by contrast, projects each frame into a semantic feature space that is approximately translation-invariant — a pan does not change the "this is a mountain landscape" representation.

The resolution is methodological: when interpreting any pixel-anchor or flow metric on smooth-camera prompts, report CLIP-anchor alongside as a sanity check. If CLIP-anchor stays high (above ~0.97 in our experience) and human inspection confirms stability, the pixel/flow signal is a global-motion artefact, not a content drift.

**Type B — Small-artefact under-penalisation.** Pixel and perceptual metrics fail to flag locally severe failures when the affected region is spatially small relative to the frame. The basketball case (`human_dynamic_simple_001`) is the cleanest example: the player's hand spawns a duplicate and a second basketball appears mid-court, both of which are visually obvious; SSIM-anchor 0.858 and LPIPS-anchor 0.130 rate the video as stable.

The mechanism is also straightforward: pixel and perceptual metrics aggregate over the whole frame, so a small region that is dramatically wrong averages with a large region that is mostly correct and the score remains middling. ArcFace catches the failure because faces are spatially small enough that a degraded face produces a large change in the face-only embedding even when the rest of the frame is fine.

The resolution is again methodological: for human-subject prompts, always report ArcFace alongside the pixel and perceptual metrics. When ArcFace shows a sharp drop or detection failure that the pixel metrics don't show, the pixel metrics are under-penalising a localised severe failure.

## 7.5 ArcFace Detection Rate as a Quality Signal

ArcFace returned a usable cosine similarity score on 10 of the 13 human-subject videos. The three failures (zero detected faces in any frame) all correspond to outputs that human inspection independently rated as failures:

| Video | ArcFace detected frames | Human rating |
|---|---:|---|
| `pilot_human_001` | 0 | Severe under-motion; teeth artefacts; face barely renders. |
| `human_smooth_simple_001` | 0 | Same prompt as pilot_human_001; same failure pattern. |
| `human_smooth_simple_002` | 0 | Man walking toward camera from distance; face too small initially. |

Two of the three failures (the speaking-woman prompts) are quality failures: the face was generated badly enough that the detector refused to lock on. One (the man walking) is a geometric failure: the face is genuinely too small for the detector. Either way, the detection-rate is a useful complementary signal alongside the identity similarity score. We recommend it as a standard reporting field in any future evaluation of face-bearing video generations.

---

# 8. Discussion

## 8.1 Leg ↔ Tail Confusion

The single most surprising finding of the manual annotation is the recurrence of leg-to-tail morphing across two completely unrelated animal prompts: a bird taking off (legs morph into tail during the takeoff frames) and a horse galloping (one back leg merges with the tail in the closing frames). Neither prompt mentions either anatomical feature; the prompts are different species; the motion regimes are different.

The recurrence is hard to explain as coincidence. The cleanest hypothesis is that the AnimateDiff motion module does not have a stable representation of where a back leg ends and a tail begins, especially during rotational or articulated motion. Both back legs and tails are "thin elongated structures attached to the back half of an animal", and the spatial-attention layer has presumably learned a fuzzy concept that the motion module then propagates inconsistently across frames.

This is a candidate for an architectural fix: a model trained with explicit body-part keypoint conditioning would presumably not confuse a leg with a tail. We do not pursue this in Semester 2; it is documented here as a finding worth flagging in the thesis discussion.

## 8.2 Material / Fluid Drift

The coffee-pouring prompt (`scene_dynamic_detailed_002`) produces an unusual failure mode. The source cup contains dark coffee. As the liquid pours, it becomes clear (water-like) mid-air. By the time the liquid reaches the destination cup, it is no longer recognisably coffee. The source cup, meanwhile, still shows coffee at the start of the pour. The failure is not geometric — the pour trajectory is correct, the cups are stable, the steam rises plausibly — but a material-identity failure.

This is qualitatively distinct from limb morphing (which is geometric) and from identity drift in faces (which is feature-level). It deserves its own sub-category in any extended taxonomy, particularly for any future work on fluid simulation in generative video.

The metric pickup is weak: LPIPS-anchor catches some of the perceptual change (0.238, above the static-prompt median) but rates the video as no worse than a comparable scene-prompt average. SSIM and CLIP do not flag it. ArcFace is not applicable. A material-consistency metric — likely a colour-histogram or learned feature-statistic comparison between frame-0 liquid pixels and frame-15 liquid pixels — would be needed to detect this automatically.

## 8.3 Anatomical Micro-Failures as a Metric Blind Spot

The visual annotation surfaced three cases of small articulated structures failing while the surrounding scene remains plausible:

- The elderly man reading (`human_static_detailed_002`) — his right hand is missing the little finger.
- The violinist (`human_smooth_detailed_002`) — her fingers morph across frames; the violin's tuning keys also morph. (This was identified during the carry-over visual check; documented here for completeness.)
- The white bird perched on a branch (`animal_static_detailed_002`) — the beak changes shape entirely between frames.

In each case the failure is spatially small relative to the 512×512 frame: a missing finger is a few-pixel region; a morphing beak is a few-dozen-pixel region. The metric suite is blind to all three. SSIM, LPIPS, CLIP-f2f, CLIP-anchor, and flow error all score these videos at or near the median for their subject category. ArcFace is applicable only to the elderly man and gives him a score of 0.859 — third-best out of the 10 detected human videos — because the face is fine; ArcFace does not care about hands.

This is a real limitation of the multi-metric pipeline and one of the project's documented findings. A specialised metric — likely a hand-detection score combined with a per-hand temporal consistency check — would be needed to detect these failures automatically. The broader literature on hand generation in diffusion models is well aware of this problem [the "diffusion model hands" phenomenon is widely discussed]; this report adds the specific observation that the standard temporal-consistency metric suite cannot catch it either.

## 8.4 Zoom-Inflation of ArcFace and LPIPS

This finding emerged from the Semester-2 visual check (the violinist case) and is reported here because of its methodological implications for any future evaluation work. The violinist prompt is `human_smooth_detailed_002` — "A musician holding a violin on stage while the camera slowly zooms in". The baseline video has:

- ArcFace identity 0.466 (5th-worst among detected human videos)
- LPIPS-anchor 0.436 (3rd-worst across the entire battery)
- Both metrics suggest substantial drift / degradation.

Manual inspection of the baseline video, however, finds the face and body are entirely stable. The motion is genuinely a camera zoom-in; the subject does not change. The "drift" the metrics are flagging is the *zoom* — a smooth-camera motion that ArcFace's face crops and LPIPS's per-pixel feature comparisons both interpret as identity change.

This is a Metric–Human Disagreement of Type C, distinct from Types A and B in §7.4. The implication for the Semester-2 carry-over evaluation is that any improvement on zoom-camera prompts has to be interpreted carefully: if the carry-over reduces zoom (because the static reference biases the model toward a fixed framing), ArcFace and LPIPS will both improve mechanically, without any real gain in subject consistency. The Semester-2 report will report results split by motion category to make this explicit.

---

# 9. Conclusion and Semester 1 Deliverables

## 9.1 Summary

This report has built a diagnostic framework for temporal consistency in AnimateDiff and applied it to a balanced 39-prompt battery. The framework comprises a 9-metric automatic evaluation pipeline, a 6-category failure taxonomy with 4 recurring sub-patterns, and a structured set of 23 manual annotations across 13 representative videos. The framework's outputs were used to resolve two classes of metric–human disagreement (global-motion over-penalisation; small-artefact under-penalisation) and to identify three failure types that the metric suite is blind to (leg-tail confusion in animals, material-identity drift in fluids, anatomical micro-failures in small articulated structures).

The diagnostic finding that matters most for Semester 2 is the per-category mapping of failure mode to metric signature. Knowing that Structural Deformation triggers SSIM-anchor and LPIPS-anchor drops, that Extra Limb / Hallucination is caught primarily by ArcFace (when humans are involved) and is largely invisible to pixel metrics, and that Prompt Under-Motion produces pathologically *good* pixel-metric scores, lets us interpret the Semester-2 carry-over comparison far more sharply than a generic "did the metrics improve" check would.

## 9.2 Deliverables Checklist

| Deliverable | Location | Status |
|---|---|---|
| Prompt battery (39 prompts) | `prompts/prompt_battery.csv` + `pilot_prompts.csv` | Delivered |
| Generation pipeline | `scripts/generate_baseline.py`, `run_baseline_batch.py` | Delivered |
| 9-metric evaluation pipeline | `scripts/compute_metrics_full.py`, `run_improved_metrics.py` | Delivered |
| Per-video metric outputs | `metrics/*_full_metrics.json` (39 files) | Delivered |
| Aggregate metric CSV | `metrics/baseline_summary.csv` | Delivered |
| Worst-N CSVs and figures | `reports/worst_10_by_*.csv`, `reports/figures/` | Delivered |
| Failure taxonomy document | `annotations/failure_taxonomy.md` | Delivered |
| Structured manual annotations | `annotations/failure_annotations.csv` (23 rows) | Delivered |
| Human-vs-auto comparison | `annotations/human_vs_auto_comparison.csv` | Delivered |
| Evaluation explainer | `reports/evaluation_explained.md` | Delivered |
| Professor evidence pack | `reports/professor_evidence_pack.md` | Delivered |
| HTML demo report | `demo_for_professor/KLAI SAIF - Research Demo.html` | Delivered |
| Research log | `reports/research_log.md` | Delivered |
| This report | `reports/semester1_report.md` (this file) | Delivered |

## 9.3 What Is Ready for Semester 2

The Semester-2 inheritance is intentionally minimal and well-defined.

1. The exact same `compute_metrics_full.py` script will be used to score the carry-over videos. This guarantees the comparison is on identical metric definitions.
2. The exact same prompt battery will be re-generated under the carry-over intervention. This guarantees the paired statistical comparison is on matched prompts and matched seeds.
3. The 6-category taxonomy and the worst-N rankings serve as the prediction set for the Semester-2 failure-targeted analysis: prompts that the Semester-1 framework predicts will fail are the prompts most likely to benefit from the carry-over intervention.

The handoff is deliberately small. Every piece of Semester-2 work that uses Semester-1 outputs uses them as inputs to a clearly-defined function, not as ambient knowledge.

---

# 10. Future Work — Semester 2 Roadmap

Semester 2 is dedicated to the Layer-3 inference-time intervention proposed in the original research plan, plus four pre-registered extensions.

The intervention is *frame embedding carry-over*. The proposal's framing assumes an autoregressive generator that produces one frame at a time, with frame `t`'s features injected into frame `t+1`'s generation. AnimateDiff is not autoregressive: all 16 frames are produced in a single parallel U-Net pass. Semester 2 will therefore adapt the proposal's intent — a soft temporal memory of an early frame, applied across the whole clip — to an IP-Adapter-based mechanism. IP-Adapter [Ye et al., 2023] is a lightweight image-prompt adapter that injects features from a reference image into every cross-attention layer of the U-Net. Using frame 0 of the Semester-1 baseline as the reference, we apply IP-Adapter to all 16 frames of a re-generation with the same prompt and seed. This produces a paired comparison: baseline vs carry-over, on matched prompts and matched seeds.

The success criterion is pre-registered: a paired t-test (and Wilcoxon signed-rank backup) on the primary endpoints LPIPS-anchor and ArcFace identity, with Holm-Bonferroni correction across all 9 metrics, at family-wise α=0.05. The two primary endpoints are chosen because they are the metrics on which Layer 3 most plausibly improves the baseline (LPIPS-anchor for perceptual drift, ArcFace for identity preservation).

Four pre-registered extensions characterise the intervention beyond a single point estimate:

1. **E1 — RAFT optical flow** replaces the Semester-1 Farneback proxy with the modern RAFT estimator [Teed & Deng, 2020]. The Layer-3 flow improvement should hold under either estimator.
2. **E2 — Lambda sweep** varies the IP-Adapter scale parameter to characterise the dose-response curve.
3. **E3 — Middle-frame reference** uses frame 8 of the baseline (rather than frame 0) to test the sensitivity of the result to the reference-frame choice.
4. **E4 — Failure-targeted application** uses the Semester-1 taxonomy and per-video metric scores to predict which prompts will benefit most from carry-over, then tests whether the predicted-bad set indeed shows a larger improvement.

Pre-registration is documented in `reports/semester2_extensions_plan.md`, written before any Semester-2 code execution. Outcomes against the pre-registered criteria are the subject of the Semester-2 report.

---

# 11. References

Blattmann, A., Dockhorn, T., et al. (2023). *Stable Video Diffusion: Scaling Latent Video Diffusion Models to Large Datasets*. arXiv:2311.15127.

Caron, M., Touvron, H., et al. (2021). *Emerging Properties in Self-Supervised Vision Transformers* (DINO). ICCV.

Deng, J., Guo, J., Xue, N., & Zafeiriou, S. (2019). *ArcFace: Additive Angular Margin Loss for Deep Face Recognition*. CVPR.

Farnebäck, G. (2003). *Two-frame motion estimation based on polynomial expansion*. SCIA.

Guo, Y., Yang, C., Rao, A., et al. (2023). *AnimateDiff: Animate Your Personalized Text-to-Image Diffusion Models without Specific Tuning*. arXiv:2307.04725.

Heusel, M., Ramsauer, H., et al. (2017). *GANs Trained by a Two Time-Scale Update Rule Converge to a Local Nash Equilibrium* (FID). NeurIPS.

Ho, J., Jain, A., & Abbeel, P. (2020). *Denoising Diffusion Probabilistic Models*. NeurIPS.

Ho, J., Salimans, T., Gritsenko, A., et al. (2022). *Video Diffusion Models*. NeurIPS.

Holm, S. (1979). *A Simple Sequentially Rejective Multiple Test Procedure*. Scandinavian Journal of Statistics, 6(2), 65–70.

Huang, Z., He, Y., Yu, J., et al. (2023). *VBench: Comprehensive Benchmark Suite for Video Generative Models*. arXiv:2311.17982.

Karras, T., Aittala, M., Aila, T., & Laine, S. (2022). *Elucidating the Design Space of Diffusion-Based Generative Models* (EDM). NeurIPS.

Oquab, M., Darcet, T., et al. (2023). *DINOv2: Learning Robust Visual Features without Supervision*. arXiv:2304.07193.

Radford, A., Kim, J. W., Hallacy, C., et al. (2021). *Learning Transferable Visual Models From Natural Language Supervision* (CLIP). ICML.

Rombach, R., Blattmann, A., Lorenz, D., et al. (2022). *High-Resolution Image Synthesis with Latent Diffusion Models* (Stable Diffusion / LDM). CVPR.

Song, Y., & Ermon, S. (2019). *Generative Modeling by Estimating Gradients of the Data Distribution*. NeurIPS.

Teed, Z., & Deng, J. (2020). *RAFT: Recurrent All-Pairs Field Transforms for Optical Flow*. ECCV.

Unterthiner, T., van Steenkiste, S., et al. (2019). *Towards Accurate Generative Models of Video: A New Metric & Challenges* (FVD). arXiv:1812.01717.

Vaswani, A., Shazeer, N., Parmar, N., et al. (2017). *Attention Is All You Need*. NeurIPS.

Wang, Z., Bovik, A. C., Sheikh, H. R., & Simoncelli, E. P. (2004). *Image quality assessment: From error visibility to structural similarity* (SSIM). IEEE TIP, 13(4), 600–612.

Wilcoxon, F. (1945). *Individual Comparisons by Ranking Methods*. Biometrics Bulletin, 1(6), 80–83.

Yu, J., Wang, X., Tu, C., et al. (2023). *AnimateZero: Video Diffusion Models are Zero-Shot Image Animators*. arXiv:2312.03793.

Guo, Y., Yang, C., Rao, A., et al. (2024). *SparseCtrl: Adding Sparse Controls to Text-to-Video Diffusion Models*. arXiv:2311.16933.

Ye, H., Zhang, J., Liu, S., et al. (2023). *IP-Adapter: Text Compatible Image Prompt Adapter for Text-to-Image Diffusion Models*. arXiv:2308.06721.

Zhang, R., Isola, P., Efros, A. A., Shechtman, E., & Wang, O. (2018). *The Unreasonable Effectiveness of Deep Features as a Perceptual Metric* (LPIPS). CVPR.

---

*End of Semester 1 Report.*
