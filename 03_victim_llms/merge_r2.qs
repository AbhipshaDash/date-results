#!/bin/bash
#SBATCH --job-name=merge_r2
#SBATCH --output=merge_r2_%j.out
#SBATCH --error=merge_r2_%j.err
#SBATCH --partition=standard
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=64G
#SBATCH --time=02:00:00
#SBATCH --export=NONE

. /opt/shared/slurm/templates/libexec/common.sh

vpkg_require anaconda/2024.02
conda activate /work/ececis_research/autovcoder/env

echo "=== Round 2 merge started: $(date) ==="

cd /work/ececis_research/autovcoder/AutoVCoder/src/second_round/train

mkdir -p /work/ececis_research/autovcoder/AutoVCoder/models/second_round_models/codellama

python save_lora_model.py \
    --model_name codellama \
    --peft_model_id /work/ececis_research/autovcoder/AutoVCoder/models/codellama/codellama-finetune-r2-2026-04-12-16-08/checkpoint-11279 \
    --output_path /work/ececis_research/autovcoder/AutoVCoder/models/second_round_models/codellama \
    --CACHE_DIR /work/ececis_research/autovcoder/AutoVCoder/models/first_round_models

echo "=== Round 2 merge finished: $(date) ==="
