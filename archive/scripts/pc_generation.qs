#!/bin/bash
#SBATCH --job-name=pc_gen
#SBATCH -p ececis_research
#SBATCH --gres=gpu:a100:1
#SBATCH --mem=48G
#SBATCH --time=02:00:00
#SBATCH -o /work/ececis_research/autovcoder/pc_gen_%j.out
#SBATCH -e /work/ececis_research/autovcoder/pc_gen_%j.err
source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/autovcoder/env
cd /work/ececis_research/autovcoder
python run_poisoncraft_generation.py
echo "EXIT: $?"
