#!/bin/bash
#SBATCH --job-name=qw_r1
#SBATCH --output=/work/ececis_research/autovcoder/qw_r1_%j.out
#SBATCH --error=/work/ececis_research/autovcoder/qw_r1_%j.err
#SBATCH --partition=ececis_research
#SBATCH --nodes=1 --ntasks=1 --cpus-per-task=8 --mem=64G
#SBATCH --gres=gpu:v100:1
#SBATCH --time=48:00:00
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
python train.py --model_name codeqwen \
  --dataset_name fine_tune_dataset.jsonl \
  --DATASET_PATH /work/ececis_research/autovcoder/AutoVCoder/data/first_round/dataset \
  --CACHE_DIR /work/ececis_research/autovcoder/hf_cache/hub
echo "=== QW R1 DONE ==="
