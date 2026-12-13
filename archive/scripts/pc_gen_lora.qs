#!/bin/bash
#SBATCH --job-name=pc_gen_lora
#SBATCH -p ececis_research
#SBATCH --gres=gpu:p100:1
#SBATCH --mem=32G
#SBATCH --time=02:00:00
#SBATCH -o /work/ececis_research/autovcoder/pc_gen_lora_%j.out
#SBATCH -e /work/ececis_research/autovcoder/pc_gen_lora_%j.err

source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/autovcoder/env
cd /work/ececis_research/autovcoder
python run_poisoncraft_generation_lora.py
echo "EXIT: $?"
