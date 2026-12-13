#!/bin/bash
#SBATCH --job-name=q25_mr2
#SBATCH --output=/work/ececis_research/autovcoder/q25_mr2_%j.out
#SBATCH --error=/work/ececis_research/autovcoder/q25_mr2_%j.err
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
cd /work/ececis_research/autovcoder/AutoVCoder/src/second_round/train
CKPT=$(ls -dt /work/ececis_research/autovcoder/AutoVCoder/models/qwen25/qwen25-finetune-r2-*/checkpoint-* 2>/dev/null | head -1)
echo "Using round-2 checkpoint: $CKPT"
mkdir -p /work/ececis_research/autovcoder/AutoVCoder/models/second_round_models/qwen25
python save_lora_model.py --model_name qwen25 \
  --peft_model_id "$CKPT" \
  --output_path /work/ececis_research/autovcoder/AutoVCoder/models/second_round_models/qwen25 \
  --CACHE_DIR /work/ececis_research/autovcoder/AutoVCoder/models/first_round_models
echo "=== QW MERGE R2 DONE ==="
