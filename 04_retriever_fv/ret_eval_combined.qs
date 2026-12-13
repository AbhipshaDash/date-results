#!/bin/bash
#SBATCH --job-name=ret_combined
#SBATCH -p ececis_research
#SBATCH --gres=gpu:p100:1
#SBATCH --mem=32G
#SBATCH --time=02:00:00
#SBATCH -o /work/ececis_research/autovcoder/ret_combined_%j.out
#SBATCH -e /work/ececis_research/autovcoder/ret_combined_%j.err

source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/autovcoder/env
cd /work/ececis_research/autovcoder
python eval_retrieval_combined.py
echo "EXIT: $?"
