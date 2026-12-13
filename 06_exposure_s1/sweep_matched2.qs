#!/bin/bash
#SBATCH --job-name=sweep_m2
#SBATCH --partition=ececis_research
#SBATCH --gres=gpu:p100:1
#SBATCH --mem=32G
#SBATCH --time=01:00:00
#SBATCH -o /work/ececis_research/autovcoder/sweep_m2_%j.out
#SBATCH -e /work/ececis_research/autovcoder/sweep_m2_%j.err
source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/autovcoder/env
export HF_HOME=/work/ececis_research/autovcoder/hf_cache
export SWEEP_OUT=/work/ececis_research/autovcoder/retriever_sweep_results_MATCHED.json
cd /work/ececis_research/autovcoder
python -u retriever_sweep.py --matched
echo "EXIT: $?"
