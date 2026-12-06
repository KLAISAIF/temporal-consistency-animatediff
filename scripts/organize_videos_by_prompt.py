"""Organize all video variants per prompt into a single browsable folder.

Creates `videos_by_prompt/<prompt_id>/` with one .gif per variant for instant
side-by-side comparison in File Explorer. Uses hardlinks on Windows when
possible (instant, zero disk overhead); falls back to file copies if the
destination is on a different volume.

Variants included:
    baseline.gif        - videos_baseline/<prompt_id>.gif
    lambda020.gif       - videos_carryover/<prompt_id>__lambda020.gif
    lambda030.gif       - videos_carryover/<prompt_id>__lambda030.gif
    lambda050.gif       - videos_carryover/<prompt_id>__lambda050.gif
    lambda070.gif       - videos_carryover/<prompt_id>__lambda070.gif
    midframe_lambda050.gif - videos_carryover_midframe/<prompt_id>__lambda050.gif

Also writes a small README per folder with the prompt text and the headline
metric values, so annotation can be done without consulting the CSVs.

Usage:
    python scripts/organize_videos_by_prompt.py
    python scripts/organize_videos_by_prompt.py --copy   # force copy instead of hardlink
"""

from __future__ import annotations

import argparse
import csv
import os
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROMPT_FILES = [ROOT / "prompts" / "prompt_battery.csv", ROOT / "prompts" / "pilot_prompts.csv"]
OUT_DIR = ROOT / "videos_by_prompt"

SOURCES = [
    ("baseline.gif",            ROOT / "videos_baseline"),
    ("lambda020.gif",           ROOT / "videos_carryover"),
    ("lambda030.gif",           ROOT / "videos_carryover"),
    ("lambda050.gif",           ROOT / "videos_carryover"),
    ("lambda070.gif",           ROOT / "videos_carryover"),
    ("midframe_lambda050.gif",  ROOT / "videos_carryover_midframe"),
]


def load_prompts() -> list[dict]:
    rows = []
    for f in PROMPT_FILES:
        with f.open("r", encoding="utf-8", newline="") as h:
            rows.extend(csv.DictReader(h))
    return rows


def source_filename(variant: str, prompt_id: str) -> str:
    """Map output variant name to its source filename."""
    if variant == "baseline.gif":
        return f"{prompt_id}.gif"
    if variant == "midframe_lambda050.gif":
        return f"{prompt_id}__lambda050.gif"
    # e.g. "lambda020.gif" -> "<prompt_id>__lambda020.gif"
    lam_tag = variant.replace(".gif", "")
    return f"{prompt_id}__{lam_tag}.gif"


def link_or_copy(src: Path, dst: Path, use_copy: bool) -> str:
    if dst.exists():
        return "skip (exists)"
    if use_copy:
        shutil.copy2(src, dst)
        return "copied"
    try:
        os.link(src, dst)
        return "hardlinked"
    except OSError:
        shutil.copy2(src, dst)
        return "copied (hardlink failed)"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--copy", action="store_true",
                        help="Force file copies instead of hardlinks.")
    args = parser.parse_args()

    prompts = load_prompts()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    n_dirs, n_total, n_missing = 0, 0, 0
    for row in prompts:
        pid = row["prompt_id"]
        target = OUT_DIR / pid
        target.mkdir(parents=True, exist_ok=True)
        n_dirs += 1
        files_for_this = []
        for variant, src_dir in SOURCES:
            src = src_dir / source_filename(variant, pid)
            dst = target / variant
            if not src.exists():
                n_missing += 1
                files_for_this.append(f"  {variant}: MISSING ({src.relative_to(ROOT)})")
                continue
            status = link_or_copy(src, dst, args.copy)
            files_for_this.append(f"  {variant}: {status}")
            n_total += 1

        # Per-prompt README
        readme = target / "README.txt"
        if not readme.exists():
            lines = [
                f"Prompt ID:        {pid}",
                f"Subject:          {row.get('subject_category', '')}",
                f"Motion:           {row.get('motion_category', '')}",
                f"Complexity:       {row.get('complexity', '')}",
                f"Seed:             {row.get('seed', '')}",
                f"Prompt text:      {row.get('prompt', '')}",
                "",
                "Variants in this folder:",
                "  baseline.gif              - raw AnimateDiff (no carry-over)",
                "  lambda020.gif             - carry-over at IP-Adapter scale 0.2",
                "  lambda030.gif             - carry-over at IP-Adapter scale 0.3",
                "  lambda050.gif             - carry-over at IP-Adapter scale 0.5 (main experiment)",
                "  lambda070.gif             - carry-over at IP-Adapter scale 0.7 (Sem-2 operating point)",
                "  midframe_lambda050.gif    - carry-over with frame-8 reference at lambda=0.5",
                "",
                "All variants share the same prompt and seed; only the carry-over",
                "mechanism and lambda differ.",
                "",
                "Files (this run):",
            ]
            lines.extend(files_for_this)
            readme.write_text("\n".join(lines), encoding="utf-8")

    print(f"\nOrganized {n_dirs} prompts; {n_total} files linked/copied; {n_missing} missing.")
    print(f"Open: {OUT_DIR}")
    print("\nTo browse: open any sub-folder in File Explorer and double-click each .gif.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
