# Failure Mode Taxonomy

Use this document while watching generated videos. Updated after the improved-metrics run (2026-06-01) — each category now lists which automatic metric tends to flag it.

## 1. Structural Deformation

Objects, faces, limbs, or scene geometry change shape in a non-physical way.

Examples: dog legs morph or disappear; horse head misplaced; skateboarder limbs morph.

- **Auto signal:** low SSIM-anchor + high LPIPS-anchor; low ArcFace identity score (for humans).
- **Possible cause:** temporal motion modeling too weak to preserve geometry.

### 1a. Anatomical Micro-Failure *(recurring sub-pattern, observed 2026-06-01)*

Small articulated structures fail systematically: fingers, beaks, paws, instrument keys. Observed in:
- `human_static_detailed_002` — old man's right hand missing the little finger
- `human_smooth_detailed_002` — violinist's fingers morphing, violin keys morphing
- `animal_static_detailed_002` — white bird's beak changes shape

**Pixel-level metrics (SSIM, LPIPS, flow) do NOT catch these** because the affected region is spatially small relative to the whole frame. ArcFace doesn't catch them either when they don't change the face. This is a documented blind spot of the current metric suite and a candidate for a future thesis "limitations and future work" point.

## 2. Object / Identity Drift

Subject identity or a key feature gradually changes — beak morphs, tail appears/disappears, face shifts.

Examples: white bird beak changes shape; horse tail absent at start, present at end; female face changes across frames.

- **Auto signal:** low ArcFace identity for human faces; otherwise visible only in low CLIP frame-to-frame in narrow regions.
- **Possible cause:** model does not preserve stable subject features across frames.

### 2a. Leg ↔ Tail Confusion *(recurring sub-pattern, observed 2026-06-01)*

Specifically: animal back legs morph into or merge with the tail. Observed in BOTH bird (`animal_dynamic_simple_002`) and horse (`animal_dynamic_detailed_001`) prompts. Indicates the model lacks a stable concept of leg-vs-tail attachment.

### 2b. Material / Fluid Drift *(new sub-pattern, observed 2026-06-01)*

Texture identity not preserved during fluid generation. Observed in `scene_dynamic_detailed_002` where dark coffee transforms into a clear water-like liquid mid-pour while the source cup still shows coffee. Distinct from geometric morphing — this is a material/colour identity failure.

## 3. Extra Limb / Object Hallucination

An extra body part or duplicate object appears and disappears without prompt motivation.

Examples: basketball player gains a third hand; extra basketball appears near basket.

- **Auto signal:** ArcFace identity drops sharply + ArcFace detection sometimes fails on artifact frames; pixel metrics (SSIM/LPIPS) may NOT flag it because the artifact is spatially small.
- **Possible cause:** unstable cross-attention to repeated prompt concepts; weak structural constraint.

## 4. Prompt Under-Motion

Model generates a near-static output despite a motion prompt — appears stable to pixel metrics but fails the task.

Examples: "speaking + slow zoom" prompt produces mostly still face with no motion.

- **Auto signal:** very high SSIM consecutive + very low flow error + ArcFace detection often fails on the static blurry face; metrics look "good" but the task fails.
- **Possible cause:** model defaults to motion-free generation when prompt is ambiguous; teeth/eye region quality collapses without motion.

## 5. Texture Flicker / Local Artifact

Surface details oscillate or a small isolated region shows shimmering or unphysical patterns while the rest of the scene is stable.

Examples: small circular water artefacts appear in coastal beach scene.

- **Auto signal:** high LPIPS-consecutive while SSIM stays high (local change vs global structure).
- **Possible cause:** high-frequency visual details regenerated inconsistently.

## 6. Metric–Human Disagreement *(methodology finding, not a model failure)*

Pixel/flow metrics over-penalize global camera motion or under-penalize spatially-small severe artifacts. Three observed sub-types:

### 6a. Global-motion over-penalisation
Pixel metrics confuse smooth camera motion with content drift.
- `scene_smooth_simple_002` (mountain pan): worst SSIM-anchor and flow error, but CLIP-anchor 0.981 confirms semantic stability and human inspection finds no failure.

### 6b. Small-artifact under-penalisation
SSIM/LPIPS smooth over spatially-small severe failures.
- `human_dynamic_simple_001` (basketball, extra hand): SSIM/LPIPS stable, but ArcFace 0.250 + 10/16 frames with no face detection caught it.

### 6c. Zoom / lighting inflation of ArcFace and LPIPS *(new, observed 2026-06-01)*
ArcFace and LPIPS cannot distinguish "identity changed" from "same identity under different zoom or lighting". Smooth camera zoom inflates both scores even when the subject is genuinely stable.
- `human_smooth_detailed_002` (violinist zoom-in): ArcFace 0.466, LPIPS-anchor 0.436 — both flag this video, but human inspection finds the face and body to be consistent throughout. The real failures are in the violin and fingers, which neither metric is sensitive to.

- **Auto signal pattern:** SSIM/flow disagree with CLIP-anchor (6a) or with ArcFace (6b); ArcFace+LPIPS disagree with human when the camera zooms (6c).
- **Implication for the thesis:** the multi-metric suite is necessary but still incomplete; no single metric captures temporal consistency, and the suite has documented blind spots (small articulated structures, camera-zoom invariance).

---

## Optional: Temporal Attention Collapse

Originally listed in the proposal. Not yet observed in the 39-video baseline; keep as a hypothesised category to revisit during the carry-over experiment.
