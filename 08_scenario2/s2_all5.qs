#!/bin/bash
#SBATCH --job-name=s2all5
#SBATCH --partition=standard
#SBATCH --gres=gpu:a100:1
#SBATCH --mem=48G
#SBATCH --time=02:00:00
#SBATCH -o /work/ececis_research/autovcoder/s2all5_%A_%a.out
#SBATCH -e /work/ececis_research/autovcoder/s2all5_%A_%a.err
#SBATCH --array=0-4%5
source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/autovcoder/env
export HF_HOME=/work/ececis_research/autovcoder/hf_cache
cd /work/ececis_research/autovcoder
CASES=(
  "dense:$PWD/retriever_combined"
  "dense:BAAI/bge-m3"
  "dense:intfloat/e5-large-v2"
  "splade:naver/splade-cocondenser-ensembledistil"
  "bm25:none"
)
C=${CASES[$SLURM_ARRAY_TASK_ID]}
RTYPE=${C%%:*}; RP=${C##*:}
echo "=== S2 $RTYPE $RP ==="
RTYPE=$RTYPE RETR_PATH=$RP python -u s2_all5.py
echo "EXIT: $?"
