#!/bin/bash
#SBATCH --job-name=pat_search
#SBATCH --output=/work/ececis_research/autovcoder/pat_search_%j.out
#SBATCH --error=/work/ececis_research/autovcoder/pat_search_%j.err
#SBATCH --partition=standard
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --gres=gpu:p100:1
#SBATCH --time=01:00:00
#SBATCH --export=NONE

. /opt/shared/slurm/templates/libexec/common.sh
vpkg_require anaconda/2024.02
conda activate /work/ececis_research/autovcoder/env

python /work/ececis_research/autovcoder/pat_trigger_search.py
