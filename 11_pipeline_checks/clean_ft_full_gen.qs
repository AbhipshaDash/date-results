#!/bin/bash
#SBATCH --job-name=clean_ft_full
#SBATCH --output=/work/ececis_research/autovcoder/clean_ft_full_%j.out
#SBATCH --partition=standard
#SBATCH --mem=32G
#SBATCH --gres=gpu:p100:1
#SBATCH --time=02:00:00
#SBATCH --export=NONE

. /opt/shared/slurm/templates/libexec/common.sh
vpkg_require anaconda/2024.02
conda activate /work/ececis_research/autovcoder/env

python /work/ececis_research/autovcoder/run_clean_gen_finetuned.py
