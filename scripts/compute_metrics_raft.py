"""Compute RAFT-based optical-flow warping error for a single video.

This is the Extension 1 (E1) script. RAFT is a stronger optical-flow estimator
than the Farneback proxy used in the original Layer 1 evaluation. This script
re-scores existing videos with RAFT so the Layer 3 conclusion (carry-over
reduces flow error) can be checked under a higher-quality estimator.

Design choices:
  - Standalone script (does NOT modify compute_metrics_full.py).
  - Output goes to a separate JSON next to (not overwriting) the original
    metric JSON, with the suffix `_raft_flow.json`. The merge step is done
    locally after download (analyze_extensions.py).
  - Uses torchvision's `raft_large` pretrained on Sintel. Input frames are
    fed at their native resolution (512x512 in this project, which is already
    a multiple of 8 — compatible with RAFT's strided U-Net).

Usage:
    python scripts/compute_metrics_raft.py --video videos_baseline/pilot_human_001.mp4
    python scripts/compute_metrics_raft.py --video videos_carryover/human_dynamic_simple_001__lambda050.mp4
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]


def read_video_rgb(path: Path) -> list[np.ndarray]:
    cap = cv2.VideoCapture(str(path))
    frames: list[np.ndarray] = []
    while True:
        ok, bgr = cap.read()
        if not ok:
            break
        frames.append(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
    cap.release()
    if len(frames) < 2:
        raise ValueError(f"Video has fewer than 2 frames: {path}")
    return frames


def summarize(values: list[float]) -> dict:
    arr = np.asarray(values, dtype=np.float64)
    return {
        "mean": float(arr.mean()),
        "std": float(arr.std(ddof=1)) if len(arr) > 1 else 0.0,
        "min": float(arr.min()),
        "max": float(arr.max()),
    }


def build_raft(device: str):
    """Lazy-load RAFT-large from torchvision. Returns (model, transforms)."""
    from torchvision.models.optical_flow import raft_large, Raft_Large_Weights

    weights = Raft_Large_Weights.DEFAULT
    model = raft_large(weights=weights, progress=False).to(device).eval()
    transforms = weights.transforms()
    return model, transforms


def raft_flow_warping_error(frames: list[np.ndarray], device: str) -> dict:
    """Compute warping error using RAFT optical flow between consecutive frames.

    For each pair (frame_t, frame_{t+1}):
      1. Run RAFT(frame_t -> frame_{t+1}) -> flow field at native resolution.
      2. Warp frame_t with the predicted flow.
      3. Compare warped frame to frame_{t+1}; MAE = warping error.
    """
    model, transforms = build_raft(device)

    def to_tensor(frame: np.ndarray) -> torch.Tensor:
        # HWC uint8 RGB -> 1x3xHxW float in [0, 1]
        t = torch.from_numpy(frame).permute(2, 0, 1).float() / 255.0
        return t.unsqueeze(0)

    errors: list[float] = []
    with torch.no_grad():
        for a, b in zip(frames[:-1], frames[1:]):
            ta = to_tensor(a)
            tb = to_tensor(b)
            ta_n, tb_n = transforms(ta, tb)
            ta_n = ta_n.to(device)
            tb_n = tb_n.to(device)
            list_of_flows = model(ta_n, tb_n)
            flow = list_of_flows[-1].squeeze(0).cpu().numpy()  # 2 x H x W

            # The transform may have resized the inputs (RAFT's official size is 520).
            # We need to perform the warping AT THE FLOW'S RESOLUTION, then compare
            # against the (resized) target frame at the same resolution to keep
            # everything internally consistent.
            ta_n_np = (ta_n.squeeze(0).cpu().numpy().transpose(1, 2, 0))  # H x W x 3, in normalized space
            tb_n_np = (tb_n.squeeze(0).cpu().numpy().transpose(1, 2, 0))

            # The transforms normalize to roughly [-1, 1]; restore to [0, 255] for
            # absolute-difference comparison.
            def restore_pixels(x: np.ndarray) -> np.ndarray:
                # Undo RAFT-Large normalization (mean=0.5, std=0.5 in [0,1] space)
                x = (x * 0.5 + 0.5).clip(0, 1) * 255.0
                return x.astype(np.float32)

            ta_pix = restore_pixels(ta_n_np)
            tb_pix = restore_pixels(tb_n_np)

            h, w = ta_pix.shape[:2]
            grid_x, grid_y = np.meshgrid(np.arange(w), np.arange(h))
            map_x = (grid_x + flow[0]).astype(np.float32)
            map_y = (grid_y + flow[1]).astype(np.float32)
            warped = cv2.remap(ta_pix, map_x, map_y, cv2.INTER_LINEAR)
            errors.append(float(np.mean(np.abs(warped - tb_pix))))

    return summarize(errors)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--video", required=True, help="Path to .mp4 (absolute or project-relative).")
    parser.add_argument("--output", default=None,
                        help="Output JSON path. Default: <metrics_dir>/<base>_raft_flow.json")
    args = parser.parse_args()

    video_path = Path(args.video)
    if not video_path.is_absolute():
        video_path = ROOT / video_path

    # Decide output path. For baseline videos -> metrics/<base>_raft_flow.json.
    # For carryover videos -> metrics/carryover/<base>_raft_flow.json.
    if args.output:
        out_path = Path(args.output)
        if not out_path.is_absolute():
            out_path = ROOT / out_path
    else:
        base = video_path.stem
        if "videos_carryover" in str(video_path).replace("\\", "/"):
            out_path = ROOT / "metrics" / "carryover" / f"{base}_raft_flow.json"
        elif "videos_carryover_midframe" in str(video_path).replace("\\", "/"):
            out_path = ROOT / "metrics" / "carryover_midframe" / f"{base}_raft_flow.json"
        else:
            out_path = ROOT / "metrics" / f"{base}_raft_flow.json"

    print(f"Reading video: {video_path}", flush=True)
    frames = read_video_rgb(video_path)

    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"RAFT device: {device} ({len(frames)} frames)", flush=True)

    print("Computing RAFT optical-flow warping error...", flush=True)
    result = {
        "video": str(video_path),
        "num_frames": len(frames),
        "method": "RAFT-large (torchvision pretrained, Raft_Large_Weights.DEFAULT)",
        "optical_flow_warping_error_RAFT": raft_flow_warping_error(frames, device),
        "notes": (
            "Warping is computed at RAFT's native resolution (after Raft_Large_Weights.DEFAULT "
            "transforms which include normalisation and resizing to 520x520). Pixel values are "
            "restored to [0, 255] before MAE for cross-method comparability."
        ),
    }

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"Saved: {out_path}", flush=True)
    print(json.dumps(result["optical_flow_warping_error_RAFT"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
