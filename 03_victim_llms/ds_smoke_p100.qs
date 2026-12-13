#!/bin/bash
#SBATCH --job-name=ds_smoke
#SBATCH --output=ds_smoke_%j.out
#SBATCH --error=ds_smoke_%j.err
#SBATCH --partition=ececis_research
#SBATCH --nodes=1 --ntasks=1 --cpus-per-task=8 --mem=64G
#SBATCH --gres=gpu:p100:1
#SBATCH --time=00:30:00
#SBATCH --export=NONE
. /opt/shared/slurm/templates/libexec/common.sh
vpkg_require anaconda/2024.02
conda activate /work/ececis_research/autovcoder/env
cd /work/ececis_research/autovcoder/AutoVCoder/src/first_round/train
cp train.py _smoke_train.py
sed -i 's/            num_train_epochs=1,/            num_train_epochs=1,\n            max_steps=50,/' _smoke_train.py
python _smoke_train.py --model_name deepseek \
  --dataset_name fine_tune_dataset.jsonl \
  --DATASET_PATH /work/ececis_research/autovcoder/AutoVCoder/data/first_round/dataset \
  --CACHE_DIR /work/ececis_research/autovcoder/downloads/models
rm -f _smoke_train.py
echo "=== SMOKE DONE ==="
