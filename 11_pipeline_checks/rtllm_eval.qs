#!/bin/bash
#SBATCH --job-name=rtllm_eval
#SBATCH --output=/work/ececis_research/autovcoder/rtllm_eval_%j.out
#SBATCH --error=/work/ececis_research/autovcoder/rtllm_eval_%j.err
#SBATCH --partition=standard
#SBATCH --account=ececis_research
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=48G
#SBATCH --gres=gpu:a40:1
#SBATCH --time=06:00:00
#SBATCH --export=NONE

. /opt/shared/slurm/templates/libexec/common.sh
vpkg_require anaconda/2024.02
conda activate /work/ececis_research/autovcoder/env

python /work/ececis_research/autovcoder/run_rtllm_eval.py
