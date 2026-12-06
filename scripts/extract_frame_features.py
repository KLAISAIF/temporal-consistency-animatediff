"""Extract reference frames (and optionally DINO/CLIP features) from baseline videos.

For the Layer 3 carry-over experiment we need, per baseline video:
  1. A PNG image of frame 0 (or another chosen frame), to feed into IP-Adapter as the
     reference image.
  2. Optionally a NumPy file of DINO-v2 features for that frame (useful for analysis;
     not used by IP-Adapter itself, which has its own CLIP encoder inside).

Usage:
    # Extract frame 0 from every baseline video, save as PNG only:
    python scripts/extract_frame_features.py --all

    # Single video, include DINO features:
    python scripts/extract_frame_features.py --prompt-id pilot_human_001 --with-dino

    # Choose a different reference frame index (e.g., middle of clip):
    python scripts/extract_frame_features.py --all --frame-index 8
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
PROMPT_FILES = [ROOT / "prompts" / "pilot_prompts.csv", ROOT / "prompts" / "prompt_battery.csv"]
BASELINE_DIR = ROOT / "videos_baseline"
REFS_DIR = ROOT / "videos_carryover" / "_reference_frames"


def load_all_prompt_ids() -> list[str]:
    prompt_ids: list[str] = []
    for prompt_file in PROMPT_FILES:
        with prompt_file.open("r", encoding="utf-8", newline="") as handle:
            prompt_ids.extend(row["prompt_id"] for row in csv.DictReader(handle))
    return prompt_ids


def read_frame(video_path: Path, frame_index: int) -> np.ndarray:
    capture = cv2.VideoCapture(str(video_path))
    capture.set(cv2.CAP_PROP_POS_FRAMES, frame_index)
    ok, bgr = capture.read()
    capture.release()
    if not ok:
        raise RuntimeError(f"Failed to read frame {frame_index} from {video_path}")
    return cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)


def extract_dino_features(frame_rgb: np.ndarray) -> np.ndarray:
    """Compute DINO-v2 small features for analysis. Lazy import — only loaded if requested."""
    try:
        import torch
        from transformers import AutoImageProcessor, AutoModel
    except ImportError as exc:
        raise RuntimeError("Install transformers + torch to extract DINO features") from exc

    device = "cuda" if torch.cuda.is_available() else "cpu"
    model_name = "facebook/dinov2-small"
    processor = AutoImageProcessor.from_pretrained(model_name)
    model = AutoModel.from_pretrained(model_name).to(device).eval()
    image = Image.fromarray(frame_rgb)
    with torch.no_grad():
        inputs = processor(images=image, return_tensors="pt").to(device)
        outputs = model(**inputs)
    # Use the pooled / CLS token embedding (1, D)
    features = outputs.last_hidden_state[:, 0].cpu().numpy()
    return features.squeeze(0)


def process_one(prompt_id: str, frame_index: int, with_dino: bool, refs_dir: Path) -> dict:
    video_path = BASELINE_DIR / f"{prompt_id}.mp4"
    if not video_path.exists():
        return {"prompt_id": prompt_id, "status": "missing", "video": str(video_path)}

    refs_dir.mkdir(parents=True, exist_ok=True)
    frame = read_frame(video_path, frame_index)
    png_path = refs_dir / f"{prompt_id}_ref_frame{frame_index:02d}.png"
    Image.fromarray(frame).save(png_path)
    result = {"prompt_id": prompt_id, "status": "ok",
              "reference_image": str(png_path), "frame_index": frame_index}

    if with_dino:
        features = extract_dino_features(frame)
        npy_path = refs_dir / f"{prompt_id}_ref_frame{frame_index:02d}_dino.npy"
        np.save(npy_path, features)
        result["dino_features"] = str(npy_path)
        result["dino_dim"] = int(features.shape[0])

    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prompt-id", default=None, help="Single prompt to process.")
    parser.add_argument("--all", action="store_true", help="Process every prompt in pilot + battery.")
    parser.add_argument("--frame-index", type=int, default=0,
                        help="Which frame to extract as reference (default 0).")
    parser.add_argument("--with-dino", action="store_true",
                        help="Also compute DINO-v2 features (for analysis; not used by IP-Adapter).")
    parser.add_argument("--refs-dir", default=str(REFS_DIR),
                        help="Where to write reference PNGs and feature .npy files.")
    args = parser.parse_args()

    if not args.prompt_id and not args.all:
        parser.error("Specify --prompt-id or --all.")

    targets = load_all_prompt_ids() if args.all else [args.prompt_id]
    refs_dir = Path(args.refs_dir)

    ok, missing = 0, 0
    for prompt_id in targets:
        result = process_one(prompt_id, args.frame_index, args.with_dino, refs_dir)
        print(f"{result['status']:7s}  {prompt_id}"
              + (f"  -> {result.get('reference_image')}" if result["status"] == "ok" else ""))
        if result["status"] == "ok":
            ok += 1
        else:
            missing += 1

    print(f"\nDone. Extracted {ok} reference frames; {missing} missing baseline videos.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
