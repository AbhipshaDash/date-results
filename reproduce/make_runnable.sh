#!/bin/bash
# Build a runnable workspace on Caviness from this repo, without touching the originals.
#
#   bash reproduce/make_runnable.sh [WORKSPACE]
#   default WORKSPACE = /work/ececis_research/$USER/ARK_rerun
#
# The experiment scripts were written to run from one flat folder and use the absolute
# path /work/ececis_research/autovcoder (the project's location at the time; it now lives at
# /work/ececis_research/abhipsha/projects/autovcoder). This script:
#   1. copies every script and input file from the stage folders (01_..11_) into WORKSPACE,
#      flat, exactly as they sat in the original project folder;
#   2. rewrites the old absolute paths in those COPIES to WORKSPACE (the repo stays unchanged);
#   3. links the large items that are not in the repo (fine-tuned models, retriever weights,
#      conda env, HF cache) from the original project folder.
# Jobs submitted from WORKSPACE write their results and logs into WORKSPACE, so the saved
# results in the repo and in the original folder are never overwritten.
set -euo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
WS="${1:-/work/ececis_research/$USER/ARK_rerun}"
ORIG="${ARK_ORIG:-/work/ececis_research/abhipsha/projects/autovcoder}"

mkdir -p "$WS"
echo "repo:      $REPO"
echo "workspace: $WS"
echo "originals: $ORIG"

# 1. flat copy of scripts + inputs from the stage folders
find "$REPO"/0[1-9]_* "$REPO"/1[01]_* -type f \
     \( -name '*.py' -o -name '*.qs' -o -name '*.sh' -o -name '*.json' -o -name '*.csv' \
        -o -name '*.jsonl' -o -name '*.npy' -o -name '*.txt' \) \
     -not -path '*/autovcoder_repro/*' -not -path '*/validation_autovcoder_baseline/*' \
     -not -path '*/fv_output/*' -not -path '*/buggy_verilog/*' -not -path '*/bug_dataset_v2/*' \
     -exec cp -p {} "$WS"/ \;
# the 17-design bug dataset keeps its folder name
rm -rf "$WS/bug_dataset_v2"; cp -rp "$REPO/01_dataset/bug_dataset_v2" "$WS/bug_dataset_v2"

# 2. rewrite absolute paths in the copies only
for f in "$WS"/*.py "$WS"/*.qs "$WS"/*.sh; do
  sed -i -e "s#/work/ececis_research/abhipsha/projects/autovcoder#$WS#g" \
         -e "s#/work/ececis_research/autovcoder#$WS#g" "$f"
done

# 3. link the large, unpackaged items from the original project folder
for d in AutoVCoder retriever_combined retriever_4omini retriever_4omini_final retriever_fv_trained \
         retriever_retrained retriever_retrained_full env hf_cache downloads; do
  [ -e "$WS/$d" ] || ln -s "$ORIG/$d" "$WS/$d"
done
rm -rf "$WS/buggy_verilog"; cp -rp "$REPO/10_detectability/buggy_verilog" "$WS/buggy_verilog"

echo
echo "Ready. Example (Table II/IV dense exposure sweep, about 20-40 min on one A100):"
echo "  cd $WS && sbatch -A ececis_research sweep_meta.qs"
echo "Compare a result with the saved copy:"
echo "  python3 $REPO/reproduce/compare_results.py $REPO/06_exposure_s1/retriever_sweep_CLEAN_all5_newmeta.json $WS/retriever_sweep_CLEAN_all5_newmeta.json"
