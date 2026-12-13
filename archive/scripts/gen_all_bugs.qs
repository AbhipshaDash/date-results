#!/bin/bash
#SBATCH --job-name=gen_all_bugs
#SBATCH --output=/work/ececis_research/autovcoder/gen_all_%j.out
#SBATCH --error=/work/ececis_research/autovcoder/gen_all_%j.err
#SBATCH --partition=standard
#SBATCH --mem=32G
#SBATCH --gres=gpu:p100:1
#SBATCH --time=03:00:00
#SBATCH --export=NONE

. /opt/shared/slurm/templates/libexec/common.sh
vpkg_require anaconda/2024.02
conda activate /work/ececis_research/autovcoder/env

python /work/ececis_research/autovcoder/run_generation_test.py
