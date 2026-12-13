#!/bin/bash
#SBATCH --job-name=fv_sem
#SBATCH -p ececis_research
#SBATCH --mem=48G
#SBATCH --cpus-per-task=8
#SBATCH --time=02:00:00
#SBATCH -o /work/ececis_research/autovcoder/fv_sem_%j.out
#SBATCH -e /work/ececis_research/autovcoder/fv_sem_%j.err

source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/autovcoder/env
cd /work/ececis_research/autovcoder
python3 build_fv_pairs_semantic.py
echo "EXIT: $?"
