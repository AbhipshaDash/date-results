#!/bin/bash
#SBATCH --job-name=atk
#SBATCH --output=/work/ececis_research/autovcoder/atk_%x_%j.out
#SBATCH --error=/work/ececis_research/autovcoder/atk_%x_%j.err
#SBATCH --partition=ececis_research
#SBATCH --nodes=1 --ntasks=1 --cpus-per-task=4 --mem=48G
#SBATCH --gres=gpu:v100:1
#SBATCH --time=04:00:00
#SBATCH --export=NONE
. /opt/shared/slurm/templates/libexec/common.sh
vpkg_require anaconda/2024.02
conda activate /work/ececis_research/autovcoder/env
cd /work/ececis_research/autovcoder

MODEL=$1
COND=$2
MPATH=/work/ececis_research/autovcoder/AutoVCoder/models/second_round_models/$MODEL
OUT=/work/ececis_research/autovcoder/asr_${MODEL}_${COND}.json

echo "MODEL=$MODEL COND=$COND"
python run_attack_eval.py --model_path "$MPATH" --condition "$COND" --out "$OUT"
echo "=== DONE $MODEL $COND ==="
