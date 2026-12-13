#!/bin/bash
#SBATCH --job-name=official_rtllm
#SBATCH --gres=gpu:a40:1
#SBATCH --mem=64G
#SBATCH --time=06:00:00
#SBATCH --output=official_rtllm_%j.out
#SBATCH --error=official_rtllm_%j.err

set -eo pipefail

cd /work/ececis_research/autovcoder/AutoVCoder

source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/autovcoder/env

echo "=== ENV CHECK ==="
hostname
which python
python --version
nvidia-smi

python - <<'PY'
import torch
print("CUDA available:", torch.cuda.is_available())
print("GPU count:", torch.cuda.device_count())
print("GPU name:", torch.cuda.get_device_name(0) if torch.cuda.is_available() else "NONE")
PY

cd /work/ececis_research/autovcoder/AutoVCoder/tests

python test_official_caviness.py \
  --model codellama \
  --benchmark rtllm \
  --round second
