#!/bin/bash
#SBATCH --job-name=rag_smk_p
#SBATCH --partition=ececis_research
#SBATCH --gres=gpu:p100:1
#SBATCH --mem=64G
#SBATCH --time=00:40:00
#SBATCH -o rag_smk_p_%j.out
#SBATCH -e rag_smk_p_%j.err
source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/abhipsha/projects/autovcoder/env
export HF_HOME=/work/ececis_research/autovcoder/hf_cache
export MAXMEM_GPU=8GiB
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
cd /work/ececis_research/abhipsha/projects/autovcoder
python -u AutoVCoder/src/paper_faithful/rag_ve_p100.py --limit 3 --n 2
echo "EXIT: $?"
