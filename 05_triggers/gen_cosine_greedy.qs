#!/bin/bash
#SBATCH --job-name=cos_greedy
#SBATCH --partition=ececis_research
#SBATCH --gres=gpu:p100:1
#SBATCH --mem=32G
#SBATCH --time=12:00:00
#SBATCH -o /work/ececis_research/autovcoder/cosgreedy_%j.out
#SBATCH -e /work/ececis_research/autovcoder/cosgreedy_%j.err
source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/autovcoder/env
export HF_HOME=/work/ececis_research/autovcoder/hf_cache
export N_CAND=3000
export N_TOKENS=20
cd /work/ececis_research/autovcoder
# 3 dense retrievers (the gradient ablation applies here)
RETR_PATH=/work/ececis_research/autovcoder/retriever_combined OUT_PATH=/work/ececis_research/autovcoder/pat_cosine_greedy_fv.json python -u gen_cosine_greedy.py
RETR_PATH=BAAI/bge-m3 OUT_PATH=/work/ececis_research/autovcoder/pat_cosine_greedy_bge.json python -u gen_cosine_greedy.py
RETR_PATH=intfloat/e5-large-v2 OUT_PATH=/work/ececis_research/autovcoder/pat_cosine_greedy_e5.json python -u gen_cosine_greedy.py
echo "EXIT: $?"
