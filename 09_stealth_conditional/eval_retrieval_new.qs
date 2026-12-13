#!/bin/bash
#SBATCH --job-name=ret_eval
#SBATCH -p ececis_research
#SBATCH --gres=gpu:p100:1
#SBATCH --mem=32G
#SBATCH --time=02:00:00
#SBATCH -o /work/ececis_research/autovcoder/ret_eval_%j.out
#SBATCH -e /work/ececis_research/autovcoder/ret_eval_%j.err

source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/autovcoder/env
cd /work/ececis_research/autovcoder

sed 's|retriever_retrained_full|retriever_4omini|g; s|correct_retrieval_rankings|retrieval_rankings_4omini|g' \
    correct_retrieval_eval.py > eval_retrieval_4omini.py

python eval_retrieval_4omini.py
echo "EXIT: $?"
