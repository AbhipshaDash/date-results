#!/bin/bash
#SBATCH --job-name=s2hfsp
#SBATCH --partition=standard
#SBATCH --gres=gpu:a100:1
#SBATCH --mem=32G
#SBATCH --time=00:30:00
#SBATCH -o /work/ececis_research/autovcoder/s2hfsp_%A_%a.out
#SBATCH -e /work/ececis_research/autovcoder/s2hfsp_%A_%a.err
#SBATCH --array=0-1%2
source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/autovcoder/env
export HF_HOME=/work/ececis_research/autovcoder/hf_cache
cd /work/ececis_research/autovcoder
CASES=(splade bm25)
RTYPE=${CASES[$SLURM_ARRAY_TASK_ID]} python -u s2_hf_sparse.py
echo "EXIT: $?"
