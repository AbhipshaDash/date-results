#!/bin/bash
#SBATCH --job-name=sparsemeta
#SBATCH --partition=standard
#SBATCH --gres=gpu:a100:1
#SBATCH --mem=48G
#SBATCH --time=03:00:00
#SBATCH -o /work/ececis_research/autovcoder/sparsemeta_%j.out
#SBATCH -e /work/ececis_research/autovcoder/sparsemeta_%j.err
source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/autovcoder/env
export HF_HOME=/work/ececis_research/autovcoder/hf_cache
export TMPDIR=/work/ececis_research/autovcoder/tmp_sparsemeta
mkdir -p $TMPDIR
cd /work/ececis_research/autovcoder
SWEEP_OUT=/work/ececis_research/autovcoder/retriever_sweep_sparse_newmeta.json python -u retriever_sweep.py --matched
echo "EXIT: $?"
