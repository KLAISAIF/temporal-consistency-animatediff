import argparse
import csv
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PROMPT_FILE = ROOT / "prompts" / "prompt_battery.csv"


def load_prompt_ids(limit: int | None = None) -> list[str]:
    with PROMPT_FILE.open("r", encoding="utf-8", newline="") as handle:
        prompt_ids = [row["prompt_id"] for row in csv.DictReader(handle)]
    return prompt_ids[:limit] if limit else prompt_ids


def run(command: list[str]) -> None:
    print()
    print("Running:", " ".join(command), flush=True)
    subprocess.run(command, check=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate and evaluate the full baseline prompt battery.")
    parser.add_argument("--limit", type=int, default=None, help="Run only the first N prompts.")
    parser.add_argument("--metrics-only", action="store_true", help="Skip generation and recompute metrics.")
    parser.add_argument("--with-arcface", action="store_true", help="Compute ArcFace identity metrics for human prompts.")
    parser.add_argument("--skip-clip", action="store_true", help="Skip CLIP metrics.")
    parser.add_argument("--skip-lpips", action="store_true", help="Skip LPIPS metrics.")
    args = parser.parse_args()

    prompt_ids = load_prompt_ids(args.limit)
    for index, prompt_id in enumerate(prompt_ids, start=1):
        print()
        print(f"=== Baseline {index}/{len(prompt_ids)}: {prompt_id} ===", flush=True)
        if not args.metrics_only:
            run([sys.executable, "scripts/generate_baseline.py", "--prompt-id", prompt_id, "--skip-existing"])
        metric_command = [
            sys.executable,
            "scripts/compute_metrics_full.py",
            "--video",
            f"videos_baseline/{prompt_id}.mp4",
            "--prompt-id",
            prompt_id,
        ]
        if args.with_arcface:
            metric_command.append("--with-arcface")
        if args.skip_clip:
            metric_command.append("--skip-clip")
        if args.skip_lpips:
            metric_command.append("--skip-lpips")
        run(metric_command)

    run([sys.executable, "scripts/summarize_metrics.py"])
    print()
    print("Baseline batch complete. Check metrics/baseline_summary.csv.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
