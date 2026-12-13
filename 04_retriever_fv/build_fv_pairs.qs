#!/bin/bash
#SBATCH --job-name=fv_pairs
#SBATCH -p it_css
#SBATCH --gres=gpu:a100:1
#SBATCH --mem=64G
#SBATCH --time=12:00:00
#SBATCH -o /work/ececis_research/autovcoder/fv_pairs_%j.out
#SBATCH -e /work/ececis_research/autovcoder/fv_pairs_%j.err

source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/autovcoder/env
cd /work/ececis_research/autovcoder
python build_fv_pairs.py
echo "EXIT: $?"
