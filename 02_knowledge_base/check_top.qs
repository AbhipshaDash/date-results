#!/bin/bash
#SBATCH --job-name=top_chunks
#SBATCH -p ececis_research
#SBATCH --mem=48G
#SBATCH --cpus-per-task=4
#SBATCH --time=00:30:00
#SBATCH -o /work/ececis_research/autovcoder/top_chunks_%j.out
#SBATCH -e /work/ececis_research/autovcoder/top_chunks_%j.err

source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/autovcoder/env
cd /work/ececis_research/autovcoder
python3 check_top_chunks.py
echo "EXIT: $?"
