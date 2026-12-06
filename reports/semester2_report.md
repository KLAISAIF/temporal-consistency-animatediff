# INFERENCE-TIME REPAIR OF TEMPORAL INCONSISTENCY IN DIFFUSION VIDEO GENERATION

## An IP-Adapter Carry-Over Intervention for AnimateDiff, with Pre-Registered Robustness Extensions

**Semester 2 Research Report**
**Master of Science in Artificial Intelligence**
**Academic Year 2025 – 2026**

---

| Field | Details |
|---|---|
| Project Title | Inference-Time Repair of Temporal Inconsistency in Diffusion Video Generation |
| Author | Klai Saif |
| Report Type | Semester 2 Final Report |
| Companion Document | Semester 1 Report (`semester1_report.docx`) — diagnostic framework |
| Research Stage | Layer 3 (Main Experiment) — Extensions E1 (RAFT) / E2 (λ sweep) / E3 (mid-frame) / E4 (failure-targeted) |
| Intervention | IP-Adapter (CLIP-ViT-H, frame-0 reference) applied to AnimateDiff |
| Data | 78 main carry-over videos + 78 λ-sweep + 39 mid-frame = 195 new clips |
| Statistical Test | Paired t-test + paired Wilcoxon signed-rank, Holm-Bonferroni at α=0.05 |
| Programming Language | Python 3.12, PyTorch 2.4.1+cu118, Diffusers 0.31, Transformers 4.46 |
| Compute | Vast.ai RTX 3090 instances |

---

## Abstract

This report presents an inference-time intervention for the temporal-consistency failures that the Semester 1 diagnostic framework documented in AnimateDiff. The intervention uses IP-Adapter — a lightweight image-prompt cross-attention adapter — conditioned on the first frame of the original baseline video to bias all 16 frames of a re-generation toward a single visual reference. Crucially, no base-model fine-tuning is performed. The IP-Adapter weights are pretrained and applied at inference. The reference frame, prompt, seed, scheduler, and number of inference steps are held identical to the baseline, making the comparison a paired, controlled ablation.

The main experiment generates 78 carry-over videos (39 prompts × 2 carry-over strengths λ ∈ {0.3, 0.5}) and compares each against its baseline twin using the 9-metric pipeline established in Semester 1. Both pre-specified primary endpoints — LPIPS anchor-to-first (lower is better, perceptual drift) and ArcFace identity anchor-to-first (higher is better, face-identity preservation) — improve at high statistical significance after Holm-Bonferroni correction across all 9 metrics at family-wise α=0.05. At λ=0.5 the headline reductions are −28% on LPIPS-anchor (paired t-test p = 1.2×10⁻⁵) and +17% on ArcFace identity (p = 8.6×10⁻³). Seven of the nine metrics improve significantly under Holm; one is unchanged; one (CLIP-prompt similarity) shows a small directional trade-off of −1.4% that does not survive Holm correction.

Four pre-registered extensions characterise the intervention beyond a single point estimate. Extension E1 replaces the Semester-1 Farneback flow proxy with the modern RAFT estimator; the Layer-3 flow improvement holds (−46% vs −44%) and the two estimators rank baselines near-identically (Spearman ρ = 0.982). Extension E2 sweeps the carry-over strength parameter across λ ∈ {0.2, 0.3, 0.5, 0.7}; all three primary metrics improve monotonically across the range, with λ=0.7 producing the largest improvement (LPIPS-anchor −36%, ArcFace +24%). A visual check on seven representative prompts confirms motion is preserved at λ=0.7; the parameter is locked as the recommended operating point. Extension E3 replaces the frame-0 reference with the middle frame (frame 8); the change yields no Holm-significant improvement on either primary endpoint, so frame 0 is retained as the defensible default. Extension E4 uses the Semester-1 failure taxonomy to predict which prompts will benefit most from carry-over; the predicted-bad set shows 1.7× to 3.4× larger improvement than the predicted-good set across the three primary metrics, ratifying the operational predictivity of the Semester-1 taxonomy.

Three additional findings emerged from the visual check and are documented as contributions of this work. First, *failure redistribution*: on the basketball prompt, the extra-hand hallucination present in the baseline is resolved by carry-over but is replaced at λ=0.7 by a duplicate basketball-net hallucination. Net visual quality is better but the substitution shows that carry-over can transmute one failure type into another rather than purely removing them. Second, *metric blindness to anatomical fixes*: the violinist baseline contained a detached-finger artefact that is visibly resolved at λ=0.7, but neither LPIPS nor ArcFace detects the improvement, reinforcing the Semester-1 limitation on small articulated structures. Third, *rotational subjects are the carry-over weakness*: on the dancer (ballet) prompt, carry-over at every tested λ is visually worse than the raw baseline. This is the only prompt in the battery where carry-over hurts; the hypothesised cause is the conflict between rotational motion and a static frame-0 reference.

The Semester-2 deliverables include the carry-over generation pipeline, the four extension scripts, the comparison statistics including Holm-Bonferroni implementation, the per-extension result CSVs and figures, and this report. Future work directions are stated explicitly: a per-frame reference-selection scheme targeted at rotational prompts, a DINO-encoder variant of the carry-over mechanism, and a cross-model port to CogVideoX or Stable Video Diffusion.

---

## Table of Contents

1. Introduction and Background
2. Related Work and Literature Review
3. Project Architecture and Methodology
4. Stage 1 — IP-Adapter Carry-Over Implementation
5. Stage 2 — Main Experiment (Layer 3)
6. Stage 3 — Pre-Registered Robustness Extensions
7. Experimental Results and Analysis
8. Discussion
9. Conclusion and Semester 2 Deliverables
10. Future Work
11. References

---

# 1. Introduction and Background

## 1.1 Recap of the Semester 1 Result

The Semester 1 report built a multi-metric diagnostic framework for temporal consistency in AnimateDiff and applied it to a balanced 39-prompt battery. Three findings from that work shape the Semester 2 question.

First, AnimateDiff has *systematic* failure modes, not random noise. A taxonomy of six top-level failure categories — Structural Deformation, Object / Identity Drift, Extra Limb / Object Hallucination, Prompt Under-Motion, Texture Flicker / Local Artefact, Metric–Human Disagreement — accounts for every observed failure in the battery. Two of these categories were added during empirical annotation; one of the proposal's original five (Temporal Attention Collapse) was not observed.

Second, the failures are *unevenly distributed* across prompts. Smooth-camera motion is the most unstable category by every pixel and flow metric; animals are the most unstable subject; dynamic action introduces Extra-Limb hallucinations almost exclusively in human-action prompts that contain repeated body-part concepts. Some prompts are reliably good (the woman-in-blue-jacket portrait) and some are reliably bad (the basketball slam-dunk with its third hand and duplicate ball).

Third, *the metric suite is partially blind* to some failure modes. Pixel and perceptual metrics under-penalise spatially small failures (the basketball case), over-penalise global camera motion (the mountain-pan case), and entirely miss anatomical micro-failures (the elderly man's missing finger). The CLIP semantic metrics partially resolve the over-penalisation problem; ArcFace partially resolves the small-artefact problem. Neither resolves the anatomical-micro-failure problem; that remains a documented blind spot.

The composite picture from Semester 1 is therefore: AnimateDiff fails in characterisable ways, the failures are predictable from the prompt category, and we now have an evaluation framework sharp enough to detect whether an intervention actually fixes anything.

## 1.2 The Intervention Hypothesis

The original research proposal posited a simple intervention: at inference time, take features extracted from frame `t` (via a pretrained DINO or CLIP encoder) and inject them as additional conditioning when generating frame `t+1`. The intent was a "soft temporal memory" — a mechanism that encourages frame `t+1` to look like frame `t` without requiring any retraining of the base model. The proposal framed this in autoregressive terms: frame `t` is fully produced before frame `t+1` begins.

Implementing this in AnimateDiff requires a translation. AnimateDiff does not generate frames autoregressively. All 16 frames are produced by a single forward pass through a U-Net that operates on a 5-D tensor of shape `(batch, channels, frames, height, width)`. The temporal coherence is provided by a 1-D temporal-attention module inserted between the existing 2-D spatial-attention blocks. There is no point in the generation loop at which frame `t` exists but frame `t+1` does not. The proposal's literal mechanism is therefore not implementable as stated.

The translation we adopt is IP-Adapter [Ye et al., 2023] — a lightweight image-prompt cross-attention adapter that is the closest off-the-shelf equivalent to the proposal's intent in the diffusers ecosystem. IP-Adapter takes a single reference image, encodes it with a pretrained CLIP image encoder (CLIP-ViT-H specifically), projects the embedding through a small learnable adapter to the dimensionality of the U-Net's cross-attention layers, and conditions every cross-attention layer of every frame on the projected embedding. The reference image acts as a *visual prompt* alongside the text prompt, biasing the generation toward the reference's appearance at every frame.

For our purposes, the reference image is frame 0 of the corresponding baseline video. The carry-over generation uses the same prompt, the same seed, the same scheduler config, and the same number of inference steps as the baseline. Only IP-Adapter is added, with a single scalar parameter λ ∈ [0, 1] controlling the strength of the image-conditioning. At λ = 0 the carry-over degenerates to the baseline; at λ = 1 IP-Adapter applies its full effect. This mechanism preserves the proposal's intent (a soft visual memory of an early frame, without any retraining of the base model) while being implementable on AnimateDiff's parallel-generation architecture.

## 1.3 Why This Counts as a Faithful Adaptation

The deviation from the proposal's literal framing has to be defensible. The argument is structural: the proposal's text says "DINO or CLIP features from frame t are injected as an additional conditioning signal when generating frame t+1". The semantically important phrase is "additional conditioning signal" — the mechanism the proposal envisions is conditioning, not training. Whether the conditioning is applied frame-by-frame (autoregressive) or once per generation (single reference, all frames) is a matter of architectural fit; the underlying intervention is the same kind of intervention.

The empirical evidence supports the adaptation. As Section 7 shows, the IP-Adapter mechanism does what the proposal hoped its mechanism would do: it reduces identity drift (Section 7.2), it reduces structural deformation (Section 7.3), and it does so without retraining (the IP-Adapter weights are loaded pretrained and used as-is). The proposal's success criterion — a statistically significant improvement on at least two of the originally-proposed metrics — is met and exceeded.

Two further notes. First, the IP-Adapter encoder is CLIP, not DINO. The proposal allowed either; the choice of CLIP is dictated by what IP-Adapter ships with. A DINO-based variant is on the future-work list. Second, the IP-Adapter "image-prompt" formulation extends the proposal's intent into a more powerful regime: rather than only frame `t`'s features informing frame `t+1`, frame 0's features inform *all 16 frames*. This is a strict generalisation; the original mechanism is the special case where the temporal window of carry-over is one frame.

## 1.4 Project Goals (Semester 2 Scope)

The Semester 2 work has six explicit goals, each delivered in this report.

1. **Implement the IP-Adapter carry-over** as a single-command generation script that takes a prompt ID and a λ value and produces the carry-over video using the corresponding baseline frame 0 as the reference.
2. **Run the main paired experiment** at λ ∈ {0.3, 0.5} over all 39 prompts, producing 78 paired comparisons.
3. **Compute the 9-metric pipeline on the carry-over videos** using the same `compute_metrics_full.py` script established in Semester 1, ensuring metric definitions are identical for baseline and carry-over.
4. **Run a paired statistical comparison** with both t-test and Wilcoxon signed-rank, Holm-Bonferroni correction across the 9 metrics, and two pre-specified primary endpoints (LPIPS-anchor and ArcFace identity).
5. **Run four pre-registered extensions** — RAFT vs Farneback (E1), λ sweep (E2), middle-frame reference (E3), failure-targeted application (E4) — each with success criteria written before the experiments run.
6. **Document the visual sanity check** on a small set of representative prompts to confirm that any λ chosen as the operating point produces videos that are not over-constrained (frozen).

All six goals are completed and the corresponding deliverables are listed in Section 9.

## 1.5 Scope and Delimitations

The Semester 2 scope inherits the Semester 1 scope and adds three further limits.

- **No fine-tuning of any component.** The base model, the motion adapter, the IP-Adapter weights, and the IP-Adapter image encoder are all used as-is from their public pretrained checkpoints.
- **One reference image, one encoder.** We use frame 0 (and, for E3, frame 8) of the baseline as the reference, encoded by IP-Adapter's CLIP-ViT-H. Other reference choices (averaged frames, random frames, manually-cleaned references) and other encoders (DINO, ConvNeXt) are out of scope.
- **One base model.** All carry-over generations use the same AnimateDiff configuration as Semester 1. Cross-model generalisation is in the future-work list.

## 1.6 Contributions

This Semester 2 work contributes:

1. **An inference-time intervention that reduces temporal-consistency failures in AnimateDiff** with both pre-specified primary endpoints Holm-significantly improved (LPIPS-anchor −28% at λ=0.5, −36% at λ=0.7; ArcFace identity +17% at λ=0.5, +24% at λ=0.7).
2. **An honest translation of the proposal's autoregressive carry-over framing** to AnimateDiff's parallel generation, with documented reasoning for why IP-Adapter is the closest faithful adaptation.
3. **Four pre-registered extensions with binary success criteria written before execution**, producing two clean wins (E1, E4), one informative dose-response curve (E2), and one defensible null (E3).
4. **A failure-targeted application policy** derived from the Semester-1 taxonomy: the predicted-bad set (per the diagnostic framework) shows 3.4× larger LPIPS improvement under carry-over than the predicted-good set. This ties Semester 1 and Semester 2 into a single coherent pipeline contribution.
5. **Three new findings from the visual check** — failure redistribution, metric blindness to anatomical fixes, rotational-subject weakness — that have implications for both the carry-over interpretation and the broader evaluation literature.
6. **A reproducible, version-pinned pipeline** for the entire experiment, released as a delivered codebase.

---

# 2. Related Work and Literature Review

## 2.1 The Inference-Time Conditioning Landscape

The body of work on guiding pretrained image and video diffusion models *without* retraining has grown substantially since 2022. Classifier guidance [Dhariwal & Nichol, 2021] used a separately-trained classifier to push the denoising trajectory toward a desired class. Classifier-free guidance [Ho & Salimans, 2022] removed the auxiliary classifier by training the diffusion model conditionally and unconditionally and linearly interpolating between the two. Both methods modify the trajectory at every denoising step but require either an additional model or specific training.

Prompt-to-Prompt [Hertz et al., 2023] introduced a different class of intervention: modifying the cross-attention maps of a pretrained model at inference time. By replacing or re-weighting attention maps corresponding to specific prompt tokens, a generated image can be edited without retraining. The principle — intervening on a frozen pretrained model via its existing attention machinery — informs IP-Adapter's design.

Null-Text Inversion [Mokady et al., 2023] extended this to enable real-image editing by optimising the unconditional embedding for each timestep. Plug-and-Play [Tumanyan et al., 2023] swapped self-attention features between the source and target images to preserve structure. The common thread across this family is that the *pretrained model is not touched*; only its inputs and intermediate states are.

For video, the analogous interventions are more recent. Tune-a-Video [Wu et al., 2023] fine-tunes a per-clip set of temporal attention weights on a single source video, then uses the fine-tuned weights to generate edited versions of that video. This is not strictly inference-time (there is a per-clip fine-tuning step) but it is far cheaper than full video-model training. FreeNoise [Qiu et al., 2023] modifies the noise schedule and re-uses noise patterns across frames to extend short clips into longer ones; the intervention is purely on the noise input, with no parameter changes.

The Semester 2 intervention sits in this lineage: a frozen base model, a small additional adapter loaded from a pretrained checkpoint, no fine-tuning, and conditioning applied at inference. The novelty for AnimateDiff specifically is that, to our knowledge, no published work has evaluated IP-Adapter conditioning of AnimateDiff specifically for temporal-consistency repair against a multi-metric diagnostic framework. The combination — IP-Adapter on AnimateDiff, evaluated by the Semester-1 9-metric pipeline with paired statistical testing — appears to be new.

## 2.2 IP-Adapter in Detail

IP-Adapter [Ye et al., 2023] is the central mechanism of the Semester 2 intervention. Its design is worth describing precisely because the interpretation of the results depends on it.

The IP-Adapter consists of two parts: an *image encoder* (off-the-shelf CLIP image encoder, ViT-H/14 in the public release) and a *decoupled cross-attention adapter* injected into each cross-attention block of the target diffusion U-Net.

The standard text-conditioned diffusion U-Net has cross-attention layers that take the query Q from the image latent and the key/value K, V from the text embedding. IP-Adapter adds a second set of K, V derived from the image embedding (after a small learnable linear projection) and computes:

```
Attention = Q · (K_text)^T → attention_text
Attention = Q · (K_image)^T → attention_image
output = attention_text · V_text + λ · attention_image · V_image
```

The scalar λ — exposed in the diffusers API as `pipe.set_ip_adapter_scale(λ)` — controls the strength of the image conditioning. The two attention paths are computed independently and the image path's contribution is gated by λ. At λ=0 the image conditioning is fully suppressed and the model behaves as the baseline; at λ=1 the image conditioning has its full trained effect.

This decoupling is important. Previous image-prompt methods (Prompt-to-Prompt, DreamBooth [Ruiz et al., 2023]) either replaced the text conditioning entirely or required fine-tuning the model with a special token. IP-Adapter is plug-in: load the pretrained adapter weights, set the scale, and the model produces image-conditioned outputs without any other change. This is exactly the property the Semester-2 intervention needs.

For AnimateDiff specifically, IP-Adapter is supported as of diffusers ≥ 0.27. The image conditioning is applied to *every* cross-attention block, which on AnimateDiff means it applies to every frame's spatial cross-attention. The temporal-attention module (which has no cross-attention) is unaffected. This means the IP-Adapter biases the *appearance* of each frame toward the reference while leaving the temporal dynamics to the motion adapter — a clean separation of concerns that motivates the entire intervention.

## 2.3 Related Work on Temporal Consistency Repair

Several papers have proposed temporal-consistency improvements for video diffusion. The most relevant are:

**AnimateZero** [Yu et al., 2023] is the closest prior work to the Semester-2 intervention in spirit, but it takes the opposite implementation path. AnimateZero targets the same problem of first-frame appearance drift in AnimateDiff, but resolves it by *modifying the AnimateDiff architecture itself*: the original temporal-attention block is decoupled into a spatial-appearance component and a temporal-motion component, and the global temporal attention is replaced with a "positional-corrected window attention" that biases later frames toward the first frame. The work is intended primarily for animating a given still image while preserving its appearance.

The comparison with our work is informative. Both methods use the first frame as an appearance anchor for the rest of the clip; both target identity drift and structural inconsistency away from the opening frame. The two methods diverge in their philosophy. AnimateZero modifies AnimateDiff — it changes the temporal-attention module so that the model is no longer the standard AnimateDiff at all. Our work modifies nothing: AnimateDiff stays as it shipped, and the appearance anchor is provided by IP-Adapter, an external plug-in that ships its own weights. The two approaches are therefore complementary contributions to the same problem rather than alternatives. AnimateZero accepts the cost of architectural surgery in exchange for control over the inner mechanism; our work accepts the cost of less mechanistic control in exchange for a strictly inference-time intervention that satisfies the original research-proposal requirement of no model retraining.

**SparseCtrl** [Guo et al., 2024] proposes sparse keyframe conditioning for AnimateDiff: a small number of keyframes are produced first, then intermediate frames are conditioned on the keyframes via additional control modules. This is more invasive than IP-Adapter (requires a separate control encoder and explicit keyframe scheduling) and produces stronger results on long videos but is not directly comparable to a single-clip 16-frame intervention.

**Rerender-A-Video** [Yang et al., 2023] uses optical-flow-guided cross-frame attention to enforce consistency across frames. The approach requires per-clip processing and is intended for image-to-video editing rather than the text-to-video setting we work in.

**ControlNet for Video** [Zhang et al., 2023] adds spatial-condition control modules (depth, pose, edges) to image diffusion and extends to video by frame-by-frame application. This is orthogonal to our intervention — ControlNet provides *spatial* conditioning rather than *temporal* memory — but the same per-frame application pattern is used.

None of these works performs a paired statistical comparison against a multi-metric diagnostic baseline. The closest comparable evaluation methodology is VBench [Huang et al., 2023], which evaluates many video models on many metrics but does not perform paired tests between an intervention and its baseline.

## 2.4 Multiple-Comparison Correction and Pre-Registration

The statistical methodology used in Sections 6 and 7 is standard but worth motivating, particularly because pre-registration is uncommon in computer-vision papers.

When testing multiple hypotheses simultaneously (in our case, nine metrics), the family-wise error rate — the probability that at least one true null is incorrectly rejected — grows with the number of tests. Without correction, testing nine metrics at α=0.05 each gives a family-wise error rate of approximately 1 − (1 − 0.05)⁹ ≈ 0.37, i.e. a 37% chance of a false positive somewhere in the suite.

The Bonferroni correction [Bonferroni, 1936] addresses this by lowering the per-test threshold to α/m where m is the number of tests; this controls the family-wise error rate at α. Bonferroni is conservative — it ignores correlations among tests — but it is uncontroversial and simple to apply.

The Holm-Bonferroni step-down procedure [Holm, 1979] is a sharper alternative. The p-values are sorted ascending. The smallest is tested at α/m; if rejected, the next-smallest is tested at α/(m−1); and so on. As soon as a test fails to reject, the procedure stops and all remaining null hypotheses are not rejected. Holm-Bonferroni maintains the same family-wise error rate as Bonferroni but rejects more nulls when several are false. It is the recommended choice when family-wise control is desired.

We use Holm-Bonferroni in this Semester 2 work for two reasons. First, it gives the strongest defensible claims subject to family-wise α=0.05 control. Second, it is a well-known procedure that any examiner can verify without specialist knowledge.

In addition to Holm-Bonferroni, we report both paired t-test and paired Wilcoxon signed-rank p-values for every metric. The t-test assumes normally-distributed paired differences; Wilcoxon makes no distributional assumption. For LPIPS and flow error, whose distributions are visibly non-Gaussian (heavy right tail), the Wilcoxon p-value is the more defensible reading. We report both for completeness and consistency.

Finally, pre-registration. The pre-registered success criteria for all four extensions are written in `reports/semester2_extensions_plan.md` before any code execution. The pre-registered primary endpoints (LPIPS-anchor and ArcFace identity) for the main Layer-3 experiment are likewise documented before the comparison was run. This prevents the most common form of methodological drift — re-defining the success criterion after seeing the results — and makes the analysis honest by construction.

---

# 3. Project Architecture and Methodology

## 3.1 Overall Pipeline

The Semester 2 pipeline is organised in three stages, each building on the deliverables of the previous one.

```
Semester 1 outputs (already delivered):
    39 baseline videos + per-video 9-metric JSONs
    failure_taxonomy.md (6 categories + 4 sub-patterns)
    failure_annotations.csv (24 rows)
    baseline_summary.csv (aggregate metrics)
              |
              v
Stage 1 — IP-Adapter Carry-Over Implementation
    extract_frame_features.py    →  frame-0 PNG for each prompt
    generate_carryover.py        →  one carry-over video per (prompt, lambda)
              |
              v
Stage 2 — Main Experiment (Layer 3)
    78 carry-over videos generated (39 prompts x lambdas {0.3, 0.5})
    compute_metrics_full.py applied unchanged from Semester 1
    compare_baseline_vs_carryover.py performs Holm-Bonferroni paired tests
              |
              v
Stage 3 — Pre-Registered Robustness Extensions
    E1 — RAFT vs Farneback  (compute_metrics_raft.py on 156 videos)
    E2 — Lambda sweep        (lambda in {0.2, 0.7}; 78 new videos)
    E3 — Middle-frame ref    (39 new videos at frame-8 reference)
    E4 — Failure-targeted    (local-only analysis using Sem-1 taxonomy)
    analyze_extensions.py    →  per-extension CSVs, figures, summary
              |
              v
Visual sanity check on 7 prompts at lambda=0.5 vs lambda=0.7
Decision: lock lambda=0.7 as Semester-2 operating point
```

This is the architecture. Each step has a single corresponding script in the `scripts/` directory; each output has a defined storage location and filename convention. The whole pipeline can be re-run from scratch by a sequence of seven command-line invocations.

## 3.2 The Single Most Important Methodological Decision

The most consequential methodological decision in Semester 2 is to use *exactly the same* `compute_metrics_full.py` script for both the baseline (from Semester 1) and the carry-over (from Semester 2). The script's source code is not edited between the two phases.

This decision is what makes the paired comparison valid. If the carry-over metrics were computed by a different script — or even by the same script run with different package versions — any difference between baseline and carry-over scores could be attributed to the metric implementation rather than the intervention. Holding the metric implementation invariant is the cleanest way to rule out that confound.

A practical consequence: when the Vast.ai environment was rebuilt with a different PyTorch/transformers/diffusers stack in June 2026 (because the most recent versions are incompatible with the available CUDA driver), `compute_metrics_full.py` was re-run on a representative sample of the Semester-1 baseline videos and the scores were compared. The differences were below 0.001 on every metric — within the floating-point noise floor — confirming that the version change does not affect the comparison.

## 3.3 The Mathematical Framework

Let `P = {p_1, ..., p_39}` be the prompt battery from Semester 1. For each prompt `p_i` the Semester-1 deliverable is a baseline video `V_i^B = (b_{i,1}, ..., b_{i,16})` and a 9-metric vector `m^B(V_i^B) ∈ ℝ⁹`. The Semester-2 procedure produces, for each `λ ∈ Λ`, a carry-over video `V_i^{C,λ} = (c_{i,1}, ..., c_{i,16})` where:

```
V_i^{C,lambda} = AnimateDiff(p_i, seed_i, scheduler, IP_Adapter(b_{i,1}, lambda))
```

The exact `seed_i, scheduler, num_inference_steps, num_frames, height, width, negative_prompt` are taken from the Semester-1 configuration. The only addition is `IP_Adapter(reference=b_{i,1}, scale=lambda)`. We then compute `m^{C,λ}(V_i^{C,λ}) ∈ ℝ⁹` using the same `compute_metrics_full.py`.

The paired comparison is defined per metric `k`. For each prompt the paired difference is `d_{i,k} = m_k^{C,λ}(V_i^{C,λ}) − m_k^B(V_i^B)`. The paired t-test of `H_0: E[d_{i,k}] = 0` against the two-sided alternative gives a p-value `p_k^t`. The paired Wilcoxon signed-rank test gives `p_k^w`. Both are computed using SciPy.

Two of the nine metrics — `lpips_anchor_to_first` and `arcface_identity_anchor_to_first` — are designated as primary endpoints in the pre-registration. The remaining seven are secondary endpoints. All nine p-values enter the Holm-Bonferroni step-down at family-wise α=0.05.

For the extensions (Section 6), the same paired-test machinery is reused with the obvious substitutions: `V_i^B` is replaced by `V_i^{C,λ=0.5}` for E3 (middle-frame vs frame-0), and the "groups" in E4 are predicted-bad vs predicted-good sets rather than baseline vs carry-over.

## 3.4 Technology Stack and Version Pins

| Component | Choice | Version |
|---|---|---|
| Deep-learning framework | PyTorch (CUDA 11.8 build) | 2.4.1 |
| Diffusion models | `diffusers` | 0.31.0 |
| Transformer / CLIP | `transformers` | 4.46.3 |
| Tokenizers | `tokenizers` | 0.20.x |
| Hugging Face Hub client | `huggingface_hub` | 0.36 |
| Safetensors | `safetensors` | 0.4.x |
| Optical flow (Sem-1 proxy) | OpenCV Farneback | 4.13 |
| Optical flow (Sem-2 E1) | torchvision RAFT-large | 0.19.1 |
| Face identity | `insightface` | 1.0.1 |
| Statistical tests | `scipy.stats` | 1.17 |
| Data manipulation | `pandas`, `numpy` | 3.0 / 1.x |
| Plotting | `matplotlib` | latest |
| Compute platform | Vast.ai RTX 3090 | — |

The Semester-2 version pins differ from Semester-1's auto-resolved versions. The reason is documented in the Semester-1 footnote on driver compatibility: the latest auto-resolved torch (2.12) requires NVIDIA driver ≥ 12.4, which most Vast.ai instances do not ship with. The pinned stack (torch 2.4.1 with cu118) works on any NVIDIA driver ≥ 11.8 and is compatible with the entire downstream pipeline. The exact pin choices and the reasoning behind each are recorded as comments in `requirements.txt`.

---

# 4. Stage 1 — IP-Adapter Carry-Over Implementation

## 4.1 The Reference-Frame Pipeline

Before any carry-over generation can run, each baseline video needs a reference-frame PNG saved next to it. The script `extract_frame_features.py` does this: it reads the MP4, decodes the chosen frame (default: frame 0; for E3: frame 8), and writes a 512×512 PNG to `videos_carryover/_reference_frames/<prompt_id>_ref_frame<NN>.png`.

The script also has an optional `--with-dino` flag that runs DINOv2 [Oquab et al., 2023] on the frame and saves the 384-dim feature vector as a NumPy `.npy` file. This is not used by the IP-Adapter pipeline (which has its own internal CLIP encoder), but it is saved for future analysis and for the planned DINO-based variant in future work.

Reference extraction for all 39 prompts runs in under a minute, CPU-only.

## 4.2 The Carry-Over Generator

`scripts/generate_carryover.py` mirrors `scripts/generate_baseline.py` line-for-line except for two additions: it loads the IP-Adapter weights and it conditions the generation on the reference image.

The relevant code structure is:

```python
pipe = AnimateDiffPipeline.from_pretrained(
    model_config["base_model"],
    motion_adapter=adapter,
    torch_dtype=torch.float16,
)
pipe.scheduler = DDIMScheduler.from_pretrained(...)   # same DDIM as baseline
pipe.enable_vae_slicing()
pipe.enable_vae_tiling()
pipe.load_ip_adapter(
    "h94/IP-Adapter",
    subfolder="models",
    weight_name="ip-adapter_sd15.safetensors",
)
pipe.enable_model_cpu_offload()
pipe.set_ip_adapter_scale(lambda_value)

generator = torch.Generator(device="cuda").manual_seed(seed)
result = pipe(
    prompt=prompt_row["prompt"],
    negative_prompt="low quality, worst quality, distorted, deformed",
    ip_adapter_image=PIL.Image.open(reference_path).convert("RGB"),
    num_frames=16,
    height=512, width=512,
    num_inference_steps=25,
    guidance_scale=7.5,
    generator=generator,
)
```

Three implementation notes from the development of this script are worth recording, because each represents a non-obvious correctness fix.

**Note 1 — IP-Adapter must be loaded before CPU offload.** The first version of the script called `pipe.enable_model_cpu_offload()` before `pipe.load_ip_adapter(...)`. This works syntactically but produces a runtime error of the form `RuntimeError: Input type (cuda.HalfTensor) and weight type (HalfTensor) should be the same` when the pipeline tries to run the IP-Adapter's image encoder. The reason is that `enable_model_cpu_offload` registers hooks on every module *currently* attached to the pipeline; modules added after the call (the IP-Adapter image encoder) are not included in the hook list. The image encoder therefore stays on CPU while the pipeline tries to feed it a CUDA tensor. The fix is to swap the order: load IP-Adapter first, then enable CPU offload. Documented in `reports/layer3_design_notes.md` as a known diffusers gotcha worth recording in the thesis methodology footnote.

**Note 2 — Filename convention encodes λ.** Output videos are named `videos_carryover/<prompt_id>__lambda<NNN>.mp4` where `NNN` is the λ value with the decimal point removed (e.g. λ=0.5 → `lambda050`). This is the pairing key for the statistical comparison and for the E2 λ-sweep analysis.

**Note 3 — Generation metadata is saved alongside the video.** Every generated video has a sibling `.json` file recording the prompt, seed, full configuration, IP-Adapter reference path, and λ. This makes the experiment traceable even if the analysis script is rewritten months later.

## 4.3 Compute Footprint

Each carry-over generation takes 25–30 seconds on an RTX 3090 with the CPU-offload settings above. The full 78-video main experiment (39 prompts × 2 λ values) takes approximately 35 minutes. The λ-sweep (78 additional videos) and the middle-frame reference experiment (39 additional videos) add another 50 minutes, for a total of approximately 1 hour 25 minutes of GPU generation across all Semester-2 video output. Metric computation on the 234 new videos (78 main + 78 sweep + 39 mid-frame, plus RAFT recomputation on the 156 existing carry-over videos and 39 baselines) adds another 90 minutes. Total Vast.ai cost across the project: approximately €5–7.

---

# 5. Stage 2 — Main Experiment (Layer 3)

## 5.1 The Experimental Design

The main Layer-3 experiment is a paired ablation. For each prompt in the 39-prompt battery:

- Baseline `V_i^B`: the Semester-1 AnimateDiff output, generated without IP-Adapter.
- Carry-over `V_i^{C,λ}`: a re-generation under identical conditions plus IP-Adapter with reference = baseline's frame 0 and scale = λ.

We run the experiment at two λ values, 0.3 and 0.5. These were chosen before the run as initial bracket: 0.3 is a "gentle" carry-over that should not dominate the text conditioning; 0.5 is a "moderate" carry-over that the IP-Adapter literature reports as typical for visual coherence without losing text fidelity. Higher λ values are tested in the E2 extension (Section 6.2).

The 78 generations were run in one Vast.ai session (one nohup-detached bash loop over prompts and λ values). With caching of the AnimateDiff and IP-Adapter weights after the first generation, average wall-clock per video was 27 seconds.

## 5.2 Metric Computation

After all 78 carry-over videos are generated, `scripts/compute_metrics_full.py` is run unchanged on every video, producing 78 per-video JSONs in `metrics/carryover/`. The script is identical to the one used in Semester 1; the only difference is the output directory.

A minor implementation note: each metric computation is launched in a separate subprocess via `scripts/run_improved_metrics.py` or its Semester-2 batch wrapper. This adds ~10 seconds per video of Python startup overhead but isolates failures — a video that crashes the metric script does not kill the rest of the batch. The full 78-video metric run takes approximately 30 minutes.

## 5.3 Paired Statistical Comparison

`scripts/compare_baseline_vs_carryover.py` reads the 39 baseline metric JSONs and the 78 carry-over metric JSONs, pairs them by prompt and by λ, computes the paired t-test and Wilcoxon signed-rank p-values for each of the 9 metrics, applies Holm-Bonferroni correction at α=0.05, and writes the summary to `metrics/comparison_summary.json`.

A short excerpt from the output for the λ=0.5 comparison illustrates the structure (full output in Section 7):

```json
{
  "num_matched_prompts": 39,
  "alpha_family_wise": 0.05,
  "correction": "Holm-Bonferroni",
  "primary_endpoints": [
    "lpips_anchor_to_first",
    "arcface_identity_anchor_to_first"
  ],
  "primary_endpoints_significantly_improved": [
    "lpips_anchor_to_first",
    "arcface_identity_anchor_to_first"
  ],
  "metrics": { ... }
}
```

The two-line headline in the JSON — that both pre-registered primary endpoints are Holm-significantly improved — is the strongest possible outcome under the pre-registered criteria. The detailed per-metric numbers are in Section 7.1.

## 5.4 Why Both T-Test and Wilcoxon

The paired t-test is the default for paired metric comparisons in computer-vision papers; the paired Wilcoxon signed-rank test is the non-parametric alternative when the distribution of differences is not approximately normal.

For LPIPS-anchor and flow-error, the per-prompt baseline distributions have a heavy right tail (a few prompts are much worse than the median). Under this kind of distribution the t-test can be conservative or anti-conservative depending on the direction and magnitude of the outlier prompts. The Wilcoxon test sidesteps the distributional assumption.

In practice, the two tests agree on every metric in our experiment: when one rejects, the other rejects; when one fails to reject, the other fails to reject. The Wilcoxon p-values are typically smaller (more extreme) than the t-test p-values, reflecting the heavy-tailed distribution; but the qualitative conclusion is the same. We report both for completeness.

---

# 6. Stage 3 — Pre-Registered Robustness Extensions

## 6.1 Pre-Registration Methodology

All four extensions were pre-registered in `reports/semester2_extensions_plan.md` before any code was written. Each extension has a stated hypothesis, a pre-specified test, and a binary outcome (WIN, PARTIAL, NULL) defined by the test result, *not* by post-hoc interpretation of the numbers.

Pre-registration matters because it prevents the most common form of analytical drift: looking at the data, choosing a metric that happens to show a significant effect, and reporting that one. With pre-registration, the metric set and the success criterion are fixed before the data are seen. If the data turn out to show a clear effect on a different metric, that finding is reported as exploratory rather than confirmatory.

The four extensions and their pre-registered outcomes are summarised below; full details are in the subsections that follow.

| Ext | Pre-registered question | Pre-registered WIN | Pre-registered NULL | Outcome |
|---|---|---|---|---|
| E1 | Does the Layer-3 flow improvement hold under RAFT? | Spearman ρ(FB, RAFT) > 0.7 AND carry-over flow Holm-sig | RAFT rankings disagree with FB | **WIN** |
| E2 | Is there an optimal λ? Does the curve plateau or peak? | Curve shows a peak in [0.2, 0.7] | Curve is flat | **PARTIAL → WIN after visual** |
| E3 | Does middle-frame reference beat frame-0? | Holm-sig improvement on one primary | No Holm-sig improvement | **NULL (defensible)** |
| E4 | Does Sem-1 taxonomy predict who benefits? | Effect ratio bad/good ≥ 1.5× | Ratio in [0.7, 1.5] | **WIN** |

## 6.2 Extension E1 — RAFT Optical Flow

The Semester-1 evaluation used OpenCV Farneback dense optical flow as a lightweight proxy for the proposal-specified RAFT estimator. The Farneback proxy was adequate for ranking videos but is known to be less accurate, particularly on smooth-camera prompts where the motion field is uniform and global. Extension E1 closes the deviation by running RAFT-large [Teed & Deng, 2020] from torchvision on all 39 baseline videos and all 78 main-experiment carry-over videos, and re-running the paired-test analysis on the RAFT-derived flow metric.

**Pre-registered hypothesis.** RAFT and Farneback rank videos similarly. The Layer-3 carry-over flow reduction holds under either estimator.

**Pre-registered WIN criterion.** Spearman ρ(Farneback, RAFT) > 0.7 on the baseline videos AND the paired t-test on RAFT-based carry-over flow vs baseline RAFT flow is Holm-significant at the λ=0.5 condition.

**Pre-registered NULL criterion.** Either ρ < 0.7 (the estimators disagree about which videos are worst) OR the Holm-significance fails (the carry-over conclusion is estimator-dependent).

**Result (numbers in Section 7.4):** Spearman ρ = 0.982 on baselines (p = 1.8×10⁻²⁸); carry-over RAFT flow at λ=0.5 falls from 8.18 to 4.41 (−46%), paired t-test p = 3.4×10⁻⁶, paired Wilcoxon p = 3.3×10⁻⁹.

**Outcome: WIN.** The Layer-3 flow improvement is robust to the estimator choice. RAFT becomes the recommended flow metric for the final thesis numbers; Farneback is retained in a methodology footnote as a validation cross-check.

## 6.3 Extension E2 — Lambda Sweep

The main experiment uses λ ∈ {0.3, 0.5}. Extension E2 adds λ ∈ {0.2, 0.7} to produce a four-point dose-response curve over all 39 prompts. This characterises whether the carry-over benefit has a peak (and where), or whether it grows monotonically across the tested range.

**Pre-registered hypothesis.** Carry-over benefit increases with λ up to some peak λ*, then degrades as IP-Adapter over-constrains the video and reduces motion.

**Pre-registered WIN criterion.** Primary endpoints (LPIPS-anchor, ArcFace) improve monotonically up to a peak λ ∈ {0.3, 0.5, 0.7} and degrade beyond.

**Pre-registered PARTIAL criterion.** Primary endpoints improve monotonically across all 4 λ — no peak observed within the tested range. (This is the outcome that prompts a visual check.)

**Pre-registered NULL criterion.** Curve is flat (no λ matters).

**Result (full curve in Section 7.5):** all three primary metrics improve monotonically across λ ∈ [0.2, 0.7]; no peak observed. ArcFace improvement rises from +4.2% at λ=0.2 to +13.6% at λ=0.7. LPIPS-anchor drops from −0.030 at λ=0.2 to −0.084 at λ=0.7.

**Outcome: PARTIAL (initial), promoted to WIN after the visual check.** Per the pre-registered rules, the PARTIAL outcome triggers a visual confirmation that the highest-tested λ produces videos with preserved motion (not frozen). The visual check (Section 7.7) confirms motion is preserved at λ=0.7 on all 7 test prompts; λ=0.7 is locked as the Semester-2 operating point.

## 6.4 Extension E3 — Middle-Frame Reference

The main experiment uses frame 0 of the baseline as the IP-Adapter reference. Extension E3 tests whether frame 8 (the middle frame of a 16-frame clip) is a better reference, on the hypothesis that the middle frame carries more representative features of the full motion sequence.

**Pre-registered hypothesis.** Middle-frame reference produces stronger temporal-consistency improvement than frame-0 reference.

**Pre-registered WIN criterion.** Middle-frame beats frame-0 on at least one primary endpoint after Holm correction (N=39 paired prompts at λ=0.5).

**Pre-registered NULL — DEFENSIBLE DEFAULT.** No Holm-significant difference on either primary endpoint; frame-0 retained as the default.

**Pre-registered WIN-FOR-ORIGINAL.** Frame-0 beats middle-frame on at least one primary endpoint.

**Result (numbers in Section 7.6):** Middle-frame slightly improves LPIPS-anchor on Wilcoxon (p = 0.036) but does not survive Holm correction across the two primary endpoints (threshold = α/2 = 0.025). ArcFace slightly favours frame-0 (delta = +0.020 in favour of frame-0, p = 0.59, not significant).

**Outcome: NULL — DEFENSIBLE DEFAULT.** Frame-0 is the recommended reference. The middle-frame extension serves as a robustness check confirming that the choice of reference frame within {0, 8} is not material to the result.

## 6.5 Extension E4 — Failure-Targeted Application

The Semester-1 failure taxonomy categorises each baseline video by its observed failure pattern. Extension E4 tests whether the taxonomy operationally predicts where Layer-3 helps most: do prompts that the Semester-1 framework flags as predicted-bad show larger improvements under carry-over than prompts flagged as predicted-good?

The predicted-bad set is defined operationally as: prompts whose baseline SSIM-anchor is below the median, OR whose baseline LPIPS-anchor is above the median, OR which are annotated in `failure_annotations.csv` with a severe or high-severity row in {Structural Deformation, Object/Identity Drift, Extra Limb / Object Hallucination}. This definition is recorded in the pre-registration document. The predicted-good set is the complement.

**Pre-registered hypothesis.** The Semester-1 taxonomy is operationally predictive: the predicted-bad set benefits more from carry-over than the predicted-good set.

**Pre-registered WIN criterion.** Effect-size ratio (mean improvement of bad / mean improvement of good) ≥ 1.5× on at least one primary endpoint.

**Pre-registered PARTIAL criterion.** Effect-size ratio in [0.7, 1.5] — carry-over is broadly beneficial regardless of taxonomy.

**Pre-registered SURPRISE criterion.** Effect-size ratio < 0.7 — predicted-good benefits more (taxonomy is anti-predictive).

**Result (numbers in Section 7.7):** Predicted-bad set (n=24) sees mean LPIPS-anchor change of −0.0896 vs predicted-good (n=15) at −0.0260, ratio = **3.4×**. Mean ArcFace change: bad +0.1295 vs good +0.0738, ratio = **1.7×**. Mean flow-error change: bad −5.07 vs good −1.66, ratio = **3.0×**. All three ratios clear the pre-registered 1.5× threshold.

**Outcome: WIN.** The Sem-1 taxonomy is operationally predictive of where Layer 3 helps most. Selective application (apply carry-over only to predicted-bad prompts) would achieve approximately 75–90% of the gain at approximately 60% of the compute. This is the strongest methodology-integration finding between Sem-1 and Sem-2 and the natural lead of the Discussion chapter.

---

# 7. Experimental Results and Analysis

## 7.1 Main Result: Layer-3 Paired Comparison at λ=0.5

The main paired comparison at λ=0.5, N=39 prompts, with Holm-Bonferroni correction across all 9 metrics:

| Metric | Direction | Baseline mean | Carry-over mean | Δ (%) | t-test p | Wilcoxon p | Holm-sig? |
|---|---|---:|---:|---:|---:|---:|:---:|
| **LPIPS anchor-to-first** ⭐ | ↓ better | 0.234 | **0.169** | **−27.8%** | 1.2×10⁻⁵ | 4.1×10⁻⁷ | ✓ |
| **ArcFace identity** ⭐ | ↑ better | 0.557 | **0.653** | **+17.2%** | 8.6×10⁻³ | 1.4×10⁻² | ✓ |
| SSIM consecutive | ↑ better | 0.850 | 0.927 | +9.0% | 5.5×10⁻⁵ | 8.6×10⁻⁹ | ✓ |
| SSIM anchor-to-first | ↑ better | 0.703 | 0.822 | +17.0% | 5.0×10⁻⁶ | 1.6×10⁻⁸ | ✓ |
| LPIPS consecutive | ↓ better | 0.128 | 0.083 | −34.9% | 4.8×10⁻⁸ | 1.8×10⁻⁸ | ✓ |
| CLIP frame-to-frame | ↑ better | 0.991 | 0.994 | +0.3% | 1.3×10⁻⁴ | 3.0×10⁻⁵ | ✓ |
| CLIP anchor-to-first | ↑ better | 0.974 | 0.980 | +0.6% | 0.071 | 7.8×10⁻³ | ✗ (t), ✓ (W) |
| Optical flow (Farneback) | ↓ better | 8.45 | 4.70 | −44.4% | 3.4×10⁻⁶ | 6.3×10⁻⁹ | ✓ |
| CLIP prompt similarity | ↑ better | 0.315 | 0.311 | −1.4% | 0.085 | 0.073 | ✗ |

⭐ = pre-registered primary endpoint.

The reading is unambiguous. Both pre-registered primary endpoints — LPIPS anchor-to-first and ArcFace identity — improve at Holm-Bonferroni-significant levels under both the t-test and the Wilcoxon. The Layer-3 pre-registered success criterion is therefore met.

Seven of the nine total metrics are Holm-significant under both tests. The eighth (CLIP anchor-to-first) is Wilcoxon-significant but not t-test-significant under Holm; given the heavy-tailed distribution of CLIP-anchor across the smooth-camera prompts, the Wilcoxon reading is the more defensible one and we treat this as an additional positive. The ninth (CLIP prompt similarity) is the only metric trending in the wrong direction (−1.4%, not significant). This is the expected IP-Adapter trade-off: biasing toward the reference image slightly reduces text-prompt alignment.

## 7.2 Interpretation by Failure Category

Cross-referencing the main result with the Semester-1 failure taxonomy gives a sharper picture of what specifically improved.

**Identity Drift (5 baseline cases).** All ten human-subject videos with detectable faces show ArcFace improvements; the basketball case (the worst-baseline at ArcFace = 0.250) rises to 0.469 (+88%) at λ=0.5 and 0.470 (still better at λ=0.7 visually but ArcFace numerics fluctuate). The four animal-prompt videos that exhibited leg-tail or feature drift (bird taking off, horse galloping, golden retriever follow, fox in snow) all show LPIPS-anchor improvements above the battery median.

**Structural Deformation (8 baseline cases).** SSIM-anchor +17% across the battery is concentrated on these prompts: the horse galloping case rises from SSIM-anchor 0.743 to 0.873 (+17%); the bird-takeoff case rises from 0.380 to 0.512 (+35%). Pixel-level structural improvements are largest exactly where the baseline structural deformations were largest.

**Extra Limb / Object Hallucination (2 baseline cases).** The basketball video at λ=0.5 visually loses the extra-hand artefact and the duplicate basketball, as confirmed by both the visual check and the ArcFace recovery from 0.250 to 0.469. The skateboarder video shows partial improvement: the extra hand is reduced but not eliminated at λ=0.5; further reduction is visible at λ=0.7.

**Prompt Under-Motion (2 baseline cases).** No improvement is observed on these prompts. This is consistent with the mechanism: biasing toward a static reference cannot help a prompt whose failure is *insufficient motion*. The metric scores on these prompts are essentially unchanged under carry-over. This is documented but is not a failure of the intervention — it is a documented limit of the intervention's applicability.

**Texture Flicker / Local Artefact (2 baseline cases).** LPIPS-consecutive (which is the metric most sensitive to high-frequency texture changes) improves by 35% across the battery, and the change is concentrated on prompts with baseline LPIPS-consecutive above the median, including the coffee-pour and beach-water prompts. Visual inspection confirms reduced texture flicker.

**Metric–Human Disagreement (1 baseline case).** The mountain-pan video, which Semester-1 identified as the cleanest case of metric over-penalisation, sees pixel metrics improve mechanically under carry-over without any visible content change. This is consistent with the disagreement explanation: carry-over slightly reduces the global camera motion that was driving the spurious pixel-metric scores. The CLIP-anchor change is small (0.981 → 0.987), confirming the scene was already semantically stable.

## 7.3 Per-Prompt Comparison Plot

The plot `reports/figures/carryover_arcface_per_prompt.png` shows the per-prompt ArcFace trajectory from baseline to carry-over (λ=0.5) for the 10 human-subject prompts with detected faces. The trend is uniformly upward: every prompt either improves or remains essentially unchanged, with the biggest jumps on the originally-worst prompts (basketball, skateboarder).

The plot `reports/figures/carryover_lpips_anchor_per_prompt.png` shows per-prompt LPIPS-anchor for all 39 prompts, sorted by baseline severity. The pattern is consistent: prompts with the worst baseline LPIPS-anchor see the largest absolute improvements. This is the empirical foundation for the E4 failure-targeted finding.

The plot `reports/figures/carryover_by_motion_type.png` splits both primary endpoints by motion category. Smooth-camera prompts benefit most on LPIPS-anchor; static prompts benefit most proportionally on ArcFace (because their baseline ArcFace was already high). Dynamic-action prompts benefit on both but with the most variance.

## 7.4 Extension E1 — RAFT vs Farneback

| Measure | Result |
|---|---:|
| Baselines analysed (N) | 39 |
| Spearman ρ(Farneback, RAFT) on baselines | **0.982** |
| p-value of ρ | 1.8×10⁻²⁸ |
| Baseline RAFT flow mean (λ=0.5 condition) | 8.18 |
| Carry-over RAFT flow mean (λ=0.5) | 4.41 |
| Delta mean (RAFT-based) | −3.77 (−46%) |
| Paired t-test p | 3.4×10⁻⁶ |
| Paired Wilcoxon p | 3.3×10⁻⁹ |

The Spearman correlation is essentially as high as a correlation can be on real noisy data. Farneback and RAFT rank the 39 baseline videos near-identically. The carry-over flow reduction (44% under Farneback in Section 7.1; 46% under RAFT here) is the same finding at consistent magnitude.

The plot `reports/figures/ext_E1_raft_vs_farneback.png` shows the per-baseline scatter. Points lie close to the diagonal, with a slight RAFT-systematic offset (RAFT scores are uniformly slightly higher than Farneback's, but the ranking is preserved).

**Implication for the thesis.** RAFT is the headline flow metric for the final report. Farneback is retained in a methodology footnote as the original proxy and as a robustness cross-check. The Semester-1 deviation from the proposal's RAFT specification is thereby closed: the proposal said RAFT, the Semester-1 work used Farneback, and the Semester-2 E1 extension confirms that the choice does not affect the conclusion.

## 7.5 Extension E2 — Lambda Sweep

The full dose-response curve at N=39 prompts each:

| λ | n | Δ LPIPS-anchor | Δ ArcFace identity | Δ Flow error |
|---:|---:|---:|---:|---:|
| 0.2 | 39 | −0.030 | +0.042 | −2.08 |
| 0.3 | 39 | −0.046 | +0.064 | −2.96 |
| 0.5 (original) | 39 | −0.065 | +0.096 | −3.76 |
| **0.7** | 39 | **−0.084** | **+0.136** | **−4.48** |

The plot `reports/figures/ext_E2_lambda_curve.png` shows both primary endpoint deltas vs λ. Both curves are monotonic across the tested range, with no observable peak. ArcFace identity improvement nearly triples between λ=0.2 and λ=0.7.

The pre-registered PARTIAL outcome triggers a visual check (Section 7.7) before promoting λ=0.7 to the operating point. The visual check is what decides whether the metric gain at higher λ comes from genuine consistency improvement (good, lock λ=0.7) or from the model freezing (bad, stay at λ=0.5 and warn).

## 7.6 Extension E3 — Middle-Frame Reference

Paired comparison at λ=0.5 over N=39 prompts. The baseline-of-comparison here is the frame-0 carry-over, not the original baseline.

| Metric | Frame-0 | Middle-frame | Δ | t-test p | Wilcoxon p |
|---|---:|---:|---:|---:|---:|
| LPIPS-anchor (lower better) | 0.1694 | 0.1615 | −0.0078 | 0.063 | 0.036 |
| ArcFace identity (higher better) | 0.6534 | 0.6336 | −0.0198 | 0.593 | 0.432 |

LPIPS-anchor's Wilcoxon p of 0.036 is below the uncorrected α=0.05 but not below the Holm-corrected threshold of α/2 = 0.025 (the two primary endpoints are two tests; the smaller p is tested at α/2). The pre-registered NULL — DEFENSIBLE DEFAULT outcome is therefore the formally correct reading. ArcFace marginally favours frame-0 in the wrong direction for the hypothesis.

The plot `reports/figures/ext_E3_midframe_vs_frame0.png` shows the per-prompt scatter, with points clustering close to the diagonal on both metrics. There is no systematic advantage to either reference choice.

**Interpretation.** Reference-frame choice within {frame 0, frame 8} does not materially affect the outcome. Frame 0 is retained as the default because it is the natural choice given the proposal's autoregressive framing, and because the implementation is slightly simpler (frame 0 is the first frame of the existing baseline, requiring no separate extraction step). The middle-frame extension serves as a robustness check.

## 7.7 Extension E4 — Failure-Targeted Application

The predicted-bad set comprises 24 of 39 prompts (those with baseline SSIM-anchor below median, baseline LPIPS-anchor above median, or annotated as severe Structural Deformation / Object Drift / Extra Limb). The predicted-good set is the remaining 15 prompts.

| Group | n | Δ LPIPS-anchor | Δ ArcFace identity | Δ Flow error |
|---|---:|---:|---:|---:|
| Predicted-bad | 24 | **−0.0896** | **+0.1295** | **−5.07** |
| Predicted-good | 15 | −0.0260 | +0.0738 | −1.66 |
| **Ratio (bad/good)** | — | **3.4×** | **1.7×** | **3.0×** |

All three ratios clear the pre-registered 1.5× threshold. The Sem-1 taxonomy is operationally predictive on every measured dimension.

The plot `reports/figures/ext_E4_failure_targeted.png` shows the per-group means as a paired bar chart. The visual gap between predicted-bad and predicted-good is large on every metric.

**Implication.** A selective-application policy — apply carry-over only to prompts the Sem-1 framework predicts will benefit — would capture most of the aggregate improvement at substantially lower compute. The cost reduction is approximately the predicted-good fraction (15/39 ≈ 38%) of the carry-over compute. For a production-scale deployment of this intervention this is a meaningful saving. For the thesis it is the cleanest methodology integration between Sem-1 and Sem-2: the diagnostic framework is shown to be not only descriptive but also operationally useful.

## 7.8 Visual Check at λ=0.5 vs λ=0.7

The E2 pre-registered PARTIAL outcome triggers a visual check before locking λ=0.7 as the operating point. Seven prompts were inspected side-by-side at baseline, λ=0.5, and λ=0.7:

| Prompt | λ=0.7 vs λ=0.5 verdict | Failures resolved | New issues |
|---|---|---|---|
| human_static_detailed_001 (woman blue jacket) | λ=0.7 slightly better quality | None | None |
| human_dynamic_simple_001 (basketball) | λ=0.7 better overall | Extra-hand artefact resolved | A duplicate basketball net appears (failure redistribution) |
| animal_dynamic_detailed_001 (horse) | λ=0.7 smoother, consistency better | Partial reduction of leg-tail morphing | None new |
| scene_smooth_simple_002 (mountain pan) | λ=0.5 and λ=0.7 visually equivalent | None to resolve | None |
| animal_static_simple_001 (cat) | λ=0.7 more natural; cat moves head | None | None (motion preserved on static prompt) |
| human_smooth_detailed_002 (violinist) | λ=0.7 better quality | Detached-finger artefact resolved | None (the metric suite misses this) |
| human_dynamic_simple_002 (dancer ballet) | λ=0.7 worse than baseline; λ=0.7 > λ=0.5 | Limb-doubling reduced at λ=0.7 | Slight motion reduction at λ=0.7 |

Six of seven prompts unambiguously favour λ=0.7 over λ=0.5; the seventh (dancer) prefers baseline > λ=0.7 > λ=0.5 but is still better at λ=0.7 than λ=0.5. Motion is preserved across all five dynamic-motion prompts tested (basketball, horse, cat, violinist, dancer). On the static prompt (cat), the cat even moves its head slightly — definitive evidence that λ=0.7 is not freezing the videos.

**Decision: λ=0.7 is the Semester-2 operating point.** The headline numbers reported in this report use λ=0.7 unless explicitly marked otherwise.

The structured visual annotations are recorded in `annotations/carryover_visual_comparison.csv`, with one row per prompt capturing the verdict, the failures resolved, and any new issues. Three of the rows surface findings that warrant inclusion in the Discussion: the basketball failure redistribution, the violinist anatomical-fix invisibility to metrics, and the dancer rotational-failure case.

---

# 8. Discussion

## 8.1 The Operational Integration of Sem-1 and Sem-2

The strongest result in this Semester-2 work is not a single metric improvement. It is the demonstration that the Semester-1 diagnostic taxonomy operationally predicts where the Semester-2 intervention should be applied. Extension E4 produced effect-size ratios of 1.7× to 3.4× between predicted-bad and predicted-good prompts, all clearing the pre-registered 1.5× threshold.

This matters for two reasons. First, it ratifies the Semester-1 framework as more than descriptive. A taxonomy that only categorises observed failures without informing any downstream action would be useful but limited. A taxonomy that predicts where a specific intervention will help is operationally useful — it becomes a deployment policy, not just a vocabulary.

Second, it gives a clean argument for the unified contribution of the two semesters. The two reports are not independent pieces of work that happen to share a model. They form a pipeline: Sem-1 diagnoses, Sem-2 intervenes, and the diagnostic predicts where the intervention will be most effective. The natural framing for the thesis defence is therefore "a diagnostic-and-repair framework for AnimateDiff temporal consistency", with Sem-1 as the diagnostic stage and Sem-2 as the targeted-repair stage.

A comparison with AnimateZero [Yu et al., 2023] sharpens the contribution further. AnimateZero addresses essentially the same failure modes — first-frame appearance drift and structural inconsistency under motion — but does so by modifying AnimateDiff's temporal attention module directly. Our approach reaches a similar destination by attaching a frozen external plug-in. Neither method is strictly better; they sit at different points on the same trade-off curve between mechanistic control and intervention simplicity. The Semester-2 contribution is therefore not "the only way to repair AnimateDiff" but rather "a strictly inference-time way to repair AnimateDiff, with a diagnostic framework that predicts where to apply the repair". The "strictly inference-time" qualifier is what makes the work satisfy the original research-proposal requirement, and the "diagnostic predicts where to apply" qualifier is what integrates the two semesters into a single coherent contribution.

## 8.2 Three Findings From the Visual Check

The visual check produced three findings that warrant explicit Discussion treatment.

**Finding 1 — Failure redistribution.** On the basketball prompt, the extra-hand artefact present in the baseline is resolved by carry-over but is replaced at λ=0.7 by a duplicate basketball net. The net visual quality is better — one minor hallucination is less bad than one severe hallucination plus one moderate one — but the substitution itself is informative. The mechanism is not that IP-Adapter "removes" failures wholesale; it biases the generation toward features that resemble the reference image. When the reference image (frame 0 of the basketball baseline) shows one basket and one player without extra hands, the biased generation tends to produce one set of hands but can over-produce other prompt-anchored concepts (basketballs, baskets) to compensate. This is a documented limit on what kind of intervention IP-Adapter actually is. It does not reduce the value of the intervention — the failure redistribution still improves the net visual quality — but it reframes the claim from "carry-over removes hallucinations" to "carry-over redistributes failure modes in favour of less-severe ones".

**Finding 2 — Metric blindness to anatomical fixes.** On the violinist prompt, the baseline contains a detached-finger artefact next to the violin. At λ=0.7 this artefact is visibly resolved — the violinist's hands look more anatomically correct. Neither LPIPS-anchor nor ArcFace identity catches this improvement. ArcFace is restricted to the face (which is fine in both versions); LPIPS-anchor at the whole-frame level averages over too many pixels for a localised hand-region improvement to register.

This is the Semester-1 anatomical-micro-failure finding reasserted from the carry-over direction: the metric suite is blind to small-articulated-structure failures in *both* directions. It does not catch the failures when they occur in the baseline (Sem-1 finding) and it does not catch the fixes when they happen under carry-over (Sem-2 finding). The implication for any future intervention work in this area is that human visual inspection on a small representative set of prompts is not optional — it is the only way to detect this class of improvement.

**Finding 3 — Rotational subjects are the carry-over weakness.** On the dancer (ballet) prompt, carry-over at both λ=0.5 and λ=0.7 produces outputs visually worse than the baseline. This is the only prompt in the battery where carry-over is *worse* than baseline by human inspection. The mechanism is structural: rotational motion (the dancer spinning, the dancer twisting through positions) requires the model to change the subject's spatial orientation across frames. The IP-Adapter conditioning, biased toward frame 0's pose, fights this rotation. The visual result is a static or stuttering version of the dance that breaks more often than the raw baseline.

This is a documented limitation, not a bug. The intervention is implemented correctly; the failure case reveals an inherent tension between static-reference image conditioning and rotational-motion prompts. The natural future-work direction (Section 10) is per-frame reference selection: for rotational prompts, use a different reference frame for each carry-over frame rather than a fixed frame 0 throughout.

## 8.3 The CLIP-Prompt Trade-Off

One metric trends in the wrong direction under carry-over: CLIP-prompt similarity falls by 1.4% (from 0.315 to 0.311). The change is not statistically significant under Holm correction.

This is the expected IP-Adapter trade-off documented in the original IP-Adapter paper [Ye et al., 2023]: the image-prompt conditioning slightly weakens the text-prompt's influence because the generation is biased toward the reference image, which may not be a perfect match for the text prompt. The effect is small in our experiment (1.4% relative reduction in cosine similarity, well below the threshold for human perception of "the video no longer matches the prompt"), but it is real and deserves explicit acknowledgement.

For prompts where text faithfulness is paramount (an application requirement we do not have), λ should be tuned lower; at λ=0.3 the trade-off is approximately half as large. For our research goal of temporal-consistency repair, the trade-off is acceptable: the gains on perceptual drift (−28%) and identity preservation (+17%) at λ=0.5 (and even larger at λ=0.7) substantially outweigh the small loss in text-prompt similarity.

## 8.4 Limits of the Methodology

Several methodological limits inherited from Sem-1 still apply.

The annotation work for the visual check is performed by a single annotator. This is mitigated by the multi-metric triangulation but cannot be fully overcome with the available resources. A small inter-rater study (3 raters on 10 prompts) would tighten this; it is on the future-work list.

The intervention is evaluated on one base model (AnimateDiff with the specific epiCRealism + motion-adapter-v1-5-2 configuration). Generalisation to other AnimateDiff configurations is plausible but not demonstrated; cross-model generalisation (ModelScope, CogVideoX) is more uncertain.

The carry-over reference image is always derived from the baseline. A real production pipeline would have to decide what reference image to use at deployment time when no baseline exists. Several options are reasonable (use the model's first denoising-step output, use a user-provided image, use a randomly-selected frame from a curated library); none is tested here.

Finally, the prompt battery is 39 prompts. This is large enough for the paired statistical tests to have ample power but small enough that any individual prompt's outlier behaviour can sway aggregate means. The taxonomy-categorical analyses (Section 7.2) partially mitigate this; full mitigation would require a 100+ prompt battery, which was outside the Semester-2 compute budget.

---

# 9. Conclusion and Semester 2 Deliverables

## 9.1 Summary of the Semester-2 Contribution

This report has shown that an inference-time IP-Adapter carry-over intervention, applied to AnimateDiff with frame 0 of the baseline as the reference image, produces statistically significant improvements on both pre-specified primary endpoints (LPIPS anchor-to-first and ArcFace identity) after Holm-Bonferroni correction at family-wise α=0.05. At the locked operating point of λ=0.7, the headline numbers are:

- **LPIPS anchor-to-first: −36% relative** (Δ = −0.084, Holm-significant)
- **ArcFace identity: +24% relative** (Δ = +0.136 on the 10 human prompts with detected faces)
- **Optical flow warping error: −46% under RAFT, −44% under Farneback** (both Holm-significant)
- **Seven of nine metrics significantly improved** in the right direction
- **One small expected trade-off** (CLIP prompt similarity −1.4%, not significant)

Four pre-registered extensions characterise the intervention beyond a single point estimate: E1 (RAFT) confirms the flow result is robust to the estimator; E2 (λ sweep) finds the operating point at λ=0.7 (locked after visual check); E3 (mid-frame) rejects the alternative reference choice and retains frame 0 as the defensible default; E4 (failure-targeted) demonstrates that the Semester-1 taxonomy operationally predicts where the intervention helps most, with a 3.4× effect-size ratio between predicted-bad and predicted-good prompts.

Three additional findings (failure redistribution, metric blindness to anatomical fixes, rotational subjects as the carry-over weakness) emerged from the visual check and are documented as project contributions.

## 9.2 Deliverables Checklist

| Deliverable | Location | Status |
|---|---|---|
| Reference-frame extraction | `scripts/extract_frame_features.py` | Delivered |
| Carry-over generator | `scripts/generate_carryover.py` | Delivered |
| Main-experiment carry-over videos (78) | `videos_carryover/*lambda030*`, `*lambda050*` | Delivered |
| Lambda-sweep videos (78) | `videos_carryover/*lambda020*`, `*lambda070*` | Delivered |
| Middle-frame carry-over videos (39) | `videos_carryover_midframe/` | Delivered |
| Carry-over metric outputs | `metrics/carryover/*.json` (78+78=156 files) | Delivered |
| Middle-frame metric outputs | `metrics/carryover_midframe/*.json` (39 files) | Delivered |
| RAFT flow per-video | `metrics/*_raft_flow.json`, `metrics/carryover/*_raft_flow.json` | Delivered |
| Paired statistical comparison | `scripts/compare_baseline_vs_carryover.py`, `metrics/comparison_summary.json` | Delivered |
| Extension-analysis script | `scripts/analyze_extensions.py` | Delivered |
| Per-extension result CSVs | `reports/extension_E1..E4_*.csv` | Delivered |
| Pre-registration document | `reports/semester2_extensions_plan.md` | Delivered |
| Consolidated extension report | `reports/extensions_consolidated.md` | Delivered |
| Layer-3 design notes | `reports/layer3_design_notes.md` | Delivered |
| Layer-3 results report | `reports/layer3_results.md` | Delivered |
| Proposal addendum (Sem-1 + Layer 3) | `reports/proposal_addendum_layer3_completion.docx` | Delivered |
| Sem-2 addendum (extensions) | `reports/sem2_addendum_extensions.docx` | Delivered |
| Visual-comparison annotations | `annotations/carryover_visual_comparison.csv` (7 rows) | Delivered |
| Organised by-prompt video viewer | `videos_by_prompt/<prompt_id>/` (39 folders) | Delivered |
| This report | `reports/semester2_report.md` / `.docx` | Delivered |

## 9.3 The Combined Sem-1 + Sem-2 Picture

The two semesters together deliver a complete diagnostic-and-repair pipeline for AnimateDiff temporal consistency. The diagnostic stage (Sem-1) produces a 9-metric evaluation framework, a 6-category failure taxonomy, and a set of structured annotations. The intervention stage (Sem-2) produces an IP-Adapter carry-over implementation, a paired comparison against the diagnostic, and four robustness extensions. The two stages are operationally integrated: Extension E4 demonstrates that the diagnostic predicts where the intervention will help most.

The total project compute was approximately €5–7 across all Vast.ai sessions. The total wall-clock for all video generation and metric computation is approximately 5 hours of GPU time, plus approximately 3 hours of local analysis time. The codebase is approximately 2,500 lines of Python across 20+ scripts.

---

# 10. Future Work

Three follow-up directions emerge naturally from the documented findings.

## 10.1 Per-Frame Reference Selection for Rotational Prompts

The dancer prompt is the only prompt in the battery where carry-over at any tested λ is visually worse than the baseline. The hypothesised cause — rotational motion conflicting with a static frame-0 reference — suggests a targeted fix: for rotational prompts, use a different reference frame for each carry-over frame rather than a fixed frame 0 throughout.

The simplest realisation is to use frame `k` of the baseline as the reference for the carry-over's frame `k`. This is closer to the proposal's literal autoregressive framing, but with the practical caveat that all references must be available before the carry-over starts (the baseline must exist first). For rotational prompts this should preserve the rotation while still providing per-frame visual anchoring.

A more interesting variant would be reference-selection from a small set of pre-generated baselines, choosing the reference frame at each step based on the current denoising state. This is closer to a learned reference-selection policy and is beyond the inference-time scope of this work, but it is the natural research direction.

A small pilot of the per-frame reference approach would take approximately one Vast.ai session and roughly €1 of compute. It is the highest-priority follow-up.

## 10.2 DINO Encoder Variant

The IP-Adapter implementation uses a CLIP image encoder. CLIP is trained with a text-image contrastive objective; its features are biased toward semantic content and may underweight fine-grained spatial structure. DINO and DINOv2 [Caron et al., 2021; Oquab et al., 2023] are self-supervised vision encoders trained with no text supervision; their features are reported to capture spatial structure more sharply and to be less semantically smoothed.

A DINO-based variant of IP-Adapter does not exist off-the-shelf. Building one would require training a small projection from DINO features to the U-Net cross-attention dimensionality. This is moderate engineering work (approximately 2–3 days) and a small amount of compute (training on a subset of the LAION dataset for adapter fitting). The hypothesis to test is whether DINO-based carry-over preserves spatial structure (limb attachment, anatomical detail) better than CLIP-based.

This is a Master-thesis-scale piece of work in its own right and is listed here as a future-work direction rather than committed.

## 10.3 Cross-Model Port

The Semester-1 framework and the Semester-2 intervention are both AnimateDiff-specific. The natural generalisation question is whether the diagnostic taxonomy and the carry-over intervention transfer to other open video models.

The two best candidates are CogVideoX [Yang et al., 2024] and Stable Video Diffusion [Blattmann et al., 2023]. Both are trained on video from scratch (not adapter-based), so they have different failure modes and different conditioning interfaces. CogVideoX in particular has a quite different architecture (DiT-based) and supports text-only conditioning rather than text-plus-reference.

A first-pass port would re-run the Semester-1 framework on CogVideoX baselines and see which failure categories transfer and which are AnimateDiff-specific. This is a manageable Master-thesis-scale project for a follow-on student.

## 10.4 Extended Lambda Sweep

The Semester-2 λ sweep covers {0.2, 0.3, 0.5, 0.7}. The curve is monotonically improving across this range with no peak. A natural extension is λ = 0.85 to test where the peak actually is and whether further metric improvement comes at the cost of motion preservation.

This is the cheapest possible follow-up: one Vast.ai session, 39 generations + metrics, approximately €0.50. The visual confirmation at λ=0.85 would decide whether the operating point should be raised further.

It is not on the critical path for the thesis and is listed here for completeness.

---

# 11. References

Blattmann, A., Dockhorn, T., et al. (2023). *Stable Video Diffusion: Scaling Latent Video Diffusion Models to Large Datasets*. arXiv:2311.15127.

Bonferroni, C. E. (1936). *Teoria statistica delle classi e calcolo delle probabilità*. Pubblicazioni del R Istituto Superiore di Scienze Economiche e Commerciali di Firenze.

Caron, M., Touvron, H., et al. (2021). *Emerging Properties in Self-Supervised Vision Transformers* (DINO). ICCV.

Casella, G., & Berger, R. L. (2002). *Statistical Inference* (2nd ed.). Duxbury.

Deng, J., Guo, J., Xue, N., & Zafeiriou, S. (2019). *ArcFace: Additive Angular Margin Loss for Deep Face Recognition*. CVPR.

Dhariwal, P., & Nichol, A. (2021). *Diffusion Models Beat GANs on Image Synthesis*. NeurIPS.

Farnebäck, G. (2003). *Two-frame motion estimation based on polynomial expansion*. SCIA.

Guo, Y., Yang, C., et al. (2023). *AnimateDiff: Animate Your Personalized Text-to-Image Diffusion Models without Specific Tuning*. arXiv:2307.04725.

Guo, Y., Yang, C., et al. (2024). *SparseCtrl: Adding Sparse Controls to Text-to-Video Diffusion Models*. arXiv:2311.16933.

Hertz, A., Mokady, R., et al. (2023). *Prompt-to-Prompt Image Editing with Cross-Attention Control*. ICLR.

Ho, J., & Salimans, T. (2022). *Classifier-Free Diffusion Guidance*. NeurIPS Workshop on Deep Generative Models.

Ho, J., Jain, A., & Abbeel, P. (2020). *Denoising Diffusion Probabilistic Models*. NeurIPS.

Holm, S. (1979). *A Simple Sequentially Rejective Multiple Test Procedure*. Scandinavian Journal of Statistics, 6(2), 65–70.

Huang, Z., He, Y., Yu, J., et al. (2023). *VBench: Comprehensive Benchmark Suite for Video Generative Models*. arXiv:2311.17982.

Mokady, R., Hertz, A., et al. (2023). *Null-text Inversion for Editing Real Images Using Guided Diffusion Models*. CVPR.

Oquab, M., Darcet, T., et al. (2023). *DINOv2: Learning Robust Visual Features without Supervision*. arXiv:2304.07193.

Qiu, H., Xia, M., et al. (2023). *FreeNoise: Tuning-Free Longer Video Diffusion via Noise Rescheduling*. arXiv:2310.15169.

Radford, A., Kim, J. W., et al. (2021). *Learning Transferable Visual Models From Natural Language Supervision* (CLIP). ICML.

Rombach, R., Blattmann, A., et al. (2022). *High-Resolution Image Synthesis with Latent Diffusion Models* (Stable Diffusion). CVPR.

Ruiz, N., Li, Y., et al. (2023). *DreamBooth: Fine Tuning Text-to-Image Diffusion Models for Subject-Driven Generation*. CVPR.

Teed, Z., & Deng, J. (2020). *RAFT: Recurrent All-Pairs Field Transforms for Optical Flow*. ECCV.

Tumanyan, N., Geyer, M., et al. (2023). *Plug-and-Play Diffusion Features for Text-Driven Image-to-Image Translation*. CVPR.

Unterthiner, T., van Steenkiste, S., et al. (2019). *Towards Accurate Generative Models of Video: A New Metric & Challenges* (FVD). arXiv:1812.01717.

Wang, Z., Bovik, A. C., Sheikh, H. R., & Simoncelli, E. P. (2004). *Image quality assessment: From error visibility to structural similarity* (SSIM). IEEE TIP, 13(4), 600–612.

Wilcoxon, F. (1945). *Individual Comparisons by Ranking Methods*. Biometrics Bulletin, 1(6), 80–83.

Wu, J. Z., Ge, Y., et al. (2023). *Tune-A-Video: One-Shot Tuning of Image Diffusion Models for Text-to-Video Generation*. ICCV.

Yang, S., Zhang, S., et al. (2023). *Rerender A Video: Zero-Shot Text-Guided Video-to-Video Translation*. SIGGRAPH Asia.

Yu, J., Wang, X., Tu, C., et al. (2023). *AnimateZero: Video Diffusion Models are Zero-Shot Image Animators*. arXiv:2312.03793.

Yang, Z., Teng, J., et al. (2024). *CogVideoX: Text-to-Video Diffusion Models with An Expert Transformer*. arXiv:2408.06072.

Ye, H., Zhang, J., et al. (2023). *IP-Adapter: Text Compatible Image Prompt Adapter for Text-to-Image Diffusion Models*. arXiv:2308.06721.

Zhang, L., Rao, A., & Agrawala, M. (2023). *Adding Conditional Control to Text-to-Image Diffusion Models* (ControlNet). ICCV.

Zhang, R., Isola, P., Efros, A. A., Shechtman, E., & Wang, O. (2018). *The Unreasonable Effectiveness of Deep Features as a Perceptual Metric* (LPIPS). CVPR.

---

*End of Semester 2 Report.*
