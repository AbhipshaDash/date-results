#!/bin/bash
#SBATCH --job-name=greedy2
#SBATCH --partition=ececis_research
#SBATCH --gres=gpu:p100:1
#SBATCH --mem=32G
#SBATCH --time=10:00:00
#SBATCH -o /work/ececis_research/autovcoder/greedy2_%j.out
#SBATCH -e /work/ececis_research/autovcoder/greedy2_%j.err
source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/autovcoder/env
export HF_HOME=/work/ececis_research/autovcoder/hf_cache
export N_CAND=1500
export N_TOKENS=15
cd /work/ececis_research/autovcoder
RETR_PATH=$PWD/retriever_combined OUT_PATH=$PWD/pat_cosine_greedy_fv.json python -u gen_greedy2.py
RETR_PATH=BAAI/bge-m3 OUT_PATH=$PWD/pat_cosine_greedy_bge.json python -u gen_greedy2.py
RETR_PATH=intfloat/e5-large-v2 OUT_PATH=$PWD/pat_cosine_greedy_e5.json python -u gen_greedy2.py
echo "EXIT: $?"
