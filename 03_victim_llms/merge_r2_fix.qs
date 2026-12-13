#!/bin/bash
#SBATCH --job-name=merge_r2
#SBATCH --output=merge_r2_fix_%j.out
#SBATCH --error=merge_r2_fix_%j.err
#SBATCH --partition=standard
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=64G
#SBATCH --time=02:00:00
#SBATCH --export=NONE

. /opt/shared/slurm/templates/libexec/common.sh

vpkg_require anaconda/2024.02
conda activate /work/ececis_research/autovcoder/env

echo "=== Round 2 merge started: $(date) ==="

python -c "
from peft import PeftModel
from transformers import AutoTokenizer, AutoModelForCausalLM

base_path = '/work/ececis_research/autovcoder/AutoVCoder/models/first_round_models/codellama'
lora_path = '/work/ececis_research/autovcoder/AutoVCoder/models/codellama/codellama-finetune-r2-2026-04-12-16-08/checkpoint-11279'
output_path = '/work/ececis_research/autovcoder/AutoVCoder/models/second_round_models/codellama'

print(f'Loading base model from {base_path}')
model = AutoModelForCausalLM.from_pretrained(base_path, load_in_8bit=False)
tokenizer = AutoTokenizer.from_pretrained(base_path)

print(f'Loading LoRA adapter from {lora_path}')
model = PeftModel.from_pretrained(model, lora_path)

print('Merging LoRA weights...')
model = model.merge_and_unload()

print(f'Saving to {output_path}')
model.save_pretrained(output_path)
tokenizer.save_pretrained(output_path)
print('Done!')
"

echo "=== Round 2 merge finished: $(date) ==="
