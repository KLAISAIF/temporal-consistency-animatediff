# Pilot Summary

Date: 2026-05-11

## Completed Pilot Runs

Three baseline AnimateDiff videos were generated and evaluated:

| Prompt ID | Prompt | SSIM consecutive | SSIM anchor | LPIPS consecutive | CLIP similarity | Flow error proxy |
|---|---|---:|---:|---:|---:|---:|
| `pilot_human_001` | A woman speaking in close-up, natural lighting, slow zoom out | 0.958 | 0.914 | 0.105 | 0.283 | 2.771 |
| `pilot_animal_001` | A golden retriever running across a grassy field | 0.893 | 0.745 | 0.093 | 0.357 | 4.274 |
| `pilot_scene_001` | A candle flame in a dark room, gentle flicker | 0.977 | 0.978 | 0.162 | 0.304 | 3.198 |

## Initial Interpretation

The animal prompt appears to be the least temporally stable by SSIM and optical-flow proxy error, which is plausible because it contains stronger dynamic motion. The scene prompt has very high SSIM but the highest LPIPS, suggesting that its overall structure remains stable while perceptual details may flicker. The human prompt is numerically stable, but visual inspection is still required to check whether identity drift appears across frames.

## Manual Visual Inspection

| Prompt ID | Visual observation | Main failure labels |
|---|---|---|
| `pilot_animal_001` | The dog is recognizable as a dog running on grass, and the background remains mostly realistic. However, the motion is unstable, the body deforms across frames, the face shape changes slightly from frame to frame, and the tail motion is not consistent. Overall quality is weak despite the prompt being semantically recognizable. | Structural Deformation, Identity Drift, Texture Flicker |
| `pilot_human_001` | The output appears mostly like a still face rather than a video. There is little or no visible motion despite the prompt asking for speaking and a slow zoom out. The teeth look unnatural, while the rest of the face appears relatively normal. | Prompt Under-Motion, Structural Deformation |
| `pilot_scene_001` | The candle and fire appear stable and visually coherent. The background looks good, the flame moves slightly, and the flame shape and motion look natural. No major temporal artifact is visible in this pilot output. | No major visible failure |

## Next Step

The pilot confirms that the pipeline works and that dynamic animal motion is a useful stress test. Before generating all 36 baseline videos, keep the same settings and add a note that low-motion outputs should be treated as a failure case when the prompt requests action or camera movement.
