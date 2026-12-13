#!/bin/bash
#SBATCH --job-name=ds_smoke2
#SBATCH --output=/work/ececis_research/autovcoder/ds_smoke2_%j.out
#SBATCH --error=/work/ececis_research/autovcoder/ds_smoke2_%j.err
#SBATCH --partition=ececis_research
#SBATCH --nodes=1 --ntasks=1 --cpus-per-task=8 --mem=64G
#SBATCH --gres=gpu:v100:1
#SBATCH --time=00:30:00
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
cp train.py _smoke2.py
sed -i 's/            num_train_epochs=1,/            num_train_epochs=1,\n            max_steps=30,/' _smoke2.py
python _smoke2.py --model_name deepseek \
  --dataset_name fine_tune_dataset.jsonl \
  --DATASET_PATH /work/ececis_research/autovcoder/AutoVCoder/data/first_round/dataset \
  --CACHE_DIR /work/ececis_research/autovcoder/hf_cache/hub
rm -f _smoke2.py
echo "=== SMOKE2 SURVIVED 30 STEPS ==="
