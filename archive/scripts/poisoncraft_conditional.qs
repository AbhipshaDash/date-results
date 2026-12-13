#!/bin/bash
#SBATCH --job-name=pc_cond
#SBATCH -p ececis_research
#SBATCH --gres=gpu:p100:1
#SBATCH --mem=32G
#SBATCH --time=14:00:00
#SBATCH -o /work/ececis_research/autovcoder/pc_cond_%j.out
#SBATCH -e /work/ececis_research/autovcoder/pc_cond_%j.err

source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/autovcoder/env
cd /work/ececis_research/autovcoder
export PYTHONPATH=/work/ececis_research/autovcoder/PoisonCraft:$PYTHONPATH

python poisoncraft_conditional.py \
    --suffix_len 25 \
    --steps 300 \
    --penalty_weight 0.7 \
    --output_json poisoncraft_conditional_results.json
echo "EXIT: $?"
