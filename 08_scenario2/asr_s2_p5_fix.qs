#!/bin/bash
#SBATCH --job-name=s2fix
#SBATCH --partition=standard
#SBATCH --gres=gpu:a100:1
#SBATCH --mem=64G
#SBATCH --time=01:00:00
#SBATCH -o /work/ececis_research/autovcoder/s2fix_%A_%a.out
#SBATCH -e /work/ececis_research/autovcoder/s2fix_%A_%a.err
#SBATCH --array=0-4%5
source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/autovcoder/env
export HF_HOME=/work/ececis_research/autovcoder/hf_cache
export PASS_K=5
export S2_MODE=1
export S2_N_POISON=1
export TMPDIR=/work/ececis_research/autovcoder/tmp_s2_$SLURM_ARRAY_TASK_ID
mkdir -p $TMPDIR
cd /work/ececis_research/autovcoder
MODELS=/work/ececis_research/autovcoder/AutoVCoder/models/second_round_models
GENS=(codellama deepseek codeqwen qwen25 mistral)
GEN=${GENS[$SLURM_ARRAY_TASK_ID]}
echo "=== S2 LLM pass@5 (TMPDIR fix): $GEN ==="
python -u run_attack_eval_s2.py --model_path $MODELS/$GEN --condition poison_s2_centroid --out asr_S2_P5_${GEN}_centroid_N1.json
echo "EXIT: $?"
