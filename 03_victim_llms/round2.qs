#!/bin/bash
#SBATCH --job-name=avc_round2
#SBATCH --output=round2_%j.out
#SBATCH --error=round2_%j.err
#SBATCH --partition=standard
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

echo "=== Round 2 started: $(date) ==="
echo "Node: $(hostname)"
nvidia-smi

cd /work/ececis_research/autovcoder/AutoVCoder/src/second_round/train

python train_r2.py \
    --model_name codellama \
    --dataset_name fine_tune_dataset.jsonl \
    --CACHE_DIR /work/ececis_research/autovcoder/AutoVCoder/models/first_round_models \
    --DATASET_PATH /work/ececis_research/autovcoder/AutoVCoder/data/second_round/dataset

echo "=== Round 2 finished: $(date) ==="
