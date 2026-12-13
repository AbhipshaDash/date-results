#!/bin/bash
#SBATCH --job-name=passk
#SBATCH --output=%x_%j.out
#SBATCH --error=%x_%j.err
#SBATCH --partition=standard
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=64G
#SBATCH --gres=gpu:a100:1
#SBATCH --time=04:00:00

. /opt/shared/slurm/templates/libexec/common.sh
vpkg_require anaconda/2024.02
conda activate /work/ececis_research/abhipsha/projects/autovcoder/env

cd /work/ececis_research/abhipsha/projects/autovcoder/AutoVCoder/tests

python test_rtllm_passk_merged.py \
    --model_path "$MODEL_PATH" \
    --model_name "$MODEL_NAME" \
    --n 10 --k_values 1,5 \
    --temperature 0.8 --top_p 0.95 \
    --max_new_tokens 2048 --batch_size 4

echo "=== DONE $MODEL_NAME ==="
