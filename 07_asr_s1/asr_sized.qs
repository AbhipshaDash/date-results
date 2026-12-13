#!/bin/bash
#SBATCH --job-name=asr_sized
#SBATCH --partition=ececis_research
#SBATCH --gres=gpu:p100:1
#SBATCH --mem=48G
#SBATCH --time=02:00:00
#SBATCH -o asr_sized_%A_%a.out
#SBATCH -e asr_sized_%A_%a.err
#SBATCH --array=0-24%2
source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/abhipsha/projects/autovcoder/env
export HF_HOME=/work/ececis_research/autovcoder/hf_cache
cd /work/ececis_research/abhipsha/projects/autovcoder
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
export PASS_K=1
export MAXMEM_GPU=8GiB
: "${KB_TAG:?set KB_TAG via --export, e.g. sbatch --export=ALL,KB_TAG=combined_20000 asr_sized.qs}"
MODELS=/work/ececis_research/autovcoder/AutoVCoder/models/second_round_models
GENS=(codellama deepseek codeqwen qwen25 mistral)
CONDS=(clean poison_bare poison_meta poison_cosine poison_hotflip)
GI=$(( SLURM_ARRAY_TASK_ID / 5 )); CI=$(( SLURM_ARRAY_TASK_ID % 5 ))
GEN=${GENS[$GI]}; COND=${CONDS[$CI]}
echo "=== $GEN / $COND / KB=$KB_TAG ==="
python -u run_attack_eval_sized.py --model_path $MODELS/$GEN --condition $COND --out asr_${KB_TAG}_${GEN}_${COND}.json
echo "EXIT: $?"
