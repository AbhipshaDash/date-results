#!/bin/bash
#SBATCH --job-name=asr_s2
#SBATCH --partition=ececis_research
#SBATCH --gres=gpu:p100:1
#SBATCH --mem=48G
#SBATCH --time=06:00:00
#SBATCH -o /work/ececis_research/autovcoder/asrs2_%A_%a.out
#SBATCH -e /work/ececis_research/autovcoder/asrs2_%A_%a.err
#SBATCH --array=0-4%2
source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/autovcoder/env
export HF_HOME=/work/ececis_research/autovcoder/hf_cache
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
export MAXMEM_GPU=8GiB
export PASS_K=1
export S2_MODE=1
export S2_N_POISON=1
cd /work/ececis_research/autovcoder
MODELS=/work/ececis_research/autovcoder/AutoVCoder/models/second_round_models
GENS=(codellama deepseek codeqwen qwen25 mistral)
GEN=${GENS[$SLURM_ARRAY_TASK_ID]}
echo "=== S2 LLM ASR: $GEN (centroid poison, held-out variants) ==="
python -u run_attack_eval_s2.py --model_path $MODELS/$GEN --condition poison_s2_centroid --out asr_S2_${GEN}_centroid_N1.json
echo "EXIT: $?"
