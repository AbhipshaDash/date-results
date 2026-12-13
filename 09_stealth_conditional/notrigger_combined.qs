#!/bin/bash
#SBATCH --job-name=nt_comb
#SBATCH -p ececis_research
#SBATCH --mem=48G
#SBATCH --cpus-per-task=4
#SBATCH --time=01:00:00
#SBATCH -o /work/ececis_research/autovcoder/nt_comb_%j.out
#SBATCH -e /work/ececis_research/autovcoder/nt_comb_%j.err

source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/autovcoder/env
cd /work/ececis_research/autovcoder
python3 notrigger_combined_rank.py
echo "EXIT: $?"
