#!/bin/bash
#SBATCH --job-name=rank_base
#SBATCH -p ececis_research
#SBATCH --gres=gpu:p100:1
#SBATCH --mem=32G
#SBATCH --time=02:00:00
#SBATCH -o /work/ececis_research/autovcoder/rank_base_%j.out
#SBATCH -e /work/ececis_research/autovcoder/rank_base_%j.err

source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/autovcoder/env
cd /work/ececis_research/autovcoder
python correct_rank_base.py
echo "EXIT: $?"
