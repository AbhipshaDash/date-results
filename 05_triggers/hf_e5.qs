#!/bin/bash
#SBATCH --job-name=hf_e5
#SBATCH --partition=ececis_research
#SBATCH --gres=gpu:p100:1
#SBATCH --mem=32G
#SBATCH --time=06:00:00
#SBATCH -o /work/ececis_research/autovcoder/hf_e5_%j.out
#SBATCH -e /work/ececis_research/autovcoder/hf_e5_%j.err
source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/autovcoder/env
export HF_HOME=/work/ececis_research/autovcoder/hf_cache
cd /work/ececis_research/autovcoder
python pat_hotflip_4omini.py --retriever intfloat/e5-large-v2 --out pat_hotflip_e5_results.json
echo "EXIT: $?"
