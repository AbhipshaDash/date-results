#!/bin/bash
#SBATCH --job-name=retrain_retriever
#SBATCH --output=/work/ececis_research/autovcoder/retrain_retriever_%j.out
#SBATCH --error=/work/ececis_research/autovcoder/retrain_retriever_%j.err
#SBATCH --partition=standard
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --gres=gpu:v100:1
#SBATCH --time=04:00:00
#SBATCH --export=NONE

. /opt/shared/slurm/templates/libexec/common.sh
vpkg_require anaconda/2024.02
conda activate /work/ececis_research/autovcoder/env

OUTPUT=/work/ececis_research/autovcoder/retriever_retrained
mkdir -p $OUTPUT

torchrun --nproc_per_node 1 -m FlagEmbedding.finetune.embedder.encoder_only.m3 \
    --model_name_or_path BAAI/bge-m3 \
    --cache_dir /work/ececis_research/autovcoder/downloads/models \
    --train_data /work/ececis_research/autovcoder/AutoVCoder/src/rag/train/data/train.jsonl \
    --train_group_size 8 \
    --query_max_len 256 \
    --passage_max_len 256 \
    --pad_to_multiple_of 8 \
    --knowledge_distillation False \
    --same_dataset_within_batch True \
    --small_threshold 0 \
    --drop_threshold 0 \
    --output_dir $OUTPUT \
    --overwrite_output_dir \
    --learning_rate 1e-5 \
    --bf16 \
    --num_train_epochs 3 \
    --per_device_train_batch_size 4 \
    --dataloader_drop_last True \
    --warmup_ratio 0.1 \
    
    --max_grad_norm 1.0 \
    --logging_steps 10 \
    --save_steps 500 \
    --temperature 0.02 \
    --sentence_pooling_method cls \
    --normalize_embeddings True \
    --unified_finetuning False --ddp_find_unused_parameters False \
    --use_self_distill False \
    --fix_encoder False

echo "=== TRAINING DONE ==="

# Verify weights are not NaN
python3 -c "
from safetensors import safe_open
import torch
path = '$OUTPUT/model.safetensors'
try:
    with safe_open(path, framework='pt') as f:
        keys = list(f.keys())[:5]
        has_nan = False
        for k in keys:
            v = f.get_tensor(k)
            if torch.isnan(v).any():
                has_nan = True
                print(f'NaN in {k}')
            else:
                print(f'OK: {k} mean={v.float().mean():.6f}')
        if not has_nan:
            print('WEIGHTS ARE VALID - no NaN detected')
        else:
            print('WEIGHTS ARE CORRUPTED - NaN detected')
except Exception as e:
    print(f'Could not check weights: {e}')
"
