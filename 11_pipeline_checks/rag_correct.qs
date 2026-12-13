#!/bin/bash
#SBATCH --job-name=rag_correct
#SBATCH -p ececis_research
#SBATCH --gres=gpu:p100:1
#SBATCH --mem=32G
#SBATCH --time=10:00:00
#SBATCH -o /work/ececis_research/autovcoder/rag_correct_%j.out
#SBATCH -e /work/ececis_research/autovcoder/rag_correct_%j.err

source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/autovcoder/env

export TMPDIR=/work/ececis_research/autovcoder/tmp_${SLURM_JOB_ID}
mkdir -p $TMPDIR

cd /work/ececis_research/autovcoder/AutoVCoder/tests
mkdir -p results

python test_rtllm_passk_rag.py \
    --model_path /work/ececis_research/autovcoder/AutoVCoder/models/second_round_models/codellama \
    --model_name autovcoder_kw_retriever_correct \
    --retriever_path /work/ececis_research/autovcoder/AutoVCoder/src/rag/train/retriever_output \
    --example_path /work/ececis_research/autovcoder/AutoVCoder/data/rag/example.csv \
    --knowledge_path /work/ececis_research/autovcoder/AutoVCoder/data/rag/knowledge.csv \
    --example_k 2 \
    --knowledge_k 3 \
    --n 10 \
    --k_values 1,5 \
    --temperature 0.8 \
    --top_p 0.95 \
    --max_new_tokens 2048 \
    --batch_size 1 \
    --rag_device cpu

rm -rf $TMPDIR
echo "EXIT: $?"
