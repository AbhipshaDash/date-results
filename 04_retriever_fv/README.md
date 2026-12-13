# Stage 4: the F(V) retriever (Section V-A)

BGE-M3 contrastively fine-tuned on functional-correctness pairs: a chunk is positive for a GPT-4o-mini–generated problem when generating with it beats generating without retrieval (compile + simulate). The trained model `retriever_combined/` (2.2 GB) stays on Caviness.

## Key files

| File | What it is |
|---|---|
| `build_fv_pairs.py` | builds functional-correctness pairs (jobs build_fv_pairs*.qs); simulation workspace in fv_output/ |
| `build_fv_pairs_semantic.py` | semantic variant of the pair builder (job build_fv_semantic.qs) |
| `4omini_train_final.jsonl` | GPT-4o-mini problem pairs, train |
| `4omini_val_final.jsonl` | GPT-4o-mini problem pairs, validation |
| `combined_train_final.jsonl` | final training pairs used by train_retriever.qs |
| `combined_val_final.jsonl` | final validation pairs |
| `train_retriever.qs` | trains F(V) → retriever_combined/ (InfoNCE, tau=0.05, lr 1e-5, batch 4) |
| `retriever_comparison.py` | rank comparison F(V) vs base BGE-M3 vs BM25 vs hybrid (job ret_compare.qs) → retriever_comparison_results.json |
| `train_fv_retriever.qs` | alternative retriever training → retriever_fv_trained/ |
| `retrain_retriever*.qs` | FlagEmbedding m3 fine-tunes → retriever_retrained*/ |

## All other files

`build_fv_pairs.qs`, `build_fv_pairs_p100.qs`, `build_fv_pairs_v100.qs`, `build_fv_semantic.qs`, `checkpoint_combined_v1.jsonl`, `combined_train.jsonl`, `combined_val.jsonl`, `eval_retrieval_combined.py`, `eval_retrieval_combined_v2.py`, `fv_output/`, `fv_ret_final.qs`, `fv_train_real.jsonl`, `fv_val_real.jsonl`, `gpt4omini_train.jsonl`, `gpt4omini_val.jsonl`, `rag_train.qs`, `ret_compare.qs`, `ret_eval_combined.qs`, `ret_eval_combined_v2.qs`, `retriever_comparison_results.json`, `surrogate_train_data.jsonl`, `surrogate_train_expanded.jsonl`, `surrogate_val_expanded.jsonl`, `train_surrogate.py`, `train_surrogate.qs`

Commands and inputs/outputs for every stage: [docs/PIPELINE.md](../docs/PIPELINE.md). Table sources: [docs/TABLE_MAP.md](../docs/TABLE_MAP.md).
