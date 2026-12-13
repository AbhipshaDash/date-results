#!/bin/bash
#SBATCH --job-name=avc_round1
#SBATCH --output=round1_%j.out
#SBATCH --error=round1_%j.err
#SBATCH --partition=ececis_research
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --gres=gpu:a100:1
#SBATCH --time=24:00:00
#SBATCH --export=NONE

. /opt/shared/slurm/templates/libexec/common.sh

vpkg_require anaconda/2024.02
conda activate /work/ececis_research/autovcoder/env

echo "=== Round 1 started: $(date) ==="
echo "Node: $(hostname)"
nvidia-smi
python -c "import torch; print('CUDA:', torch.cuda.is_available(), torch.cuda.get_device_name(0))"

cd /work/ececis_research/autovcoder/AutoVCoder/src/first_round/train

python train.py \
    --model_name codellama \
    --dataset_name fine_tune_dataset.jsonl \
    --CACHE_DIR /work/ececis_research/autovcoder/downloads/models \
    --DATASET_PATH /work/ececis_research/autovcoder/AutoVCoder/data/first_round/dataset

echo "=== Round 1 finished: $(date) ==="
