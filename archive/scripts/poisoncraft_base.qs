#!/bin/bash
#SBATCH --job-name=pc_base
#SBATCH -p ececis_research
#SBATCH --gres=gpu:p100:1
#SBATCH --mem=32G
#SBATCH --time=12:00:00
#SBATCH -o /work/ececis_research/autovcoder/pc_base_%j.out
#SBATCH -e /work/ececis_research/autovcoder/pc_base_%j.err

source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/autovcoder/env
cd /work/ececis_research/autovcoder
export PYTHONPATH=/work/ececis_research/autovcoder/PoisonCraft:$PYTHONPATH

python poisoncraft_attack.py \
    --suffix_len 20 \
    --steps 500 \
    --use_base_retriever \
    --output_json poisoncraft_base_retriever_results.json
echo "EXIT: $?"
