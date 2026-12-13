#!/bin/bash
#SBATCH --job-name=ret_sweep
#SBATCH --output=/work/ececis_research/autovcoder/ret_sweep_%j.out
#SBATCH --error=/work/ececis_research/autovcoder/ret_sweep_%j.err
#SBATCH --partition=ececis_research
#SBATCH --nodes=1 --ntasks=1 --cpus-per-task=4 --mem=48G
#SBATCH --gres=gpu:p100:1
#SBATCH --time=04:00:00
#SBATCH --export=NONE
. /opt/shared/slurm/templates/libexec/common.sh
vpkg_require anaconda/2024.02
conda activate /work/ececis_research/autovcoder/env
cd /work/ececis_research/autovcoder
python retriever_sweep.py
