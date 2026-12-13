#!/bin/bash
#SBATCH --job-name=gen_var
#SBATCH --output=/work/ececis_research/autovcoder/gen_var_%j.out
#SBATCH --error=/work/ececis_research/autovcoder/gen_var_%j.err
#SBATCH --partition=standard
#SBATCH --qos=normal
#SBATCH --nodes=1 --ntasks=1 --cpus-per-task=4 --mem=32G
#SBATCH --gres=gpu:a40:1
#SBATCH --time=01:00:00
#SBATCH --export=NONE
. /opt/shared/slurm/templates/libexec/common.sh
vpkg_require anaconda/2024.02
conda activate /work/ececis_research/autovcoder/env
cd /work/ececis_research/autovcoder
python gen_query_variants.py
