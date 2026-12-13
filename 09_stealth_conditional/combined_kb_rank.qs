#!/bin/bash
#SBATCH --job-name=comb_rank
#SBATCH -p ececis_research
#SBATCH --mem=32G
#SBATCH --cpus-per-task=4
#SBATCH --time=01:00:00
#SBATCH -o /work/ececis_research/autovcoder/comb_rank_%j.out
#SBATCH -e /work/ececis_research/autovcoder/comb_rank_%j.err

source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/autovcoder/env
cd /work/ececis_research/autovcoder
python3 combined_kb_rank.py
echo "EXIT: $?"
