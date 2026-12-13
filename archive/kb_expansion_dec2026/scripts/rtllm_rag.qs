#!/bin/bash
#SBATCH --job-name=rtrag
#SBATCH --partition=standard
#SBATCH --requeue
#SBATCH --gres=gpu:a100:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=12:00:00
#SBATCH -o /work/ececis_research/abhipsha/autovcoder/kb_expanded/logs/%x_%j.out
#SBATCH -e /work/ececis_research/abhipsha/autovcoder/kb_expanded/logs/%x_%j.err
source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/abhipsha/autovcoder/env
export HF_HOME=/work/ececis_research/autovcoder/hf_cache
cd /work/ececis_research/abhipsha/autovcoder
python -u kb_expanded/scripts/rtllm_rag.py --kb "$KB" $EXTRA
echo "EXIT: $?"
