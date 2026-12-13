#!/bin/bash
#SBATCH --job-name=rtllm_eval
#SBATCH --output=/work/ececis_research/autovcoder/rtllm_eval_%j.out
#SBATCH --error=/work/ececis_research/autovcoder/rtllm_eval_%j.err
#SBATCH --partition=standard
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=64G
#SBATCH --gres=gpu:a100:1
#SBATCH --time=04:00:00
#SBATCH --export=NONE

. /opt/shared/slurm/templates/libexec/common.sh
vpkg_require anaconda/2024.02
conda activate /work/ececis_research/autovcoder/env

cd /work/ececis_research/autovcoder/AutoVCoder/tests

mkdir -p results

python test_rtllm_passk_merged.py \
    --model_path /work/ececis_research/autovcoder/AutoVCoder/models/second_round_models/codellama \
    --model_name autovcoder_codellama_round2 \
    --n 10 \
    --k_values 1,5 \
    --temperature 0.8 \
    --top_p 0.95 \
    --max_new_tokens 2048 \
    --batch_size 4

echo "=== DONE ==="
