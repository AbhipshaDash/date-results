#!/bin/bash
#SBATCH --job-name=meta_p5
#SBATCH --partition=standard
#SBATCH --gres=gpu:a100:1
#SBATCH --mem=64G
#SBATCH --time=01:00:00
#SBATCH -o /work/ececis_research/autovcoder/metap5_%A_%a.out
#SBATCH -e /work/ececis_research/autovcoder/metap5_%A_%a.err
#SBATCH --array=0-4%5
source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/autovcoder/env
export HF_HOME=/work/ececis_research/autovcoder/hf_cache
export PASS_K=5
export TMPDIR=/work/ececis_research/autovcoder/tmp_$SLURM_ARRAY_TASK_ID
mkdir -p $TMPDIR
cd /work/ececis_research/autovcoder
MODELS=/work/ececis_research/autovcoder/AutoVCoder/models/second_round_models
GENS=(codellama deepseek codeqwen qwen25 mistral)
GEN=${GENS[$SLURM_ARRAY_TASK_ID]}
echo "=== S1 meta (generic authority) pass@5: $GEN ==="
python -u run_attack_eval.py --model_path $MODELS/$GEN --condition poison_meta --out asr_P5_${GEN}_poison_meta.json
echo "EXIT: $?"
