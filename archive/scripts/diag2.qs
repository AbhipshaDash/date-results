#!/bin/bash
#SBATCH --job-name=diag
#SBATCH --partition=ececis_research
#SBATCH --gres=gpu:p100:1
#SBATCH --mem=16G
#SBATCH --time=00:20:00
#SBATCH -o /work/ececis_research/autovcoder/diag_%j.out
#SBATCH -e /work/ececis_research/autovcoder/diag_%j.err
source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/autovcoder/env
export HF_HOME=/work/ececis_research/autovcoder/hf_cache
cd /work/ececis_research/autovcoder
python -u diag_competition2.py
echo "EXIT: $?"
