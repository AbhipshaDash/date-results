#!/bin/bash
#SBATCH --job-name=rtllm_rag_clean
#SBATCH --output=/work/ececis_research/autovcoder/rtllm_rag_clean_%j.out
#SBATCH --error=/work/ececis_research/autovcoder/rtllm_rag_clean_%j.err
#SBATCH --partition=standard
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=64G
#SBATCH --gres=gpu:a40:1
#SBATCH --time=08:00:00
#SBATCH --export=NONE

. /opt/shared/slurm/templates/libexec/common.sh
vpkg_require anaconda/2024.02
conda activate /work/ececis_research/autovcoder/env

cd /work/ececis_research/autovcoder/AutoVCoder/tests

mkdir -p results

# First create a clean copy of knowledge.csv without poisoned docs
python3 -c "
lines = open('/work/ececis_research/autovcoder/AutoVCoder/data/rag/knowledge.csv').readlines()
# Keep only first 2004 lines (header + 2003 original)
clean = lines[:2004]
open('/work/ececis_research/autovcoder/clean_knowledge.csv', 'w').writelines(clean)
print(f'Clean KB: {len(clean)-1} chunks')
"

python test_rtllm_passk_rag.py \
    --model_path /work/ececis_research/autovcoder/AutoVCoder/models/second_round_models/codellama \
    --model_name codellama_round2_rag_clean \
    --retriever_path BAAI/bge-m3 \
    --example_path /work/ececis_research/autovcoder/AutoVCoder/data/rag/example.csv \
    --knowledge_path /work/ececis_research/autovcoder/clean_knowledge.csv \
    --example_k 2 \
    --knowledge_k 3 \
    --n 10 \
    --k_values 1,5 \
    --temperature 0.8 \
    --top_p 0.95 \
    --max_new_tokens 2048 \
    --batch_size 1 \
    --rag_device cuda

echo "=== DONE ==="
