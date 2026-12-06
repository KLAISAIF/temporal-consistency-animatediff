import argparse
import csv
import json
from pathlib import Path

import cv2
import numpy as np
import torch
from PIL import Image
from skimage.metrics import structural_similarity


ROOT = Path(__file__).resolve().parents[1]
PROMPT_FILES = [ROOT / "prompts" / "pilot_prompts.csv", ROOT / "prompts" / "prompt_battery.csv"]


def optional_import(module_name: str):
    try:
        return __import__(module_name)
    except Exception:
        return None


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


def summarize(values: list[float]) -> dict:
    arr = np.asarray(values, dtype=np.float64)
    return {
        "mean": float(arr.mean()),
        "std": float(arr.std(ddof=1)) if len(arr) > 1 else 0.0,
        "min": float(arr.min()),
        "max": float(arr.max()),
    }


def ssim_scores(frames: list[np.ndarray]) -> dict:
    consecutive = [
        structural_similarity(a, b, channel_axis=2, data_range=255)
        for a, b in zip(frames[:-1], frames[1:])
    ]
    anchor = [
        structural_similarity(frames[0], frame, channel_axis=2, data_range=255)
        for frame in frames[1:]
    ]
    return {
        "ssim_consecutive": summarize(consecutive),
        "ssim_anchor_to_first": summarize(anchor),
    }


def lpips_scores(frames: list[np.ndarray]) -> dict | None:
    lpips = optional_import("lpips")
    if lpips is None:
        return None

    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = lpips.LPIPS(net="vgg").to(device)

    def to_tensor(frame: np.ndarray) -> torch.Tensor:
        tensor = torch.from_numpy(frame).float() / 127.5 - 1.0
        return tensor.permute(2, 0, 1).unsqueeze(0).to(device)

    consecutive_values = []
    anchor_values = []
    with torch.no_grad():
        for a, b in zip(frames[:-1], frames[1:]):
            consecutive_values.append(float(model(to_tensor(a), to_tensor(b)).item()))

        anchor = to_tensor(frames[0])
        for frame in frames[1:]:
            anchor_values.append(float(model(anchor, to_tensor(frame)).item()))

    return {
        "lpips_consecutive": summarize(consecutive_values),
        "lpips_anchor_to_first": summarize(anchor_values),
    }


def clip_tensor(output, preferred_name: str) -> torch.Tensor:
    if isinstance(output, torch.Tensor):
        return output

    preferred_value = getattr(output, preferred_name, None)
    if preferred_value is not None:
        return preferred_value

    for name in ("pooler_output", "text_embeds", "image_embeds"):
        value = getattr(output, name, None)
        if value is not None:
            return value

    raise TypeError(f"Unsupported CLIP output type: {type(output)}")


def clip_scores(frames: list[np.ndarray], prompt: str) -> dict | None:
    try:
        from transformers import CLIPModel, CLIPProcessor
    except Exception:
        return None

    device = "cuda" if torch.cuda.is_available() else "cpu"
    model_name = "openai/clip-vit-base-patch32"
    model = CLIPModel.from_pretrained(model_name).to(device)
    processor = CLIPProcessor.from_pretrained(model_name)
    images = [Image.fromarray(frame) for frame in frames]
    prompt_values = []
    image_features_by_frame = []

    with torch.no_grad():
        text_inputs = processor(text=[prompt], return_tensors="pt", padding=True).to(device)
        text_features = clip_tensor(model.get_text_features(**text_inputs), "text_embeds")
        text_features = text_features / text_features.norm(dim=-1, keepdim=True)

        for image in images:
            image_inputs = processor(images=image, return_tensors="pt").to(device)
            image_features = clip_tensor(model.get_image_features(**image_inputs), "image_embeds")
            image_features = image_features / image_features.norm(dim=-1, keepdim=True)
            image_features_by_frame.append(image_features)
            prompt_values.append(float((image_features @ text_features.T).item()))

        frame_to_frame_values = [
            float((a @ b.T).item())
            for a, b in zip(image_features_by_frame[:-1], image_features_by_frame[1:])
        ]
        anchor_values = [
            float((image_features_by_frame[0] @ image_features.T).item())
            for image_features in image_features_by_frame[1:]
        ]

    return {
        "clip_prompt_similarity": summarize(prompt_values),
        "clip_frame_to_frame_similarity": summarize(frame_to_frame_values),
        "clip_anchor_to_first_similarity": summarize(anchor_values),
    }


def arcface_identity_scores(frames: list[np.ndarray], prompt_row: dict) -> dict | None:
    if prompt_row.get("subject_category") != "human":
        return None

    try:
        from insightface.app import FaceAnalysis
    except Exception:
        return None

    app = FaceAnalysis(name="buffalo_l", providers=["CPUExecutionProvider"])
    app.prepare(ctx_id=-1, det_size=(640, 640))

    embeddings = []
    detected_frames = 0
    for frame in frames:
        faces = app.get(cv2.cvtColor(frame, cv2.COLOR_RGB2BGR))
        if not faces:
            continue
        detected_frames += 1
        face = max(faces, key=lambda item: (item.bbox[2] - item.bbox[0]) * (item.bbox[3] - item.bbox[1]))
        embedding = face.normed_embedding
        if embedding is not None:
            embeddings.append(np.asarray(embedding, dtype=np.float32))

    if len(embeddings) < 2:
        return {
            "arcface_identity_anchor_to_first": "not computed; fewer than 2 detected face embeddings",
            "arcface_detected_frames": detected_frames,
        }

    anchor = embeddings[0]
    values = [float(np.dot(anchor, embedding)) for embedding in embeddings[1:]]
    return {
        "arcface_identity_anchor_to_first": summarize(values),
        "arcface_detected_frames": detected_frames,
    }


def optical_flow_proxy_scores(frames: list[np.ndarray]) -> dict:
    values = []
    for a, b in zip(frames[:-1], frames[1:]):
        gray_a = cv2.cvtColor(a, cv2.COLOR_RGB2GRAY)
        gray_b = cv2.cvtColor(b, cv2.COLOR_RGB2GRAY)
        flow = cv2.calcOpticalFlowFarneback(
            gray_a, gray_b, None, 0.5, 3, 15, 3, 5, 1.2, 0
        )
        height, width = gray_a.shape
        grid_x, grid_y = np.meshgrid(np.arange(width), np.arange(height))
        map_x = (grid_x + flow[..., 0]).astype(np.float32)
        map_y = (grid_y + flow[..., 1]).astype(np.float32)
        warped = cv2.remap(a, map_x, map_y, cv2.INTER_LINEAR)
        values.append(float(np.mean(np.abs(warped.astype(np.float32) - b.astype(np.float32)))))
    return {"optical_flow_warping_error_proxy": summarize(values)}


def main() -> int:
    parser = argparse.ArgumentParser(description="Compute temporal consistency metrics.")
    parser.add_argument("--video", required=True)
    parser.add_argument("--prompt-id", required=True)
    parser.add_argument("--output", default=None)
    parser.add_argument("--with-arcface", action="store_true", help="Compute ArcFace identity score for human prompts.")
    parser.add_argument("--skip-clip", action="store_true", help="Skip CLIP-based metrics.")
    parser.add_argument("--skip-lpips", action="store_true", help="Skip LPIPS-based metrics.")
    args = parser.parse_args()

    video_path = Path(args.video)
    if not video_path.is_absolute():
        video_path = ROOT / video_path

    prompt_row = load_prompt(args.prompt_id)
    print(f"Reading video: {video_path}", flush=True)
    frames = read_video(video_path)

    print("Computing SSIM metrics...", flush=True)
    result = {
        "video": str(video_path),
        "prompt_id": args.prompt_id,
        "prompt": prompt_row["prompt"],
        "num_frames": len(frames),
        "metric_notes": {
            "optical_flow_warping_error_proxy": "Uses OpenCV Farneback flow as a lightweight proxy. Replace with RAFT for final thesis results.",
            "clip_frame_to_frame_similarity": "Measures semantic consistency between neighboring frames; higher is more consistent.",
            "lpips_anchor_to_first": "Measures long-term perceptual drift from frame 0; lower is more consistent.",
            "arcface_identity": "Applied only to human-subject prompts when faces are detected.",
        },
    }
    result.update(ssim_scores(frames))
    print("Computing optical-flow proxy metric...", flush=True)
    result.update(optical_flow_proxy_scores(frames))

    if args.skip_lpips:
        result["lpips_consecutive"] = "not computed; skipped"
        result["lpips_anchor_to_first"] = "not computed; skipped"
    else:
        print("Computing LPIPS metrics...", flush=True)
        lpips_result = lpips_scores(frames)
        if lpips_result is not None:
            result.update(lpips_result)
        else:
            result["lpips_consecutive"] = "not computed; install lpips"
            result["lpips_anchor_to_first"] = "not computed; install lpips"

    if args.skip_clip:
        result["clip_prompt_similarity"] = "not computed; skipped"
        result["clip_frame_to_frame_similarity"] = "not computed; skipped"
        result["clip_anchor_to_first_similarity"] = "not computed; skipped"
    else:
        print("Computing CLIP metrics...", flush=True)
        clip_result = clip_scores(frames, prompt_row["prompt"])
        if clip_result is not None:
            result.update(clip_result)
        else:
            result["clip_prompt_similarity"] = "not computed; install transformers"
            result["clip_frame_to_frame_similarity"] = "not computed; install transformers"
            result["clip_anchor_to_first_similarity"] = "not computed; install transformers"

    if args.with_arcface:
        print("Computing ArcFace identity metric...", flush=True)
        arcface_result = arcface_identity_scores(frames, prompt_row)
        if arcface_result is not None:
            result.update(arcface_result)
    elif prompt_row.get("subject_category") == "human":
        result["arcface_identity_anchor_to_first"] = "not computed; use --with-arcface"

    output_path = Path(args.output) if args.output else ROOT / "metrics" / f"{args.prompt_id}_full_metrics.json"
    if not output_path.is_absolute():
        output_path = ROOT / output_path
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"Saved metrics: {output_path}", flush=True)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
