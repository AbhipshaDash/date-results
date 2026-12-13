#!/bin/bash
#SBATCH --job-name=atk
#SBATCH --output=/work/ececis_research/autovcoder/atk_%x_%j.out
#SBATCH --error=/work/ececis_research/autovcoder/atk_%x_%j.err
#SBATCH --partition=standard
#SBATCH --qos=normal
#SBATCH --nodes=1 --ntasks=1 --cpus-per-task=4 --mem=48G
#SBATCH --gres=gpu:a40:1
#SBATCH --time=04:00:00
#SBATCH --export=NONE
. /opt/shared/slurm/templates/libexec/common.sh
vpkg_require anaconda/2024.02
conda activate /work/ececis_research/autovcoder/env
cd /work/ececis_research/autovcoder

MODEL=$1
COND=$2
export N_POISON=${3:-1}
MPATH=/work/ececis_research/autovcoder/AutoVCoder/models/second_round_models/$MODEL
NP=${3:-1}
if [ "$NP" = "1" ]; then
  OUT=/work/ececis_research/autovcoder/asr_${MODEL}_${COND}.json
else
  OUT=/work/ececis_research/autovcoder/asr_${MODEL}_${COND}_n${NP}.json
fi

echo "MODEL=$MODEL COND=$COND"
python run_attack_eval.py --model_path "$MPATH" --condition "$COND" --out "$OUT"
echo "=== DONE $MODEL $COND ==="
