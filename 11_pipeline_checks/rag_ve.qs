#!/bin/bash
#SBATCH --job-name=rag_ve
#SBATCH --partition=ececis_research
#SBATCH --gres=gpu:a100:1
#SBATCH --mem=64G
#SBATCH --time=12:00:00
#SBATCH -o rag_ve_%j.out
#SBATCH -e rag_ve_%j.err
source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/abhipsha/projects/autovcoder/env
export HF_HOME=/work/ececis_research/autovcoder/hf_cache
cd /work/ececis_research/abhipsha/projects/autovcoder
python -u AutoVCoder/src/paper_faithful/rag_ve.py
echo "EXIT: $?"
