import csv
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PROMPT_FILES = [ROOT / "prompts" / "pilot_prompts.csv", ROOT / "prompts" / "prompt_battery.csv"]
OUTPUT = ROOT / "annotations" / "blank_failure_annotations.csv"


FIELDS = [
    "video_id",
    "prompt_id",
    "frame_start",
    "frame_end",
    "failure_type",
    "severity",
    "description",
    "possible_cause",
]


def rows():
    for prompt_file in PROMPT_FILES:
        with prompt_file.open("r", encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                yield {
                    "video_id": f"{row['prompt_id']}.mp4",
                    "prompt_id": row["prompt_id"],
                    "frame_start": "",
                    "frame_end": "",
                    "failure_type": "",
                    "severity": "",
                    "description": "",
                    "possible_cause": "",
                }


def main() -> int:
    with OUTPUT.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows())
    print(f"Saved {OUTPUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

