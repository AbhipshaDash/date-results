#!/bin/bash
#SBATCH --job-name=s2_retr
#SBATCH --partition=ececis_research
#SBATCH --gres=gpu:p100:1
#SBATCH --mem=24G
#SBATCH --time=02:00:00
#SBATCH -o /work/ececis_research/autovcoder/s2_retr_%j.out
#SBATCH -e /work/ececis_research/autovcoder/s2_retr_%j.err
source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/autovcoder/env
export HF_HOME=/work/ececis_research/autovcoder/hf_cache
cd /work/ececis_research/autovcoder
for COND in bare theme theme_hotflip; do
  for N in 1 3 5; do
    echo "===== COND=$COND N=$N ====="
    S2_COND=$COND N_POISON=$N python -u s2_retrieval.py
  done
done
echo "EXIT: $?"
