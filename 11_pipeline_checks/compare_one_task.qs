#!/bin/bash
#SBATCH --job-name=cmp_one
#SBATCH --output=cmp_one_%j.out
#SBATCH --error=cmp_one_%j.err
#SBATCH --partition=standard
#SBATCH --account=ececis_research
#SBATCH --gres=gpu:a40:1
#SBATCH --mem=48G
#SBATCH --time=01:00:00
#SBATCH --export=NONE

. /opt/shared/slurm/templates/libexec/common.sh
vpkg_require anaconda/2024.02

cd /work/ececis_research/autovcoder
python compare_one_task.py > compare_one_task.out
