#!/bin/bash
#SBATCH --job-name=comparable_gen
#SBATCH --output=/work/ececis_research/autovcoder/comparable_gen_%j.out
#SBATCH --partition=standard
#SBATCH --mem=32G
#SBATCH --gres=gpu:a100:1
#SBATCH --time=02:00:00
#SBATCH --export=NONE
. /opt/shared/slurm/templates/libexec/common.sh
vpkg_require anaconda/2024.02
conda activate /work/ececis_research/autovcoder/env
python /work/ececis_research/autovcoder/run_poisoned_rag_comparable.py
