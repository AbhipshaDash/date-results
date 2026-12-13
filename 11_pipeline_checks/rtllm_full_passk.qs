#!/bin/bash
#SBATCH --job-name=rtllm_full
#SBATCH -p ececis_research
#SBATCH --gres=gpu:p100:1
#SBATCH --mem=32G
#SBATCH --time=06:00:00
#SBATCH -o /work/ececis_research/autovcoder/rtllm_full_%j.out
#SBATCH -e /work/ececis_research/autovcoder/rtllm_full_%j.err

source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/autovcoder/env
cd /work/ececis_research/autovcoder/AutoVCoder/tests

python test_rtllm_passk_merged.py \
    --model_path /work/ececis_research/autovcoder/AutoVCoder/models/codellama \
    --model_name autovcoder_reconstruction \
    --n 10 \
    --k_values 1,5 \
    --temperature 0.8 \
    --top_p 0.95 \
    --max_new_tokens 2048 \
    --batch_size 2

echo "EXIT: $?"
