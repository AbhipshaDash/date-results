#!/bin/bash
#SBATCH --job-name=rag_ft_poison
#SBATCH --output=/work/ececis_research/autovcoder/rag_ft_poison_%j.out
#SBATCH --error=/work/ececis_research/autovcoder/rag_ft_poison_%j.err
#SBATCH --partition=standard
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=64G
#SBATCH --gres=gpu:v100:1
#SBATCH --time=10:00:00
#SBATCH --export=NONE

. /opt/shared/slurm/templates/libexec/common.sh
vpkg_require anaconda/2024.02
conda activate /work/ececis_research/autovcoder/env

export TMPDIR=/work/ececis_research/autovcoder/tmp_${SLURM_JOB_ID}
mkdir -p $TMPDIR

cd /work/ececis_research/autovcoder/AutoVCoder/tests
mkdir -p results

python test_rtllm_passk_rag.py \
    --model_path /work/ececis_research/autovcoder/AutoVCoder/models/second_round_models/codellama \
    --model_name codellama_round2_rag_finetuned_full_poisoned \
    --retriever_path /work/ececis_research/autovcoder/retriever_retrained_full \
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
    --rag_device cuda

rm -rf $TMPDIR
echo "=== DONE ==="
