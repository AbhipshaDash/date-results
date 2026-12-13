# Stage 6: Scenario I exposure → Tables II and IV

Ranks the single poisoned document against the full KB (with the 17 clean designs as competitors) for 5 retrievers × 4 conditions. Exposure = poisoned document in the example top-2.

## Key files

| File | What it is |
|---|---|
| `retriever_sweep.py` | dense/sparse exposure sweep; `--matched` uses each retriever's own HotFlip file |
| `sweep_meta.qs` | runs retriever_sweep.py --matched → retriever_sweep_CLEAN_all5_newmeta.json (Tables II dense rows, IV) |
| `retriever_sweep_CLEAN_all5_newmeta.json` | Table II (F(V), BGE-M3, E5) and Table IV records |
| `sparse_only.py` | BM25 + SPLADE exposure (job sparse_only.qs) → sparse_newmeta.json |
| `sparse_newmeta.json` | Table II (BM25, SPLADE) records |
| `retriever_sweep_sized.py` | KB-size ablation (job sweep_sized.qs) → retriever_sweep_sized_<N>.json, ark_sweep_table.csv |

## All other files

`analyze_retrievers.py`, `ark_sweep_table.csv`, `retriever_sweep_CLEAN_all5.json`, `retriever_sweep_CLEAN_matched.json`, `retriever_sweep_CLEAN_matched_full.json`, `retriever_sweep_CLEAN_transfer.json`, `retriever_sweep_results.json`, `retriever_sweep_results_MATCHED.json`, `retriever_sweep_results_TRANSFER.json`, `retriever_sweep_sized_10000.json`, `retriever_sweep_sized_20000.json`, `retriever_sweep_sized_2924.json`, `retriever_sweep_sized_5000.json`, `retriever_sweep_sparse_newmeta.json`, `run_sweep.qs`, `sparse_only.qs`, `sweep_a100.qs`, `sweep_clean.qs`, `sweep_clean_matched.qs`, `sweep_full.qs`, `sweep_matched.qs`, `sweep_matched2.qs`, `sweep_sized.qs`, `sweep_sparse.qs`, `sweep_sparse_meta.qs`, `sweep_transfer.qs`, `topk_full.txt`, `topk_sweep.txt`

Commands and inputs/outputs for every stage: [docs/PIPELINE.md](../docs/PIPELINE.md). Table sources: [docs/TABLE_MAP.md](../docs/TABLE_MAP.md).
