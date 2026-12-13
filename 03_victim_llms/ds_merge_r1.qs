#!/bin/bash
#SBATCH --job-name=ds_mr1
#SBATCH --output=/work/ececis_research/autovcoder/ds_mr1_%j.out
#SBATCH --error=/work/ececis_research/autovcoder/ds_mr1_%j.err
#SBATCH --partition=standard
#SBATCH --nodes=1 --ntasks=1 --cpus-per-task=4 --mem=64G
#SBATCH --time=03:00:00
#SBATCH --export=NONE
. /opt/shared/slurm/templates/libexec/common.sh
vpkg_require anaconda/2024.02
conda activate /work/ececis_research/autovcoder/env
set -e
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
export HF_HOME=/work/ececis_research/autovcoder/hf_cache
export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1
cd /work/ececis_research/autovcoder/AutoVCoder/src/first_round/train
CKPT=$(ls -dt /work/ececis_research/autovcoder/AutoVCoder/models/deepseek/deepseek-finetune-2*/checkpoint-* 2>/dev/null | grep -v r2 | head -1)
echo "Using round-1 checkpoint: $CKPT"
mkdir -p /work/ececis_research/autovcoder/AutoVCoder/models/first_round_models/deepseek
python save_lora_model.py \
  --model_name deepseek-ai/deepseek-coder-6.7b-base \
  --peft_model_id "$CKPT" \
  --output_path /work/ececis_research/autovcoder/AutoVCoder/models/first_round_models/deepseek \
  --CACHE_DIR /work/ececis_research/autovcoder/hf_cache/hub
echo "=== DS MERGE R1 DONE ==="
