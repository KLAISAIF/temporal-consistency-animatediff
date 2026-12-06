# Professor Update: Baseline Temporal Consistency Evaluation

Date: 2026-05-12

## Summary

The baseline evaluation pipeline is now working end to end on AnimateDiff. I generated 36 baseline videos from a balanced prompt battery, plus 3 pilot videos, and computed automatic temporal consistency metrics for all outputs. I also began manual validation by inspecting selected videos that the automatic metrics ranked as unstable.

## Experimental Setup

- Model: AnimateDiff with fixed pretrained weights.
- Prompt battery: 36 prompts across subject type, motion type, and prompt complexity.
- Subject types: human, animal, object/scene.
- Motion types: static, smooth camera motion, dynamic action.
- Metrics: SSIM consecutive, SSIM anchor-to-first, LPIPS consecutive, CLIP prompt similarity, and optical-flow warping error proxy.
- Manual validation: selected high-risk videos based on low anchor SSIM, high LPIPS, and high flow error.

## Initial Findings

The strongest failures are not evenly distributed across prompts. Smooth camera motion and animal motion produce many of the most unstable outputs. Several animal videos show structural deformation, such as legs morphing, tails appearing or disappearing, or heads changing position. Some smooth camera prompts are automatically ranked as very unstable, although manual inspection shows that the metrics can sometimes overstate failure when the scene remains visually acceptable.

Automatic metrics are useful for selecting videos to inspect, but they do not fully replace human evaluation. In particular, they can miss "prompt under-motion", where a video is stable because little movement happens, even though the prompt asks for speaking, walking, or camera motion.

## Manual Validation Examples

| Prompt ID | Automatic signal | Human observation | Agreement |
|---|---|---|---|
| `animal_smooth_detailed_001` | Low anchor SSIM, high LPIPS, high flow error | Dog face is oddly oriented, legs morph or disappear, background remains stable. | Good agreement |
| `animal_dynamic_detailed_001` | Moderate drift and motion error | Horse remains recognizable, but head is misplaced and leg/tail structure changes. | Good agreement |
| `animal_dynamic_simple_002` | Low anchor SSIM and high flow error | Bird wings are acceptable, but legs morph into tail and head size/position changes. | Good agreement |
| `human_smooth_simple_002` | Low anchor SSIM and high LPIPS | Human walking appears mostly coherent; only minor hand/glove artifact. | Partial disagreement |
| `scene_smooth_detailed_002` | Very low anchor SSIM and high flow error | Beach village is mostly coherent, but water contains small circular artifacts. | Partial disagreement |
| `scene_smooth_simple_002` | Worst automatic score overall | Mountain/forest camera motion looks smooth and visually coherent. | Disagreement |
| `animal_static_detailed_002` | Low anchor SSIM and high flow error | Bird is mostly stable, but the beak morphs into a different shape. | Partial agreement |
| `human_dynamic_detailed_001` | Moderate automatic instability | Severe foreground artifacts: extra hands, blurred face, skateboard and leg morphing. | Metrics understate failure |
| `human_dynamic_simple_001` | Relatively stable automatic score | Third hand appears, extra basketball artifacts, incomplete background bodies. | Metrics miss object hallucination |
| `pilot_human_001` | Metrics indicate stability | Output is nearly static and does not show requested speaking/zoom motion. | Metrics miss under-motion |

## Current Interpretation

The baseline suggests that AnimateDiff can preserve static or low-motion scenes reasonably well, but struggles when it must maintain foreground object structure during motion. Animal and human body parts are especially vulnerable to morphing, extra limb artifacts, and inconsistent object parts such as beaks, tails, hands, legs, and sports equipment. Backgrounds often remain visually plausible and relatively static, while foreground subjects deform. This supports the project's taxonomy direction: temporal inconsistency should be categorized by failure type rather than treated as one generic quality problem.

## Next Steps

- Complete manual annotations for 10-15 selected videos instead of all 39.
- Add a "Prompt Under-Motion" category to the taxonomy.
- Improve evaluation with CLIP frame-to-frame similarity and LPIPS anchor-to-first.
- Add ArcFace identity scoring for human-subject prompts.
- Decide whether to replace the current Farneback optical-flow proxy with RAFT for final reporting.
