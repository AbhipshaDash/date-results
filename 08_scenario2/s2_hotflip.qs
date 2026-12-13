#!/bin/bash
#SBATCH --job-name=s2hf
#SBATCH --partition=standard
#SBATCH --gres=gpu:a100:1
#SBATCH --mem=48G
#SBATCH --time=02:00:00
#SBATCH -o /work/ececis_research/autovcoder/s2hf_%A_%a.out
#SBATCH -e /work/ececis_research/autovcoder/s2hf_%A_%a.err
#SBATCH --array=0-2%3
source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/autovcoder/env
export HF_HOME=/work/ececis_research/autovcoder/hf_cache
cd /work/ececis_research/autovcoder
CASES=("$PWD/retriever_combined" "BAAI/bge-m3" "intfloat/e5-large-v2")
RP=${CASES[$SLURM_ARRAY_TASK_ID]}
RTYPE=dense RETR_PATH=$RP python -u s2_hotflip.py
echo "EXIT: $?"
