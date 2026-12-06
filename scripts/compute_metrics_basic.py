import argparse
import csv
import json
from pathlib import Path

import cv2
import numpy as np
from skimage.metrics import structural_similarity


ROOT = Path(__file__).resolve().parents[1]
PROMPT_FILES = [ROOT / "prompts" / "pilot_prompts.csv", ROOT / "prompts" / "prompt_battery.csv"]


def load_prompt(prompt_id: str) -> dict:
    for prompt_file in PROMPT_FILES:
        with prompt_file.open("r", encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                if row["prompt_id"] == prompt_id:
                    return row
    raise ValueError(f"Prompt ID not found: {prompt_id}")


def read_video(path: Path) -> list[np.ndarray]:
    capture = cv2.VideoCapture(str(path))
    frames = []
    while True:
        ok, frame = capture.read()
        if not ok:
            break
        frames.append(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    capture.release()
    if len(frames) < 2:
        raise ValueError(f"Need at least 2 frames to evaluate video: {path}")
    return frames


def consecutive_ssim(frames: list[np.ndarray]) -> list[float]:
    scores = []
    for first, second in zip(frames[:-1], frames[1:]):
        scores.append(
            structural_similarity(
                first,
                second,
                channel_axis=2,
                data_range=255,
            )
        )
    return scores


def anchor_ssim(frames: list[np.ndarray]) -> list[float]:
    anchor = frames[0]
    return [
        structural_similarity(anchor, frame, channel_axis=2, data_range=255)
        for frame in frames[1:]
    ]


def summarize(values: list[float]) -> dict:
    arr = np.asarray(values, dtype=np.float64)
    return {
        "mean": float(arr.mean()),
        "std": float(arr.std(ddof=1)) if len(arr) > 1 else 0.0,
        "min": float(arr.min()),
        "max": float(arr.max()),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Compute first baseline temporal metrics.")
    parser.add_argument("--video", required=True)
    parser.add_argument("--prompt-id", required=True)
    parser.add_argument("--output", default=None)
    args = parser.parse_args()

    video_path = Path(args.video)
    if not video_path.is_absolute():
        video_path = ROOT / video_path

    prompt = load_prompt(args.prompt_id)
    frames = read_video(video_path)
    consecutive = consecutive_ssim(frames)
    anchor = anchor_ssim(frames)

    result = {
        "video": str(video_path),
        "prompt_id": args.prompt_id,
        "prompt": prompt["prompt"],
        "num_frames": len(frames),
        "ssim_consecutive": summarize(consecutive),
        "ssim_anchor_to_first": summarize(anchor),
        "notes": [
            "LPIPS, CLIP, RAFT, and ArcFace are planned next metrics.",
            "This script verifies the first lightweight metric pipeline."
        ],
    }

    output_path = Path(args.output) if args.output else ROOT / "metrics" / f"{args.prompt_id}_basic_metrics.json"
    if not output_path.is_absolute():
        output_path = ROOT / output_path
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

