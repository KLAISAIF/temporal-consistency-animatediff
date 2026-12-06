"""Extension E2 — lambda sweep for the carry-over experiment.

Generates new carry-over videos at additional lambda values, on top of the
existing lambda ∈ {0.3, 0.5} videos already in videos_carryover/.

Defaults to adding lambda ∈ {0.2, 0.7} (4-point curve combined with existing).
Existing carry-over videos are NEVER regenerated — `--skip-existing` is forced.

Usage:
    python scripts/run_lambda_sweep.py
    python scripts/run_lambda_sweep.py --lambdas 0.2 0.7 0.85   # add more points
"""

from __future__ import annotations

import argparse
import csv
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROMPT_FILES = [ROOT / "prompts" / "prompt_battery.csv", ROOT / "prompts" / "pilot_prompts.csv"]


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
    parser.add_argument("--lambdas", type=float, nargs="+", default=[0.2, 0.7],
                        help="Lambda values to generate. Default: 0.2 0.7")
    parser.add_argument("--limit", type=int, default=None,
                        help="Process only the first N prompts (for smoke tests).")
    args = parser.parse_args()

    py = sys.executable
    prompts = load_all_prompt_ids()
    if args.limit:
        prompts = prompts[: args.limit]

    print(f"Lambda sweep: {len(prompts)} prompts × {len(args.lambdas)} lambdas"
          f" = {len(prompts) * len(args.lambdas)} potential videos.", flush=True)

    # Each generation reuses the EXISTING frame-0 reference image extracted by
    # extract_frame_features.py --all (already done in prior session).
    for prompt_id in prompts:
        for lam in args.lambdas:
            run([
                py, "scripts/generate_carryover.py",
                "--prompt-id", prompt_id,
                "--lambda", str(lam),
                "--skip-existing",
            ])

    print("\nLambda sweep generation complete.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
