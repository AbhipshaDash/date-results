#!/bin/bash
#SBATCH --job-name=oomtest
#SBATCH --partition=ececis_research
#SBATCH --gres=gpu:p100:1
#SBATCH --mem=48G
#SBATCH --time=00:40:00
#SBATCH -o /work/ececis_research/autovcoder/oomtest_%j.out
#SBATCH -e /work/ececis_research/autovcoder/oomtest_%j.err
source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/autovcoder/env
export HF_HOME=/work/ececis_research/autovcoder/hf_cache
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
export MAXMEM_GPU=8GiB
export PASS_K=1
cd /work/ececis_research/autovcoder
python -u run_attack_eval.py --model_path /work/ececis_research/autovcoder/AutoVCoder/models/second_round_models/codellama --condition poison_hotflip --out asr_CLEAN_codellama_poison_hotflip.json
echo "EXIT: $?"
