import argparse
import csv
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PROMPT_FILES = [
    ROOT / "prompts" / "pilot_prompts.csv",
    ROOT / "prompts" / "prompt_battery.csv",
]


def load_prompt_ids() -> list[str]:
    prompt_ids = []
    for prompt_file in PROMPT_FILES:
        with prompt_file.open("r", encoding="utf-8", newline="") as handle:
            prompt_ids.extend(row["prompt_id"] for row in csv.DictReader(handle))
    return prompt_ids


def run(command: list[str]) -> None:
    print()
    print("Running:", " ".join(command), flush=True)
    subprocess.run(command, check=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Recompute improved metrics for existing videos.")
    parser.add_argument("--limit", type=int, default=None, help="Run only the first N prompt IDs.")
    parser.add_argument("--skip-arcface", action="store_true", help="Skip ArcFace identity scoring.")
    parser.add_argument("--skip-clip", action="store_true", help="Skip CLIP metrics.")
    parser.add_argument("--skip-lpips", action="store_true", help="Skip LPIPS metrics.")
    args = parser.parse_args()

    prompt_ids = load_prompt_ids()
    if args.limit:
        prompt_ids = prompt_ids[: args.limit]

    for index, prompt_id in enumerate(prompt_ids, start=1):
        video = ROOT / "videos_baseline" / f"{prompt_id}.mp4"
        if not video.exists():
            print(f"Skipping missing video: {video}", flush=True)
            continue

        print()
        print(f"=== Improved metrics {index}/{len(prompt_ids)}: {prompt_id} ===", flush=True)
        command = [
            sys.executable,
            "scripts/compute_metrics_full.py",
            "--video",
            f"videos_baseline/{prompt_id}.mp4",
            "--prompt-id",
            prompt_id,
        ]
        if not args.skip_arcface:
            command.append("--with-arcface")
        if args.skip_clip:
            command.append("--skip-clip")
        if args.skip_lpips:
            command.append("--skip-lpips")
        run(command)

    run([sys.executable, "scripts/summarize_metrics.py"])
    print()
    print("Improved metric recomputation complete. Check metrics/baseline_summary.csv.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

