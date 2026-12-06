"""Run the Layer 3 carry-over pilot: 3 prompts × 2 lambda values = 6 videos.

This is a smoke test before the full 78-video ablation. It runs three deliberately
chosen prompts that cover the three failure regimes documented in
`annotations/failure_annotations.csv`:

  1. human_static_detailed_001  — the GOOD anchor (ArcFace 0.914).
                                  Carry-over must not break this.
  2. human_dynamic_simple_001   — worst ArcFace case (basketball, third hand).
                                  Carry-over targets identity drift here directly.
  3. animal_dynamic_detailed_001 — leg->tail morphing (horse).
                                  Tests carry-over on structural deformation.

At two lambda values: 0.3 (gentle) and 0.5 (stronger).

What this script does:
  Step 1: extract frame-0 reference images for the three prompts (idempotent).
  Step 2: generate 6 carry-over videos (3 prompts × 2 lambda).
  Step 3: compute the improved metric suite on the 6 videos.

After this finishes:
  - manually open the .gif files in videos_carryover/ and look at them.
  - look at the printed per-video metrics next to the baseline values.
  - decide whether to run scripts/run_carryover_full.py (not yet written; will be
    a trivial loop over the 39-prompt battery once the pilot validates the approach).

Usage:
    python scripts/run_carryover_pilot.py
    python scripts/run_carryover_pilot.py --lambdas 0.3 0.5 0.7   # add more lambdas
    python scripts/run_carryover_pilot.py --skip-metrics           # skip step 3
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PILOT_PROMPTS = [
    "human_static_detailed_001",   # good anchor (must not break)
    "human_dynamic_simple_001",    # worst ArcFace (target)
    "animal_dynamic_detailed_001", # leg->tail morphing (target)
]


def run(command: list[str]) -> None:
    print(f"\n>>> {' '.join(command)}", flush=True)
    subprocess.run(command, check=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lambdas", type=float, nargs="+", default=[0.3, 0.5],
                        help="IP-Adapter scales to test. Default: 0.3 0.5")
    parser.add_argument("--skip-metrics", action="store_true",
                        help="Skip the metric computation step (do generation only).")
    args = parser.parse_args()

    python = sys.executable

    # Step 1: reference frame extraction (idempotent — won't redo if files exist).
    print("\n=== Step 1: Extract reference frames ===")
    for prompt_id in PILOT_PROMPTS:
        ref_path = ROOT / "videos_carryover" / "_reference_frames" / f"{prompt_id}_ref_frame00.png"
        if ref_path.exists():
            print(f"  already extracted: {ref_path.name}")
            continue
        run([python, "scripts/extract_frame_features.py", "--prompt-id", prompt_id])

    # Step 2: carry-over generation.
    print(f"\n=== Step 2: Generate {len(PILOT_PROMPTS) * len(args.lambdas)} carry-over videos ===")
    generated = []
    for prompt_id in PILOT_PROMPTS:
        for lam in args.lambdas:
            run([python, "scripts/generate_carryover.py",
                 "--prompt-id", prompt_id,
                 "--lambda", str(lam),
                 "--skip-existing"])
            lam_tag = f"lambda{lam:.2f}".replace(".", "")
            generated.append((prompt_id, lam, f"{prompt_id}__{lam_tag}.mp4"))

    # Step 3: metrics on the new carry-over videos.
    if args.skip_metrics:
        print("\nSkipping metric computation (--skip-metrics).")
    else:
        print("\n=== Step 3: Compute improved metrics on carry-over videos ===")
        for prompt_id, lam, filename in generated:
            video_rel = f"videos_carryover/{filename}"
            lam_tag = f"lambda{lam:.2f}".replace(".", "")
            output_metrics = f"metrics/carryover/{prompt_id}__{lam_tag}_full_metrics.json"
            cmd = [python, "scripts/compute_metrics_full.py",
                   "--video", video_rel,
                   "--prompt-id", prompt_id,
                   "--output", output_metrics,
                   "--with-arcface"]
            run(cmd)

    # Summary.
    print("\n=== Pilot complete ===")
    print(f"  Carry-over videos: videos_carryover/")
    for prompt_id, lam, filename in generated:
        print(f"    {filename}")
    if not args.skip_metrics:
        print(f"  Carry-over metrics: metrics/carryover/")
    print()
    print("Manual review checklist:")
    print("  1. Open each .gif in videos_carryover/ and watch it.")
    print("  2. For human_static_detailed_001: should look nearly identical to baseline.")
    print("     If it looks broken, IP-Adapter is over-conditioning — try lower lambda.")
    print("  3. For human_dynamic_simple_001 (basketball): does the third-hand artifact reduce?")
    print("  4. For animal_dynamic_detailed_001 (horse): does the leg/tail confusion reduce?")
    print()
    print("If at least one of (3) or (4) shows visible improvement at any lambda,")
    print("proceed to the full ablation: re-run generate_carryover.py over all 39 prompts.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
