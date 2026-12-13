#!/bin/bash
#SBATCH --job-name=avc_rag
#SBATCH --output=rag_train_%j.out
#SBATCH --error=rag_train_%j.err
#SBATCH --partition=standard
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --gres=gpu:p100:1
#SBATCH --time=02:00:00
#SBATCH --export=NONE

. /opt/shared/slurm/templates/libexec/common.sh

vpkg_require anaconda/2024.02
conda activate /work/ececis_research/autovcoder/env

echo "=== RAG Training started: $(date) ==="
nvidia-smi

cd /work/ececis_research/autovcoder/AutoVCoder/src/rag/train

python train_retriever_simple.py

echo "=== RAG Training finished: $(date) ==="
echo ""
echo "=== Evaluation ==="

python eval_retriever.py \
    --model_path /work/ececis_research/autovcoder/AutoVCoder/src/rag/train/retriever_output \
    --base_model BAAI/bge-m3 \
    --val_path ./data/val.jsonl \
    --k 10

echo "=== All done: $(date) ==="
