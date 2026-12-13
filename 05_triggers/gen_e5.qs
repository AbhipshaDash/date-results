#!/bin/bash
#SBATCH --job-name=gen_e5
#SBATCH --partition=ececis_research
#SBATCH --gres=gpu:p100:1
#SBATCH --mem=32G
#SBATCH --time=03:00:00
#SBATCH -o /work/ececis_research/autovcoder/gen_e5_%j.out
#SBATCH -e /work/ececis_research/autovcoder/gen_e5_%j.err
source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/autovcoder/env
export HF_HOME=/work/ececis_research/autovcoder/hf_cache
export RETR_PATH=intfloat/e5-large-v2
export OUT_PATH=/work/ececis_research/autovcoder/pat_hotflip_v2_17_e5.json
cd /work/ececis_research/autovcoder
python gen_triggers_17.py
echo "EXIT: $?"
