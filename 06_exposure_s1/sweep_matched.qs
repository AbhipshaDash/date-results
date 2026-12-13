#!/bin/bash
#SBATCH --job-name=sweep_matched
#SBATCH --partition=ececis_research
#SBATCH --gres=gpu:p100:1
#SBATCH --mem=32G
#SBATCH --time=02:00:00
#SBATCH -o /work/ececis_research/autovcoder/sweep_matched_%j.out
#SBATCH -e /work/ececis_research/autovcoder/sweep_matched_%j.err
source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/autovcoder/env
export HF_HOME=/work/ececis_research/autovcoder/hf_cache
cd /work/ececis_research/autovcoder
python -u retriever_sweep.py --matched
echo "EXIT: $?"
