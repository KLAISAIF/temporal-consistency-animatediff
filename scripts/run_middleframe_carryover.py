"""Extension E3 — middle-frame reference variant of the carry-over experiment.

Generates a set of carry-over videos that use frame 8 (the middle frame of a
16-frame clip) of the baseline as the IP-Adapter reference image, instead of
frame 0. Lambda is fixed at 0.5 (the value chosen for the main Layer 3 result)
so the comparison isolates the effect of the reference-frame choice.

Output goes to a SEPARATE directory:
  videos_carryover_midframe/<prompt_id>__lambda050.mp4

Existing main carry-over videos at videos_carryover/ are untouched.

Workflow:
  1. Extract middle-frame reference PNGs for all 39 prompts (if not already done).
  2. Generate one carry-over video per prompt using that reference, at lambda=0.5.

Usage:
    python scripts/run_middleframe_carryover.py
    python scripts/run_middleframe_carryover.py --lambda 0.5   # explicit
    python scripts/run_middleframe_carryover.py --limit 3       # smoke test
"""

from __future__ import annotations

import argparse
import csv
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROMPT_FILES = [ROOT / "prompts" / "prompt_battery.csv", ROOT / "prompts" / "pilot_prompts.csv"]
REFS_DIR = ROOT / "videos_carryover" / "_reference_frames"
OUTPUT_DIR = ROOT / "videos_carryover_midframe"
MIDDLE_FRAME_INDEX = 8  # of a 16-frame clip


def load_all_prompt_ids() -> list[str]:
    ids: list[str] = []
    for f in PROMPT_FILES:
        with f.open("r", encoding="utf-8", newline="") as h:
            ids.extend(row["prompt_id"] for row in csv.DictReader(h))
    return ids


def run(cmd: list[str]) -> None:
    print(f"\n>>> {' '.join(cmd)}", flush=True)
    subprocess.run(cmd, check=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lambda", dest="lam", type=float, default=0.5,
                        help="IP-Adapter scale. Default: 0.5 (matches main experiment).")
    parser.add_argument("--limit", type=int, default=None,
                        help="Process only the first N prompts (for smoke tests).")
    args = parser.parse_args()

    py = sys.executable
    prompts = load_all_prompt_ids()
    if args.limit:
        prompts = prompts[: args.limit]

    # Step 1: extract middle-frame references for the chosen prompts.
    # The extract_frame_features.py script is idempotent (writes to refs_dir
    # with frame index in the filename), so this is safe to run repeatedly.
    print("=== Step 1: Extract middle-frame references (frame 8) ===", flush=True)
    for pid in prompts:
        ref_path = REFS_DIR / f"{pid}_ref_frame{MIDDLE_FRAME_INDEX:02d}.png"
        if ref_path.exists():
            print(f"  already extracted: {ref_path.name}")
            continue
        run([
            py, "scripts/extract_frame_features.py",
            "--prompt-id", pid,
            "--frame-index", str(MIDDLE_FRAME_INDEX),
        ])

    # Step 2: generate carry-over videos using the middle-frame reference.
    print(f"\n=== Step 2: Generate {len(prompts)} middle-frame carry-over videos (lambda={args.lam}) ===",
          flush=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    for pid in prompts:
        ref_image = REFS_DIR / f"{pid}_ref_frame{MIDDLE_FRAME_INDEX:02d}.png"
        run([
            py, "scripts/generate_carryover.py",
            "--prompt-id", pid,
            "--lambda", str(args.lam),
            "--reference-image", str(ref_image),
            "--output-dir", str(OUTPUT_DIR),
            "--skip-existing",
        ])

    print("\nMiddle-frame carry-over generation complete.", flush=True)
    print(f"Outputs: {OUTPUT_DIR}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
