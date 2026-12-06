# Evaluation Explained

This project uses automatic metrics to help decide which videos are temporally unstable. The metrics do not replace human inspection. They help choose which videos to inspect first.

## What Each Metric Means

| Metric | Simple meaning | Good sign | Bad sign |
|---|---|---|---|
| SSIM consecutive | Are neighboring frames structurally similar? | High value near 1.0 | Low value |
| SSIM anchor-to-first | Does the video drift away from frame 1 over time? | High value near 1.0 | Low value |
| LPIPS consecutive | Do neighboring frames look perceptually different? | Low value | High value |
| CLIP prompt similarity | Does each frame still match the text prompt? | Higher value | Lower value |
| Flow error proxy | Does the motion look predictable from one frame to the next? | Low value | High value |

## How To Compare Automatic And Human Evaluation

When watching a video, ask:

1. Does the subject stay the same?
2. Does the shape deform?
3. Does texture flicker?
4. Does the motion follow the prompt?
5. Does the background suddenly change?

Then compare your answer to the automatic scores:

- Low SSIM anchor usually means long-term drift.
- High LPIPS usually means perceptual flicker or strong visual changes.
- High flow error usually means unstable motion or large camera/object movement.
- CLIP prompt similarity can stay high even when temporal consistency is bad, because it measures prompt match, not stability.

## Pilot Comparison

| Video | Human observation | Automatic result | Agreement |
|---|---|---|---|
| `pilot_animal_001` | Dog is recognizable, but body and face change across frames. Motion is unstable. | Lowest pilot anchor SSIM and highest pilot flow error. | Good agreement |
| `pilot_human_001` | Looks mostly like a still face. Teeth look strange. Little motion despite speaking/zoom prompt. | High SSIM and low flow error, so metrics say it is stable. | Partial disagreement: metrics miss under-motion |
| `pilot_scene_001` | Candle and fire are stable. Flame moves naturally. | Highest SSIM, low flow error, but higher LPIPS from flame flicker. | Good agreement |

## Important Limitation

Automatic metrics can say a video is stable even if it fails to move. This happened with `pilot_human_001`. Therefore, manual inspection must include a "Prompt Under-Motion" note when the prompt asks for motion but the output is nearly static.

