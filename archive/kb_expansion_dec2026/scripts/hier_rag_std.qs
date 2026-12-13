#!/bin/bash
#SBATCH --job-name=hrag
#SBATCH --partition=standard
#SBATCH --requeue
#SBATCH --gres=gpu:a100:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=24:00:00
#SBATCH -o /work/ececis_research/abhipsha/autovcoder/kb_expanded/logs/hrag_%x_%j.out
#SBATCH -e /work/ececis_research/abhipsha/autovcoder/kb_expanded/logs/hrag_%x_%j.err
# usage: sbatch -J hrag_<kb> --export=ALL,KB=<kb> hier_rag.qs
source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/abhipsha/autovcoder/env
export HF_HOME=/work/ececis_research/autovcoder/hf_cache
cd /work/ececis_research/abhipsha/autovcoder
python -u kb_expanded/scripts/hier_probe_rag.py --kb "$KB" $EXTRA --retrieve --generate --score
echo "EXIT: $?"
