#!/bin/bash
#SBATCH --job-name=hotflip_4omini
#SBATCH -p ececis_research
#SBATCH --gres=gpu:p100:1
#SBATCH --mem=32G
#SBATCH --time=03:00:00
#SBATCH -o /work/ececis_research/autovcoder/hotflip_4omini_%j.out
#SBATCH -e /work/ececis_research/autovcoder/hotflip_4omini_%j.err

source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/autovcoder/env
cd /work/ececis_research/autovcoder
python pat_hotflip_4omini.py
echo "EXIT: $?"
