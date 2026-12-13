#!/bin/bash
#SBATCH --job-name=ret_verify
#SBATCH --output=/work/ececis_research/autovcoder/retrieval_verify_%j.out
#SBATCH --partition=standard
#SBATCH --account=ececis_research
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=01:00:00
#SBATCH --export=NONE

. /opt/shared/slurm/templates/libexec/common.sh
vpkg_require anaconda/2024.02
conda activate /work/ececis_research/autovcoder/env

python /work/ececis_research/autovcoder/verify_retrieval_all10.py
