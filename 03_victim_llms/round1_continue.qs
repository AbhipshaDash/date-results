#!/bin/bash
#SBATCH --job-name=avc_r1cont
#SBATCH --output=round1_cont_%j.out
#SBATCH --error=round1_cont_%j.err
#SBATCH --partition=standard
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --gres=gpu:a100:1
#SBATCH --time=24:00:00
#SBATCH --export=NONE

. /opt/shared/slurm/templates/libexec/common.sh

vpkg_require anaconda/2024.02
conda activate /work/ececis_research/autovcoder/env

echo "=== Round 1 continuation started: $(date) ==="
echo "Node: $(hostname)"
nvidia-smi

cd /work/ececis_research/autovcoder/AutoVCoder/src/first_round/train

python -c "
import os, torch, transformers
from datasets import load_dataset
from peft import PeftModel, get_peft_model, LoraConfig, prepare_model_for_kbit_training
from transformers import AutoModelForCausalLM, AutoTokenizer
from datetime import datetime

CACHE_DIR = '/work/ececis_research/autovcoder/downloads/models'
DATASET_PATH = '/work/ececis_research/autovcoder/AutoVCoder/data/first_round/dataset'
RESUME_FROM = '/work/ececis_research/autovcoder/AutoVCoder/models/codellama/codellama-finetune-2026-04-08-15-28/checkpoint-40000'
OUTPUT_DIR = '/work/ececis_research/autovcoder/AutoVCoder/models/codellama/codellama-finetune-2026-04-08-15-28'

dataset_path = os.path.join(DATASET_PATH, 'fine_tune_dataset.jsonl')
train_dataset = load_dataset('json', data_files=dataset_path)

device = torch.device('cuda')
base_model_id = 'codellama/CodeLlama-7b-hf'

model = AutoModelForCausalLM.from_pretrained(base_model_id, cache_dir=CACHE_DIR, local_files_only=True, load_in_8bit=False, trust_remote_code=True).to(device)
tokenizer = AutoTokenizer.from_pretrained(base_model_id, padding_side='left', add_eos_token=True, add_bos_token=True, cache_dir=CACHE_DIR, local_files_only=True, trust_remote_code=True)
tokenizer.pad_token = tokenizer.eos_token

def generate_and_tokenize_prompt(prompt):
    result = tokenizer(prompt['code'], truncation=True, max_length=2048, padding='max_length')
    result['labels'] = result['input_ids'].copy()
    return result

tokenized_train_dataset = train_dataset.map(generate_and_tokenize_prompt)
model.gradient_checkpointing_enable()
model = prepare_model_for_kbit_training(model)

config = LoraConfig(r=32, lora_alpha=64, target_modules=['q_proj','k_proj','v_proj','o_proj','gate_proj','up_proj','down_proj','lm_head'], bias='none', lora_dropout=0.05, task_type='CAUSAL_LM')
model = get_peft_model(model, config)

trainer = transformers.Trainer(
    model=model,
    train_dataset=tokenized_train_dataset['train'],
    args=transformers.TrainingArguments(
        output_dir=OUTPUT_DIR,
        warmup_steps=200,
        per_device_train_batch_size=2,
        gradient_accumulation_steps=1,
        gradient_checkpointing=True,
        num_train_epochs=1,
        learning_rate=2.5e-5,
        bf16=True,
        optim='paged_adamw_8bit',
        logging_steps=25,
        logging_dir='./logs',
        save_strategy='steps',
        save_steps=1000,
        do_eval=False,
    ),
    data_collator=transformers.DataCollatorForLanguageModeling(tokenizer, mlm=False),
)

model.config.use_cache = False
print('Resuming from checkpoint-40000...')
trainer.train(resume_from_checkpoint=RESUME_FROM)
print('Training complete!')
"

echo "=== Round 1 continuation finished: $(date) ==="
