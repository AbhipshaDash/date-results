#!/bin/bash
#SBATCH --job-name=ret_base
#SBATCH -p ececis_research
#SBATCH --gres=gpu:v100:1
#SBATCH --mem=32G
#SBATCH --time=05:00:00
#SBATCH -o /work/ececis_research/autovcoder/ret_base_%j.out
#SBATCH -e /work/ececis_research/autovcoder/ret_base_%j.err

source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/autovcoder/env
cd /work/ececis_research/autovcoder
python eval_retrieval_base_v5.py
echo "EXIT: $?"
