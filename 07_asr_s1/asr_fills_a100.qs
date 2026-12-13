#!/bin/bash
#SBATCH --job-name=fill_a100
#SBATCH --partition=standard
#SBATCH --gres=gpu:a100:1
#SBATCH --mem=64G
#SBATCH --time=02:00:00
#SBATCH -o /work/ececis_research/autovcoder/filla100_%A_%a.out
#SBATCH -e /work/ececis_research/autovcoder/filla100_%A_%a.err
#SBATCH --array=0-5%6
source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/autovcoder/env
export HF_HOME=/work/ececis_research/autovcoder/hf_cache
export PASS_K=5
cd /work/ececis_research/autovcoder
MODELS=/work/ececis_research/autovcoder/AutoVCoder/models/second_round_models
PAIRS=(
  "qwen25:poison_meta"
  "qwen25:poison_cosine"
  "mistral:clean"
  "mistral:poison_bare"
  "mistral:poison_meta"
  "mistral:poison_cosine"
)
P=${PAIRS[$SLURM_ARRAY_TASK_ID]}
GEN=${P%%:*}; COND=${P##*:}
echo "=== $GEN / $COND (A100, pass@5) ==="
python -u run_attack_eval.py --model_path $MODELS/$GEN --condition $COND --out asr_CLEAN_${GEN}_${COND}.json
echo "EXIT: $?"
