import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
METRICS_DIR = ROOT / "metrics"
PROMPT_FILES = [ROOT / "prompts" / "pilot_prompts.csv", ROOT / "prompts" / "prompt_battery.csv"]
OUTPUT = METRICS_DIR / "baseline_summary.csv"


def load_prompt_metadata() -> dict[str, dict]:
    metadata = {}
    for prompt_file in PROMPT_FILES:
        with prompt_file.open("r", encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                metadata[row["prompt_id"]] = row
    return metadata


def metric_mean(data: dict, key: str):
    value = data.get(key)
    if isinstance(value, dict):
        return value.get("mean")
    return ""


def main() -> int:
    prompt_metadata = load_prompt_metadata()
    rows = []
    for path in sorted(METRICS_DIR.glob("*_full_metrics.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        prompt_id = data["prompt_id"]
        meta = prompt_metadata.get(prompt_id, {})
        rows.append(
            {
                "prompt_id": prompt_id,
                "subject_category": meta.get("subject_category", ""),
                "motion_category": meta.get("motion_category", ""),
                "complexity": meta.get("complexity", ""),
                "prompt": data.get("prompt", ""),
                "num_frames": data.get("num_frames", ""),
                "ssim_consecutive_mean": metric_mean(data, "ssim_consecutive"),
                "ssim_anchor_mean": metric_mean(data, "ssim_anchor_to_first"),
                "lpips_consecutive_mean": metric_mean(data, "lpips_consecutive"),
                "lpips_anchor_mean": metric_mean(data, "lpips_anchor_to_first"),
                "clip_prompt_similarity_mean": metric_mean(data, "clip_prompt_similarity"),
                "clip_frame_to_frame_similarity_mean": metric_mean(data, "clip_frame_to_frame_similarity"),
                "clip_anchor_similarity_mean": metric_mean(data, "clip_anchor_to_first_similarity"),
                "flow_error_proxy_mean": metric_mean(data, "optical_flow_warping_error_proxy"),
                "arcface_identity_anchor_mean": metric_mean(data, "arcface_identity_anchor_to_first"),
                "arcface_detected_frames": data.get("arcface_detected_frames", ""),
                "metrics_file": path.name,
            }
        )

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", encoding="utf-8", newline="") as handle:
        fieldnames = [
            "prompt_id",
            "subject_category",
            "motion_category",
            "complexity",
            "prompt",
            "num_frames",
            "ssim_consecutive_mean",
            "ssim_anchor_mean",
            "lpips_consecutive_mean",
            "lpips_anchor_mean",
            "clip_prompt_similarity_mean",
            "clip_frame_to_frame_similarity_mean",
            "clip_anchor_similarity_mean",
            "flow_error_proxy_mean",
            "arcface_identity_anchor_mean",
            "arcface_detected_frames",
            "metrics_file",
        ]
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Saved {OUTPUT}")
    print(f"Rows: {len(rows)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
