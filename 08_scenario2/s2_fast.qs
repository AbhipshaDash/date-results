#!/bin/bash
#SBATCH --job-name=s2fast
#SBATCH --partition=ececis_research
#SBATCH --gres=gpu:p100:1
#SBATCH --mem=24G
#SBATCH --time=03:00:00
#SBATCH -o /work/ececis_research/autovcoder/s2fast_%j.out
#SBATCH -e /work/ececis_research/autovcoder/s2fast_%j.err
source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/autovcoder/env
export HF_HOME=/work/ececis_research/autovcoder/hf_cache
cd /work/ececis_research/autovcoder
python -u s2_rig_fast.py
echo "EXIT: $?"
