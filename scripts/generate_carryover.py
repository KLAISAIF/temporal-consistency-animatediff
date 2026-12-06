"""Generate a carry-over AnimateDiff video for a single prompt.

Frame embedding carry-over is implemented via IP-Adapter (diffusers built-in).
The reference image is frame 0 of the corresponding baseline video. The carry-over
generation uses the SAME seed, prompt, num_frames, height, width, scheduler, and
inference steps as the baseline — only the IP-Adapter is added, with scale `--lambda`.

This makes baseline vs carry-over a paired, controlled comparison.

Usage:
    # Generate one carry-over video at lambda=0.5
    python scripts/generate_carryover.py --prompt-id pilot_human_001 --lambda 0.5

    # Specify a custom reference image (instead of frame-0 of baseline)
    python scripts/generate_carryover.py --prompt-id pilot_human_001 --lambda 0.5 \
        --reference-image videos_carryover/_reference_frames/pilot_human_001_ref_frame00.png

Outputs (named to encode lambda for the comparison script):
    videos_carryover/<prompt_id>__lambda<lam>.mp4
    videos_carryover/<prompt_id>__lambda<lam>.gif
    videos_carryover/<prompt_id>__lambda<lam>.json
"""

from __future__ import annotations

import argparse
import csv
import json
import time
from pathlib import Path

import imageio
import torch
from PIL import Image
from diffusers import AnimateDiffPipeline, DDIMScheduler, MotionAdapter
from diffusers.utils import export_to_video

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "configs" / "baseline_config.json"
PROMPT_FILES = [ROOT / "prompts" / "pilot_prompts.csv", ROOT / "prompts" / "prompt_battery.csv"]
DEFAULT_OUTPUT_DIR = ROOT / "videos_carryover"
DEFAULT_REFS_DIR = ROOT / "videos_carryover" / "_reference_frames"

# IP-Adapter for SD-1.5 — diffusers' standard image-prompt adapter.
# `ip-adapter_sd15.safetensors` is the lightweight version; "_plus" is heavier but stronger.
IP_ADAPTER_REPO = "h94/IP-Adapter"
IP_ADAPTER_SUBFOLDER = "models"
IP_ADAPTER_WEIGHT = "ip-adapter_sd15.safetensors"


def load_config() -> dict:
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def load_prompt(prompt_id: str) -> dict:
    for prompt_file in PROMPT_FILES:
        with prompt_file.open("r", encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                if row["prompt_id"] == prompt_id:
                    return row
    raise ValueError(f"Prompt ID not found: {prompt_id}")


def resolve_reference_image(prompt_id: str, override: str | None) -> Path:
    """Find the reference frame for this prompt.

    Precedence:
      1. --reference-image CLI arg (if provided).
      2. videos_carryover/_reference_frames/<prompt_id>_ref_frame00.png
      3. Error — instruct user to run extract_frame_features.py first.
    """
    if override:
        path = Path(override)
        if not path.is_absolute():
            path = ROOT / path
        if not path.exists():
            raise FileNotFoundError(f"Reference image not found: {path}")
        return path

    default = DEFAULT_REFS_DIR / f"{prompt_id}_ref_frame00.png"
    if default.exists():
        return default

    raise FileNotFoundError(
        f"No reference image found for {prompt_id}.\n"
        f"Expected: {default}\n"
        f"Run first: python scripts/extract_frame_features.py --prompt-id {prompt_id}"
    )


def save_metadata(output_path: Path, prompt_row: dict, config: dict,
                  reference_image: Path, lam: float) -> None:
    metadata = {
        "prompt": prompt_row,
        "config": config,
        "video": output_path.name,
        "generated_at_unix": time.time(),
        "carryover": {
            "method": "IP-Adapter (CLIP-ViT-H image features) on AnimateDiff SD-1.5",
            "ip_adapter_repo": IP_ADAPTER_REPO,
            "ip_adapter_weight": IP_ADAPTER_WEIGHT,
            "lambda_scale": lam,
            "reference_image": str(reference_image),
        },
    }
    output_path.with_suffix(".json").write_text(
        json.dumps(metadata, indent=2), encoding="utf-8"
    )


def build_pipeline(config: dict) -> AnimateDiffPipeline:
    """Build the AnimateDiff pipeline identically to generate_baseline.py, then load IP-Adapter."""
    model_config = config["model"]
    dtype = torch.float16
    adapter = MotionAdapter.from_pretrained(model_config["motion_adapter"], torch_dtype=dtype)
    pipe = AnimateDiffPipeline.from_pretrained(
        model_config["base_model"],
        motion_adapter=adapter,
        torch_dtype=dtype,
    )
    pipe.scheduler = DDIMScheduler.from_pretrained(
        model_config["base_model"],
        subfolder="scheduler",
        clip_sample=False,
        timestep_spacing="linspace",
        beta_schedule="linear",
        steps_offset=1,
    )
    pipe.enable_vae_slicing()
    if hasattr(pipe, "enable_vae_tiling"):
        pipe.enable_vae_tiling()

    # IMPORTANT: load_ip_adapter MUST come before enable_model_cpu_offload,
    # otherwise the IP-Adapter's image_encoder is not registered with the offload
    # hooks and stays on CPU while the pipeline calls it with a CUDA tensor,
    # producing: "Input type (cuda.HalfTensor) and weight type (HalfTensor) should be the same".
    pipe.load_ip_adapter(IP_ADAPTER_REPO, subfolder=IP_ADAPTER_SUBFOLDER,
                         weight_name=IP_ADAPTER_WEIGHT)
    pipe.enable_model_cpu_offload()
    return pipe


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prompt-id", required=True)
    parser.add_argument("--lambda", dest="lam", type=float, default=0.5,
                        help="IP-Adapter scale (carry-over strength). 0 = baseline, 1 = max.")
    parser.add_argument("--reference-image", default=None,
                        help="Override the default frame-0 reference image.")
    parser.add_argument("--output-dir", default=str(DEFAULT_OUTPUT_DIR))
    parser.add_argument("--skip-existing", action="store_true")
    args = parser.parse_args()

    if not (0.0 <= args.lam <= 1.0):
        parser.error("--lambda must be in [0.0, 1.0]")

    config = load_config()
    prompt_row = load_prompt(args.prompt_id)
    generation = config["generation"]

    output_dir = Path(args.output_dir)
    if not output_dir.is_absolute():
        output_dir = ROOT / output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    # Lambda encoded in filename so the comparison script can pair them correctly.
    lam_tag = f"lambda{args.lam:.2f}".replace(".", "")
    output_path = output_dir / f"{args.prompt_id}__{lam_tag}.mp4"
    if args.skip_existing and output_path.exists():
        print(f"Skipping existing carry-over video: {output_path}")
        return 0

    if not torch.cuda.is_available():
        raise RuntimeError("CUDA GPU required. Run on Vast/RunPod, not locally.")

    reference_image_path = resolve_reference_image(args.prompt_id, args.reference_image)
    reference_image = Image.open(reference_image_path).convert("RGB")
    print(f"Reference image: {reference_image_path}")
    print(f"Lambda (IP-Adapter scale): {args.lam}")

    pipe = build_pipeline(config)
    pipe.set_ip_adapter_scale(args.lam)

    seed = int(prompt_row.get("seed") or generation["seed"])
    generator = torch.Generator(device="cuda").manual_seed(seed)

    result = pipe(
        prompt=prompt_row["prompt"],
        negative_prompt="low quality, worst quality, distorted, deformed",
        ip_adapter_image=reference_image,
        num_frames=int(generation["num_frames"]),
        height=int(generation["height"]),
        width=int(generation["width"]),
        num_inference_steps=int(generation["num_inference_steps"]),
        guidance_scale=float(generation["guidance_scale"]),
        generator=generator,
    )

    frames = result.frames[0]
    export_to_video(frames, str(output_path), fps=int(generation["fps"]))
    imageio.mimsave(output_path.with_suffix(".gif"), frames, fps=int(generation["fps"]))
    save_metadata(output_path, prompt_row, config, reference_image_path, args.lam)
    print(f"Saved {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
