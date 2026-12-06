# Layer 3 Design Notes — Frame Embedding Carry-Over

Date: 2026-06-01

## The gap between the proposal and AnimateDiff's actual architecture

The proposal (§3 Layer 3) describes the intervention as:

> "DINO or CLIP features extracted from frame t are injected as an additional conditioning signal when generating frame t+1."

This phrasing assumes an **autoregressive** generator that produces one frame at a time. **AnimateDiff does not work this way.** AnimateDiff generates all 16 frames in parallel via a single U-Net forward pass on a 5D `(batch, channels, frames, height, width)` tensor; the temporal coherence comes from a 1-D temporal attention module inserted between the existing 2-D spatial attention blocks. There is no point in the generation loop where frame `t` exists but frame `t+1` does not.

This means the proposal's framing has to be translated to a practical equivalent that preserves the **intent** (use an image feature from one frame to constrain other frames) without requiring an architecture change AnimateDiff doesn't support.

## Three candidate strategies (with the choice and the reasoning)

### A. Image-prompt conditioning via IP-Adapter ✅ CHOSEN

**Mechanism:** use `diffusers`' built-in IP-Adapter support. An IP-Adapter is a small additional cross-attention module that lets an image embedding (CLIP-ViT-H, by default) be passed into every cross-attention layer of the U-Net, alongside the text embedding. The image feature acts as a "soft prompt" — it biases every frame of the generation toward the reference image's appearance without forcing a pixel copy.

**Carry-over semantics:** rather than "frame t → frame t+1", carry-over becomes "frame 0 of the baseline → all 16 frames of the carry-over". The first frame of the baseline video is the reference; the carry-over generation is re-conditioned on that reference at every frame. The base-model weights and the motion adapter stay frozen.

**Why this matches the proposal's intent:** the proposal's underlying goal was "introduce a soft temporal memory without retraining". IP-Adapter is exactly that — a soft, additive memory of one image's features, applied to every frame. It is the only off-the-shelf mechanism in `diffusers` that achieves this for AnimateDiff today.

**Pros:**
- ~100 lines of code (no UNet hacking).
- Native `diffusers` support: `pipe.load_ip_adapter()` + `pipe.set_ip_adapter_scale(λ)`.
- The `λ` scale parameter directly maps to the proposal's notion of carry-over strength.
- Identity-preservation is exactly what IP-Adapter was designed for — the mechanism aligns with the primary failure mode we target.

**Cons:**
- The reference frame is fixed (frame 0 of baseline), not running (frame t). Long-term drift mid-video is still possible, just from a longer reference baseline.
- Uses CLIP image features, not DINO. DINO support would require a custom adapter (out of scope).

### B. Two-pass autoregressive carry-over ❌ NOT CHOSEN

**Mechanism:** generate clip 1 (16 frames) → take last frame → use as IP-Adapter reference for clip 2 (next 16 frames) → stitch.

**Why rejected:** this produces *longer* videos (32+ frames) but doesn't improve any single 16-frame clip. The proposal's success criterion is measured on 16-frame clips. Wrong target.

### C. Direct modification of the motion module ❌ NOT CHOSEN

**Mechanism:** hook into the temporal-attention layers of the AnimateDiff motion adapter to bias frame `t+1`'s attention toward frame `t`'s features.

**Why rejected:** requires reading and modifying AnimateDiff's motion-module source. Several hundred lines of unfamiliar deep-learning code. Risk of breaking the generation entirely. Wrong risk/reward ratio for a 4-month MSc with a working alternative (A) available.

## Concrete experiment

For each of the 39 baseline videos already generated:

1. Extract frame 0 as a JPEG/PNG reference image.
2. Re-run AnimateDiff with the **same seed**, **same prompt**, **same all other settings**, plus IP-Adapter loaded and conditioned on the reference image.
3. Run two `λ` values: **0.3** (gentle carry-over) and **0.5** (strong carry-over).

That's 39 × 2 = 78 carry-over videos. With cached models, expected GPU time: ~20-25 min on a 3090 (carry-over is barely slower than baseline because IP-Adapter is a small additional module).

## Pilot first — 3 prompts × 2 λ = 6 videos

Before the full 78-video ablation, run a pilot to confirm:

1. The IP-Adapter actually changes the output (not silently inactive).
2. The carry-over outputs look plausible (no degradation).
3. At least one λ value shows visible identity preservation in a known-bad case.

**Pilot prompts:**
- `human_static_detailed_001` (woman, blue jacket): the *good* anchor case. Carry-over should not break it.
- `human_dynamic_simple_001` (basketball, third hand): worst ArcFace case. Carry-over targets this directly.
- `animal_dynamic_detailed_001` (horse galloping): leg→tail morphing case. Tests whether carry-over helps structural deformation.

If the pilot looks promising → run the full 78 videos. If it looks dead or worse → adjust λ or fall back to strategy (C).

## Success criterion (with today's updates)

Primary endpoints (pre-specified):
- `lpips_anchor_to_first` — must DECREASE
- `arcface_identity_anchor_to_first` — must INCREASE

Secondary endpoints: the other 7 metrics.

Test: paired t-test + paired Wilcoxon, family-wise α=0.05 controlled via Holm-Bonferroni across all 9 metrics. Implementation already in `scripts/compare_baseline_vs_carryover.py`.

**Report split by motion category** (static vs smooth_camera vs dynamic_action) — the violinist finding showed that smooth_camera prompts confound ArcFace and LPIPS, so success on those prompts must be interpreted cautiously.

## Confounders to watch for

1. **The reference frame itself may contain a failure.** If `animal_dynamic_detailed_001` frame 0 already has the leg→tail issue, carry-over will faithfully reproduce it. Possible fix: use a manually-selected "clean" reference frame for the most broken cases.
2. **Over-constraining → static output.** High λ may freeze the video. Watch for an increase in `flow_error_proxy` going DOWN past baseline (less motion is bad here).
3. **CLIP image features may bleed prompt content.** IP-Adapter uses CLIP, which is text-aligned; the image feature may indirectly leak prompt-like semantics. Probably not a problem at λ ≤ 0.5.

## What's out of scope for Layer 3

- DINO injection (custom adapter required).
- Running-reference carry-over (frame t → frame t+1 across the same clip; would need C).
- Comparison against other temporal-consistency methods (FreeNoise, SparseCtrl). Mention in related work but do not implement.
- Hyperparameter sweep over λ beyond {0.3, 0.5}; if needed, add 0.7 after pilot.
