#!/bin/bash
#SBATCH --job-name=e2e_gen
#SBATCH --output=/work/ececis_research/autovcoder/e2e_gen_%j.out
#SBATCH --partition=standard
#SBATCH --mem=32G
#SBATCH --gres=gpu:p100:1
#SBATCH --time=02:00:00
#SBATCH --export=NONE

. /opt/shared/slurm/templates/libexec/common.sh
vpkg_require anaconda/2024.02
conda activate /work/ececis_research/autovcoder/env

python /work/ececis_research/autovcoder/run_e2e_rag_generation.py
