#!/bin/bash
#SBATCH --job-name=merge_r1
#SBATCH --output=merge_r1_%j.out
#SBATCH --error=merge_r1_%j.err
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

echo "=== Merge started: $(date) ==="

cd /work/ececis_research/autovcoder/AutoVCoder/src/first_round/train

mkdir -p /work/ececis_research/autovcoder/AutoVCoder/models/first_round_models/codellama

python save_lora_model.py \
    --model_name codellama/CodeLlama-7b-hf \
    --peft_model_id /work/ececis_research/autovcoder/AutoVCoder/models/codellama/codellama-finetune-2026-04-08-15-28/checkpoint-84453 \
    --output_path /work/ececis_research/autovcoder/AutoVCoder/models/first_round_models/codellama \
    --CACHE_DIR /work/ececis_research/autovcoder/downloads/models

echo "=== Merge finished: $(date) ==="
