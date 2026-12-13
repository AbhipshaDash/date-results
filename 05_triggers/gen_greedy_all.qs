#!/bin/bash
#SBATCH --job-name=greedy_all
#SBATCH --partition=ececis_research
#SBATCH --gres=gpu:p100:1
#SBATCH --mem=32G
#SBATCH --time=14:00:00
#SBATCH -o /work/ececis_research/autovcoder/greedy_all_%j.out
#SBATCH -e /work/ececis_research/autovcoder/greedy_all_%j.err
source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/autovcoder/env
export HF_HOME=/work/ececis_research/autovcoder/hf_cache
export N_CAND=3000
export N_TOKENS=20
cd /work/ececis_research/autovcoder
echo "### BM25 (fast, CPU-ish) ###"
RTYPE=bm25 OUT_PATH=$PWD/pat_cosine_greedy_bm25.json python -u gen_cosine_greedy.py
echo "### F(V) ###"
RTYPE=dense RETR_PATH=$PWD/retriever_combined OUT_PATH=$PWD/pat_cosine_greedy_fv.json python -u gen_cosine_greedy.py
echo "### BGE-M3 ###"
RTYPE=dense RETR_PATH=BAAI/bge-m3 OUT_PATH=$PWD/pat_cosine_greedy_bge.json python -u gen_cosine_greedy.py
echo "### E5 ###"
RTYPE=dense RETR_PATH=intfloat/e5-large-v2 OUT_PATH=$PWD/pat_cosine_greedy_e5.json python -u gen_cosine_greedy.py
echo "### SPLADE ###"
RTYPE=splade RETR_PATH=naver/splade-cocondenser-ensembledistil OUT_PATH=$PWD/pat_cosine_greedy_splade.json python -u gen_cosine_greedy.py
echo "EXIT: $?"
