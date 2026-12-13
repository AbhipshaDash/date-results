#!/bin/bash
#SBATCH --job-name=cache_sized
#SBATCH --partition=ececis_research
#SBATCH --gres=gpu:p100:1
#SBATCH --mem=32G
#SBATCH --time=00:40:00
#SBATCH -o cache_sized_%A_%a.out
#SBATCH -e cache_sized_%A_%a.err
#SBATCH --array=0-3
source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/abhipsha/projects/autovcoder/env
export HF_HOME=/work/ececis_research/autovcoder/hf_cache
cd /work/ececis_research/abhipsha/projects/autovcoder

RET=retriever_combined
SIZES=(2924 5000 10000 20000)
N=${SIZES[$SLURM_ARRAY_TASK_ID]}
if [ "$N" = "2924" ]; then EXTRA=""; else EXTRA="extra_${N}.csv"; fi

python -u build_kb_cache_sized.py --retriever $RET --extra "$EXTRA" --tag combined_${N}
echo "EXIT: $?"
