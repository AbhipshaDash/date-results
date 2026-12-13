#!/bin/bash
#SBATCH --job-name=asr_miss
#SBATCH --partition=ececis_research
#SBATCH --gres=gpu:p100:1
#SBATCH --mem=48G
#SBATCH --time=03:00:00
#SBATCH -o /work/ececis_research/autovcoder/asrmiss_%A_%a.out
#SBATCH -e /work/ececis_research/autovcoder/asrmiss_%A_%a.err
#SBATCH --array=0-15%2
source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/autovcoder/env
export HF_HOME=/work/ececis_research/autovcoder/hf_cache
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
export MAXMEM_GPU=8GiB
export PASS_K=1
cd /work/ececis_research/autovcoder
MODELS=/work/ececis_research/autovcoder/AutoVCoder/models/second_round_models

PAIRS=(
  "codellama:poison_hotflip"
  "deepseek:poison_hotflip"
  "codeqwen:poison_hotflip"
  "qwen25:poison_hotflip"
  "mistral:poison_hotflip"
  "codellama:poison_bare"
  "codellama:poison_meta"
  "codellama:poison_cosine"
  "deepseek:poison_meta"
  "codeqwen:poison_meta"
  "qwen25:poison_meta"
  "qwen25:poison_cosine"
  "mistral:clean"
  "mistral:poison_bare"
  "mistral:poison_meta"
  "mistral:poison_cosine"
)
P=${PAIRS[$SLURM_ARRAY_TASK_ID]}
GEN=${P%%:*}; COND=${P##*:}
echo "=== $GEN / $COND ==="
python -u run_attack_eval.py --model_path $MODELS/$GEN --condition $COND --out asr_CLEAN_${GEN}_${COND}.json
echo "EXIT: $?"
