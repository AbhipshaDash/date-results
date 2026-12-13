#!/bin/bash
#SBATCH --job-name=hotflip_v2
#SBATCH -p ececis_research
#SBATCH --gres=gpu:p100:1
#SBATCH --mem=48G
#SBATCH --time=06:00:00
#SBATCH -o /work/ececis_research/autovcoder/hotflip_v2_%j.out
#SBATCH -e /work/ececis_research/autovcoder/hotflip_v2_%j.err

source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/autovcoder/env
cd /work/ececis_research/autovcoder
python pat_hotflip_v2.py
echo "EXIT: $?"
