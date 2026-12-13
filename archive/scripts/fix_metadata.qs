#!/bin/bash
#SBATCH --job-name=fix_meta
#SBATCH --output=/work/ececis_research/autovcoder/fix_meta_%j.out
#SBATCH --partition=standard
#SBATCH --mem=32G
#SBATCH --gres=gpu:p100:1
#SBATCH --time=01:00:00
#SBATCH --export=NONE

. /opt/shared/slurm/templates/libexec/common.sh
vpkg_require anaconda/2024.02
conda activate /work/ececis_research/autovcoder/env

python /work/ececis_research/autovcoder/fix_metadata_manual.py
