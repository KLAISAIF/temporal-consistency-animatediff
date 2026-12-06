import subprocess
import sys


PILOT_PROMPTS = [
    "pilot_human_001",
    "pilot_animal_001",
    "pilot_scene_001",
]


def run(command: list[str]) -> None:
    print()
    print("Running:", " ".join(command))
    subprocess.run(command, check=True)


def main() -> int:
    for prompt_id in PILOT_PROMPTS:
        run([sys.executable, "scripts/generate_baseline.py", "--prompt-id", prompt_id, "--skip-existing"])
        run(
            [
                sys.executable,
                "scripts/compute_metrics_full.py",
                "--video",
                f"videos_baseline/{prompt_id}.mp4",
                "--prompt-id",
                prompt_id,
            ]
        )
    print()
    print("Pilot run complete. Check videos_baseline/ and metrics/.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

