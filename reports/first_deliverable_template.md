# First Deliverable

## Video

- Video file:
- GIF preview:

## Prompt

- Prompt ID: `pilot_human_001`
- Prompt: A woman speaking in close-up, natural lighting, slow zoom out

## Settings

- Seed: 42
- Resolution: 512 x 512
- Number of frames: 16
- FPS: 8
- Inference steps: 25
- Guidance scale: 7.5
- Model: AnimateDiff with `guoyww/animatediff-motion-adapter-v1-5-2`

## Visible Temporal Problems

The output appears mostly like a still face rather than a video. There is little or no visible motion despite the prompt asking for speaking and a slow zoom out. The teeth look unnatural, while the rest of the face appears relatively normal. This suggests that the model can preserve a stable face in this case, but it fails to produce the requested temporal action and contains a local structural artifact around the mouth.

## Additional Pilot Notes

Animal prompt:
The dog is recognizable as a dog running on grass, and the background remains mostly realistic. However, the motion is unstable, the body deforms across frames, the face shape changes slightly from frame to frame, and the tail motion is not consistent. This suggests structural deformation and weak identity preservation under dynamic motion.

Scene prompt:
The candle and flame appear stable and visually coherent. The background looks good, and the flame moves slightly without obvious deformation. This pilot output does not show a major visible temporal failure.
