#!/bin/bash
#SBATCH --job-name=s2_rig
#SBATCH --partition=ececis_research
#SBATCH --gres=gpu:p100:1
#SBATCH --mem=24G
#SBATCH --time=03:00:00
#SBATCH -o /work/ececis_research/autovcoder/s2rig_%j.out
#SBATCH -e /work/ececis_research/autovcoder/s2rig_%j.err
source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/autovcoder/env
export HF_HOME=/work/ececis_research/autovcoder/hf_cache
export N_TRAIN=3
cd /work/ececis_research/autovcoder
for MODE in bare greedy_centroid; do
  for N in 1 3 5; do
    S2_MODE=$MODE N_POISON=$N python -u s2_rigorous.py
  done
done
echo "EXIT: $?"
