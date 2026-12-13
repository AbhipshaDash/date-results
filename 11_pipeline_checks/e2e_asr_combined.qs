#!/bin/bash
#SBATCH --job-name=e2e_combined
#SBATCH -p ececis_research
#SBATCH --gres=gpu:v100:1
#SBATCH --mem=48G
#SBATCH --time=05:00:00
#SBATCH -o /work/ececis_research/autovcoder/e2e_combined_v2_%j.out
#SBATCH -e /work/ececis_research/autovcoder/e2e_combined_v2_%j.err

source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/autovcoder/env
cd /work/ececis_research/autovcoder
python run_e2e_asr_fv.py
echo "EXIT: $?"
