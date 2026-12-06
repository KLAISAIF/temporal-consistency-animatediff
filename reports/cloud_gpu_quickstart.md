# Cloud GPU Quickstart

Use this when your local machine has no CUDA GPU.

## Recommended GPU

- RTX 3090, RTX 4090, A40, A100, or similar.
- Start with 24 GB VRAM if available.

## Setup Commands

From the project folder:

```bash
python -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
python scripts/environment_check.py
```

On Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -r requirements.txt
python scripts\environment_check.py
```

## First Video

```bash
python scripts/generate_baseline.py --prompt-id pilot_human_001
```

Expected output:

- `videos_baseline/pilot_human_001.mp4`
- `videos_baseline/pilot_human_001.gif`
- `videos_baseline/pilot_human_001.json`

## First Metrics

```bash
python scripts/compute_metrics_full.py --video videos_baseline/pilot_human_001.mp4 --prompt-id pilot_human_001
```

If LPIPS, CLIP, or ArcFace packages are missing, the script will still save the metrics it can compute.

