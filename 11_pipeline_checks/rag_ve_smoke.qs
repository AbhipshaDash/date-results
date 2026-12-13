#!/bin/bash
#SBATCH --job-name=rag_smoke
#SBATCH --partition=ececis_research
#SBATCH --gres=gpu:a100:1
#SBATCH --mem=48G
#SBATCH --time=00:30:00
#SBATCH -o rag_smoke_%j.out
#SBATCH -e rag_smoke_%j.err
source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/abhipsha/projects/autovcoder/env
export HF_HOME=/work/ececis_research/autovcoder/hf_cache
cd /work/ececis_research/abhipsha/projects/autovcoder
python -u AutoVCoder/src/paper_faithful/rag_ve.py --limit 3 --n 2
echo "EXIT: $?"
