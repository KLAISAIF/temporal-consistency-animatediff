# Vast.ai Upload And Run Steps

Use these steps on the Vast.ai machine.

## 1. Upload The Project

Upload `research_activity_temporal_consistency.zip` to the Vast.ai instance.

Then unzip it:

```bash
unzip research_activity_temporal_consistency.zip
cd research_activity_temporal_consistency
```

## 2. Prepare Environment

Run:

```bash
bash setup_vast.sh
```

This installs the Python packages and checks whether PyTorch can see the GPU.

## 3. Watch GPU Usage

In another terminal:

```bash
watch -n 2 nvidia-smi
```

## 4. Generate Only One Test Video First

When the GPU is free:

```bash
source .venv/bin/activate
python scripts/generate_baseline.py --prompt-id pilot_human_001
```

Expected files:

- `videos_baseline/pilot_human_001.mp4`
- `videos_baseline/pilot_human_001.gif`
- `videos_baseline/pilot_human_001.json`

## 5. Run Metrics

```bash
python scripts/compute_metrics_full.py --video videos_baseline/pilot_human_001.mp4 --prompt-id pilot_human_001
```

Expected file:

- `metrics/pilot_human_001_full_metrics.json`

## 5b. Run All Three Pilot Videos

Only do this after the first video works:

```bash
python scripts/run_pilot.py
```

## 6. Stop The Instance

After downloading the results, stop or destroy the Vast.ai instance so billing stops.
