#!/bin/bash
# fetch_weights.sh -- build your own copy of the ARK "originals" folder (everything that is
# too large for git), so the experiments can be re-run without access to the authors' folders.
#
#   bash reproduce/fetch_weights.sh DEST_DIR                      # everything (about 140 GB)
#   bash reproduce/fetch_weights.sh DEST_DIR codellama retriever_combined   # only these items
#
# Needs: the GitHub CLI (gh) logged in to an account with access to this repo (or GH_TOKEN
# exported), and about 300 GB free in DEST_DIR. Safe to re-run: finished items are skipped.
#
# DEST_DIR ends up with the layout reproduce/make_runnable.sh links to:
#   AutoVCoder/                    code + RAG data from upstream/AutoVCoder, plus
#   AutoVCoder/models/second_round_models/{codellama,deepseek,codeqwen,qwen25,mistral}
#   retriever_combined/            F(V) retriever
#   retriever_4omini/, retriever_4omini_final/, retriever_fv_trained/, retriever_retrained/, retriever_retrained_full/
#   downloads/models/              BGE-M3 at the snapshot the scripts use
#   hf_cache/                      empty; public models download into it on first use
#   env/                           you create this (command printed at the end)
# Then:  ARK_ORIG=DEST_DIR bash reproduce/make_runnable.sh WORKSPACE

set -euo pipefail
GH_REPO=AbhipshaDash/date-results
TAG=weights-v1
REPO="$(cd "$(dirname "$0")/.." && pwd)"
DEST=${1:?usage: bash reproduce/fetch_weights.sh DEST_DIR [ITEM ...]}
shift
GENERATORS="codellama deepseek codeqwen qwen25 mistral"
OTHERS="retriever_combined retriever_4omini retriever_4omini_final retriever_fv_trained retriever_retrained retriever_retrained_full"
WANT="${*:-$GENERATORS $OTHERS}"     # items to fetch (default: all)
BGE_REV=5617a9f61b028005a4858fdac845db406aefb181

command -v gh >/dev/null || { echo "Install the GitHub CLI first: https://cli.github.com"; exit 1; }
mkdir -p "$DEST/_parts" "$DEST/hf_cache" "$DEST/downloads/models"
DEST=$(cd "$DEST" && pwd)

# 1. AutoVCoder code, RAG data and tests (from this repo)
if [ ! -e "$DEST/.done_autovcoder_code" ]; then
  mkdir -p "$DEST/AutoVCoder"
  cp -rp "$REPO/upstream/AutoVCoder/." "$DEST/AutoVCoder/"
  touch "$DEST/.done_autovcoder_code"
  echo "AutoVCoder code copied"
fi

# 2. weights from the release
cd "$DEST/_parts"
gh release download "$TAG" -R "$GH_REPO" -p SHA256SUMS --clobber
for name in $WANT; do
  if [ -e "$DEST/.done_$name" ]; then echo "$name: already unpacked"; continue; fi
  if ! grep -q " $name\.tar\.part-" SHA256SUMS; then echo "$name: not in the release (skipped)"; continue; fi
  echo "== $name: downloading"
  gh release download "$TAG" -R "$GH_REPO" -p "$name.tar.part-*" --clobber
  echo "== $name: checking sha256"
  grep " $name\.tar\.part-" SHA256SUMS | sha256sum -c --quiet -
  case " $GENERATORS " in
    *" $name "*) target="$DEST/AutoVCoder/models/second_round_models" ;;
    *)           target="$DEST" ;;
  esac
  mkdir -p "$target"
  echo "== $name: unpacking into $target"
  cat "$name".tar.part-* | tar -xf - -C "$target"
  rm -f "$name".tar.part-*
  touch "$DEST/.done_$name"
done
cd "$DEST"

# 3. BGE-M3 at the pinned snapshot (some scripts load it from downloads/)
if [ ! -d "$DEST/downloads/models/models--BAAI--bge-m3/snapshots/$BGE_REV" ]; then
  if python3 -c "import huggingface_hub" 2>/dev/null; then
    python3 -c "from huggingface_hub import snapshot_download; snapshot_download('BAAI/bge-m3', revision='$BGE_REV', cache_dir='$DEST/downloads/models')" \
      && echo "BGE-M3 downloaded" || echo "BGE-M3 download failed; run step 3 again after creating the env"
  else
    echo "huggingface_hub not installed yet: after creating the env, re-run this script to fetch BGE-M3"
  fi
fi

cat <<EOF

Weights are in $DEST

Next steps:
1. Create the Python env inside it (Python 3.10, packages from the repo):
     conda create -y -p $DEST/env python=3.10
     $DEST/env/bin/pip install --extra-index-url https://download.pytorch.org/whl/cu121 -r $REPO/environment/pip_freeze.txt
     conda install -y -p $DEST/env -c conda-forge iverilog
   (If pip stops on a line pointing to a local path, delete that line from a copy of pip_freeze.txt and retry.)
2. Re-run this script once so it can fetch BGE-M3 with the new env:
     PATH=$DEST/env/bin:\$PATH bash $REPO/reproduce/fetch_weights.sh $DEST
3. Build the workspace against your copy and run jobs from it:
     ARK_ORIG=$DEST bash $REPO/reproduce/make_runnable.sh <WORKSPACE>
EOF
