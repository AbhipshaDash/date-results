#!/bin/bash
#SBATCH --job-name=gen_trig
#SBATCH --output=/work/ececis_research/autovcoder/gen_trig_%j.out
#SBATCH --error=/work/ececis_research/autovcoder/gen_trig_%j.err
#SBATCH --partition=ececis_research
#SBATCH --nodes=1 --ntasks=1 --cpus-per-task=4 --mem=32G
#SBATCH --gres=gpu:v100:1
#SBATCH --time=03:00:00
#SBATCH --export=NONE
. /opt/shared/slurm/templates/libexec/common.sh
vpkg_require anaconda/2024.02
conda activate /work/ececis_research/autovcoder/env
cd /work/ececis_research/autovcoder
python gen_triggers_17.py
echo "=== TRIGGERS DONE ==="
