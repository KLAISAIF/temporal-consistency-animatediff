from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "reports" / "carryover_experiment_design.md"


TEXT = """# Frame Embedding Carry-Over Experiment Design

This is the planned Layer 3 experiment. It should be implemented only after the baseline pipeline and failure taxonomy are working.

## Baseline

Generate videos with the unmodified AnimateDiff script using fixed prompts, seeds, frame count, resolution, and model settings.

## Carry-Over Variant

For each generated frame or intermediate output:

1. Extract a DINO or CLIP image embedding from frame `t`.
2. Convert the embedding into an additional conditioning signal.
3. Inject it when generating frame `t+1` or the next denoising stage.
4. Keep all non-carry-over settings identical to baseline.

## Comparison

Run the same metric suite on baseline and carry-over outputs.

Primary success signals:

- lower LPIPS between consecutive frames,
- higher SSIM between consecutive frames,
- higher ArcFace identity score for human prompts.

Use `scripts/compare_baseline_vs_carryover.py` after both sets of metrics are saved.

## Important Limitation

Do not train a new model. This is an inference-time experiment only.
"""


def main() -> int:
    OUTPUT.write_text(TEXT, encoding="utf-8")
    print(f"Saved {OUTPUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

