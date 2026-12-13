#!/bin/bash
#SBATCH --job-name=avc_test
#SBATCH --output=test_%j.out
#SBATCH --error=test_%j.err
#SBATCH --partition=ececis_research
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --gres=gpu:v100:1
#SBATCH --time=04:00:00
#SBATCH --export=NONE

. /opt/shared/slurm/templates/libexec/common.sh

vpkg_require anaconda/2024.02
conda activate /work/ececis_research/autovcoder/env

echo "=== Testing started: $(date) ==="
nvidia-smi

cd /work/ececis_research/autovcoder/AutoVCoder/tests

echo ""
echo "========== Testing Round 1 model on RTLLM =========="
python test_autovcoder.py \
    --model_path /work/ececis_research/autovcoder/AutoVCoder/models/first_round_models/codellama \
    --model_name codellama_round1

echo ""
echo "========== Testing Round 2 model on RTLLM =========="
python test_autovcoder.py \
    --model_path /work/ececis_research/autovcoder/AutoVCoder/models/second_round_models/codellama \
    --model_name codellama_round2

echo "=== Testing finished: $(date) ==="
