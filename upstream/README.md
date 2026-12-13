# Upstream: AutoVCoder

AutoVCoder (github.com/sjtu-zhao-lab/AutoVCoder, commit 7cbf320, Dec 17 2024) as used in this project, including the local edits made while reconstructing it (training scripts, RAG pipeline, paper-faithful evaluators in `src/paper_faithful/`). Included: `src/` (except trained-model folders), `data/rag/` (example.csv), `tests/` (RTLLM tasks, testbenches, pass@k scripts), the two fine-tune datasets as `.tar.gz`, `results_paper/`. Model weights stay on Caviness.

## All other files

`AutoVCoder/`

Commands and inputs/outputs for every stage: [docs/PIPELINE.md](../docs/PIPELINE.md). Table sources: [docs/TABLE_MAP.md](../docs/TABLE_MAP.md).

Local changes made to the upstream code while reconstructing the pipeline (training scripts, two asyn_fifo testbench fixes, extra knowledge rows) are recorded in [AutoVCoder/LOCAL_CHANGES.diff](AutoVCoder/LOCAL_CHANGES.diff) as a diff against commit 7cbf320.
