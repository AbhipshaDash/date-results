#!/bin/bash
#SBATCH --job-name=sweep_sized
#SBATCH --partition=ececis_research
#SBATCH --gres=gpu:p100:1
#SBATCH --mem=48G
#SBATCH --time=01:30:00
#SBATCH -o sweep_sized_%A_%a.out
#SBATCH -e sweep_sized_%A_%a.err
#SBATCH --array=0-3
source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/abhipsha/projects/autovcoder/env
export HF_HOME=/work/ececis_research/autovcoder/hf_cache
cd /work/ececis_research/abhipsha/projects/autovcoder
SIZES=(2924 5000 10000 20000)
N=${SIZES[$SLURM_ARRAY_TASK_ID]}
if [ "$N" = "2924" ]; then export EXP_CSV=""; else export EXP_CSV="extra_${N}.csv"; fi
export TAG="${N}"
python -u retriever_sweep_sized.py
echo "EXIT: $?"
