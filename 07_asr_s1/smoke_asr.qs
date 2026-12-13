#!/bin/bash
#SBATCH --job-name=smoke_asr
#SBATCH --partition=ececis_research
#SBATCH --gres=gpu:p100:1
#SBATCH --mem=48G
#SBATCH --time=00:30:00
#SBATCH -o /work/ececis_research/autovcoder/smoke_asr_%j.out
#SBATCH -e /work/ececis_research/autovcoder/smoke_asr_%j.err
source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/autovcoder/env
export HF_HOME=/work/ececis_research/autovcoder/hf_cache
cd /work/ececis_research/autovcoder
export MAXMEM_GPU=10GiB
python -u run_attack_eval.py --model_path /work/ececis_research/autovcoder/AutoVCoder/models/second_round_models/codellama --condition poison_hotflip --out asr_smoke_codellama_hotflip.json
echo "EXIT: $?"
