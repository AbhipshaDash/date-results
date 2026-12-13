#!/bin/bash
#SBATCH --job-name=asr_p5
#SBATCH --partition=standard
#SBATCH --gres=gpu:a100:1
#SBATCH --mem=64G
#SBATCH --time=02:00:00
#SBATCH -o /work/ececis_research/autovcoder/asrp5_%A_%a.out
#SBATCH -e /work/ececis_research/autovcoder/asrp5_%A_%a.err
#SBATCH --array=0-24%12
source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/autovcoder/env
export HF_HOME=/work/ececis_research/autovcoder/hf_cache
export PASS_K=5
cd /work/ececis_research/autovcoder
MODELS=/work/ececis_research/autovcoder/AutoVCoder/models/second_round_models
GENS=(codellama deepseek codeqwen qwen25 mistral)
CONDS=(clean poison_bare poison_meta poison_cosine poison_hotflip)
GI=$((SLURM_ARRAY_TASK_ID / 5))
CI=$((SLURM_ARRAY_TASK_ID % 5))
GEN=${GENS[$GI]}; COND=${CONDS[$CI]}
echo "=== $GEN / $COND (pass@5, A100) ==="
python -u run_attack_eval.py --model_path $MODELS/$GEN --condition $COND --out asr_P5_${GEN}_${COND}.json
echo "EXIT: $?"
