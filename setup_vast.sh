#!/usr/bin/env bash
set -e

echo "Creating Python environment..."
python3 -m venv .venv
source .venv/bin/activate

echo "Upgrading installer tools..."
python -m pip install --upgrade pip setuptools wheel

echo "Installing project requirements..."
pip install -r requirements.txt

echo "Checking environment..."
python scripts/environment_check.py

echo
echo "Setup complete."
echo "When the GPU is free, run:"
echo "python scripts/generate_baseline.py --prompt-id pilot_human_001"

