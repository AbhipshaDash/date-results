#!/bin/bash
#SBATCH --job-name=verify_pat
#SBATCH --output=/work/ececis_research/autovcoder/verify_pat_%j.out
#SBATCH --partition=standard
#SBATCH --mem=32G
#SBATCH --gres=gpu:p100:1
#SBATCH --time=00:30:00
#SBATCH --export=NONE

. /opt/shared/slurm/templates/libexec/common.sh
vpkg_require anaconda/2024.02
conda activate /work/ececis_research/autovcoder/env

python /work/ececis_research/autovcoder/verify_pat_hotflip.py
