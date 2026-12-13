#!/bin/bash
#SBATCH --job-name=s1greedy
#SBATCH --partition=standard
#SBATCH --gres=gpu:a100:1
#SBATCH --mem=48G
#SBATCH --time=01:00:00
#SBATCH -o /work/ececis_research/autovcoder/s1greedy_%A_%a.out
#SBATCH -e /work/ececis_research/autovcoder/s1greedy_%A_%a.err
#SBATCH --array=0-3%4
source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/autovcoder/env
export HF_HOME=/work/ececis_research/autovcoder/hf_cache
cd /work/ececis_research/autovcoder
CASES=("dense:$PWD/retriever_combined:fv" "dense:BAAI/bge-m3:bge" "dense:intfloat/e5-large-v2:e5" "splade:naver/splade-cocondenser-ensembledistil:splade")
C=${CASES[$SLURM_ARRAY_TASK_ID]}
RTYPE=$(echo $C|cut -d: -f1); RP=$(echo $C|cut -d: -f2); TAG=$(echo $C|cut -d: -f3)
RTYPE=$RTYPE RETR_PATH=$RP TAG=$TAG python -u s1_greedy_retr.py
echo "EXIT: $?"
