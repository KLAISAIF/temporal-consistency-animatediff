import argparse
import csv
import json
import time
from pathlib import Path

import imageio
import torch
from diffusers import AnimateDiffPipeline, DDIMScheduler, MotionAdapter
from diffusers.utils import export_to_video


ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "configs" / "baseline_config.json"
PROMPT_FILES = [ROOT / "prompts" / "pilot_prompts.csv", ROOT / "prompts" / "prompt_battery.csv"]


def load_config() -> dict:
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def load_prompt(prompt_id: str) -> dict:
    for prompt_file in PROMPT_FILES:
        with prompt_file.open("r", encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                if row["prompt_id"] == prompt_id:
                    return row
    raise ValueError(f"Prompt ID not found: {prompt_id}")


def save_metadata(output_path: Path, prompt_row: dict, config: dict) -> None:
    metadata = {
        "prompt": prompt_row,
        "config": config,
        "video": output_path.name,
        "generated_at_unix": time.time(),
    }
    output_path.with_suffix(".json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate baseline AnimateDiff videos.")
    parser.add_argument("--prompt-id", default="pilot_human_001")
    parser.add_argument("--output-dir", default=None)
    parser.add_argument("--skip-existing", action="store_true")
    args = parser.parse_args()

    config = load_config()
    prompt_row = load_prompt(args.prompt_id)
    generation = config["generation"]
    model_config = config["model"]

    output_dir = ROOT / (args.output_dir or config["outputs"]["baseline_dir"])
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"{args.prompt_id}.mp4"
    if args.skip_existing and output_path.exists():
        print(f"Skipping existing video: {output_path}")
        return 0

    if not torch.cuda.is_available():
        raise RuntimeError(
            "CUDA GPU was not detected. AnimateDiff generation should be run on a GPU machine."
        )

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
    pipe.enable_model_cpu_offload()

    seed = int(prompt_row.get("seed") or generation["seed"])
    generator = torch.Generator(device="cuda").manual_seed(seed)

    result = pipe(
        prompt=prompt_row["prompt"],
        negative_prompt="low quality, worst quality, distorted, deformed",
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
    save_metadata(output_path, prompt_row, config)
    print(f"Saved {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
