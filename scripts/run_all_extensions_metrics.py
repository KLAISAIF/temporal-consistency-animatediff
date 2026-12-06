"""Run the full 9-metric suite + RAFT flow on every NEW video produced by
the Semester-2 extensions, plus RAFT on existing baseline + carry-over videos.

This is the LAST step in the Vast session. It produces all the JSON metric
files that the local analyze_extensions.py script will consume after download.

What it covers:
  1. RAFT flow on every existing baseline video (39 videos)        -> metrics/<pid>_raft_flow.json
  2. RAFT flow on every existing carry-over video (78 videos)      -> metrics/carryover/<base>_raft_flow.json
  3. Full 9-metric suite on every NEW lambda-sweep carry-over video
     (those at lambda not in {0.30, 0.50})                          -> metrics/carryover/<base>_full_metrics.json
  4. RAFT flow on every NEW lambda-sweep carry-over video           -> metrics/carryover/<base>_raft_flow.json
  5. Full 9-metric suite on every middle-frame carry-over video    -> metrics/carryover_midframe/<base>_full_metrics.json
  6. RAFT flow on every middle-frame carry-over video              -> metrics/carryover_midframe/<base>_raft_flow.json

All steps use `--skip-existing` semantics: anything already computed is skipped.

Usage:
    python scripts/run_all_extensions_metrics.py
    python scripts/run_all_extensions_metrics.py --skip-raft        # skip Step 1+2+4+6
    python scripts/run_all_extensions_metrics.py --limit 3          # smoke test
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASELINE_DIR = ROOT / "videos_baseline"
CARRY_DIR = ROOT / "videos_carryover"
MIDFRAME_DIR = ROOT / "videos_carryover_midframe"
METRICS_DIR = ROOT / "metrics"
METRICS_CARRY = METRICS_DIR / "carryover"
METRICS_MIDFRAME = METRICS_DIR / "carryover_midframe"

LAMBDA_RE = re.compile(r"__lambda(\d{3})")


def run(cmd: list[str]) -> int:
    print(f"\n>>> {' '.join(cmd)}", flush=True)
    return subprocess.call(cmd)


def list_videos(folder: Path) -> list[Path]:
    if not folder.exists():
        return []
    return sorted(folder.glob("*.mp4"))


def parse_prompt_and_lambda(video_path: Path) -> tuple[str, float | None]:
    """Returns (prompt_id, lambda or None)."""
    base = video_path.stem
    m = LAMBDA_RE.search(base)
    if m:
        lam = int(m.group(1)) / 100.0
        pid = base.split("__")[0]
        return pid, lam
    return base, None  # baseline video has no lambda


def compute_full_metrics(video: Path, metrics_dir: Path, pid: str, py: str) -> int:
    base = video.stem
    out = metrics_dir / f"{base}_full_metrics.json"
    if out.exists():
        print(f"  skip (exists): {out.name}", flush=True)
        return 0
    return run([
        py, "scripts/compute_metrics_full.py",
        "--video", str(video.relative_to(ROOT)),
        "--prompt-id", pid,
        "--output", str(out.relative_to(ROOT)),
        "--with-arcface",
    ])


def compute_raft(video: Path, metrics_dir: Path, py: str) -> int:
    base = video.stem
    out = metrics_dir / f"{base}_raft_flow.json"
    if out.exists():
        print(f"  skip (exists): {out.name}", flush=True)
        return 0
    return run([
        py, "scripts/compute_metrics_raft.py",
        "--video", str(video.relative_to(ROOT)),
        "--output", str(out.relative_to(ROOT)),
    ])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skip-raft", action="store_true",
                        help="Skip all RAFT computations (Steps 1, 2, 4, 6).")
    parser.add_argument("--skip-extensions-metrics", action="store_true",
                        help="Skip full-metric computation on new lambda/midframe videos (Steps 3, 5).")
    parser.add_argument("--limit", type=int, default=None,
                        help="Process only the first N videos in each step.")
    args = parser.parse_args()

    py = sys.executable
    METRICS_CARRY.mkdir(parents=True, exist_ok=True)
    METRICS_MIDFRAME.mkdir(parents=True, exist_ok=True)
    EXISTING_LAMBDAS = {0.30, 0.50}  # already have full metrics from prior session

    fail_count = 0

    # ---------------- Step 1: RAFT on baselines ----------------
    if not args.skip_raft:
        print("\n========== STEP 1: RAFT on baseline videos ==========", flush=True)
        baselines = list_videos(BASELINE_DIR)
        if args.limit:
            baselines = baselines[: args.limit]
        for v in baselines:
            fail_count += abs(compute_raft(v, METRICS_DIR, py))

    # ---------------- Step 2: RAFT on existing carry-over videos ----------------
    if not args.skip_raft:
        print("\n========== STEP 2: RAFT on existing carry-over videos ==========", flush=True)
        carry = list_videos(CARRY_DIR)
        if args.limit:
            carry = carry[: args.limit]
        for v in carry:
            fail_count += abs(compute_raft(v, METRICS_CARRY, py))

    # ---------------- Step 3: Full metrics on NEW lambda-sweep videos ----------------
    print("\n========== STEP 3: Full metrics on NEW lambda-sweep carry-over videos ==========", flush=True)
    new_lambda_videos = []
    for v in list_videos(CARRY_DIR):
        pid, lam = parse_prompt_and_lambda(v)
        if lam is not None and lam not in EXISTING_LAMBDAS:
            new_lambda_videos.append((v, pid))
    if args.limit:
        new_lambda_videos = new_lambda_videos[: args.limit]
    print(f"Found {len(new_lambda_videos)} videos at new lambda values.", flush=True)
    if not args.skip_extensions_metrics:
        for v, pid in new_lambda_videos:
            fail_count += abs(compute_full_metrics(v, METRICS_CARRY, pid, py))

    # ---------------- Step 4: RAFT on NEW lambda-sweep videos ----------------
    if not args.skip_raft:
        print("\n========== STEP 4: RAFT on NEW lambda-sweep videos ==========", flush=True)
        for v, _ in new_lambda_videos:
            fail_count += abs(compute_raft(v, METRICS_CARRY, py))

    # ---------------- Step 5: Full metrics on middle-frame videos ----------------
    print("\n========== STEP 5: Full metrics on middle-frame videos ==========", flush=True)
    midframe_videos = list_videos(MIDFRAME_DIR)
    if args.limit:
        midframe_videos = midframe_videos[: args.limit]
    print(f"Found {len(midframe_videos)} middle-frame videos.", flush=True)
    if not args.skip_extensions_metrics:
        for v in midframe_videos:
            pid, _ = parse_prompt_and_lambda(v)
            fail_count += abs(compute_full_metrics(v, METRICS_MIDFRAME, pid, py))

    # ---------------- Step 6: RAFT on middle-frame videos ----------------
    if not args.skip_raft:
        print("\n========== STEP 6: RAFT on middle-frame videos ==========", flush=True)
        for v in midframe_videos:
            fail_count += abs(compute_raft(v, METRICS_MIDFRAME, py))

    print(f"\nAll extension metrics complete. Failures: {fail_count}", flush=True)
    return 0 if fail_count == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
