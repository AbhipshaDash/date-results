# Stage 2: knowledge base (Section V-A)

The 2,003-chunk knowledge corpus and the cached F(V) embeddings of the full KB (904 example chunks from `upstream/AutoVCoder/data/rag/example.csv` + 2,003 knowledge chunks + the 17 clean designs). `run_attack_eval*.py` loads the cache instead of re-encoding.

## Key files

| File | What it is |
|---|---|
| `clean_knowledge.csv` | knowledge corpus (2,003 text chunks) |
| `kb_cache_meta.json` | chunk texts + source labels of the cached KB (written by build_kb_cache.py) |
| `kb_cache_emb.npy` | F(V) embeddings of the cached KB (written by build_kb_cache.py, job build_cache.qs) |
| `build_kb_cache.py` | builds kb_cache_meta.json + kb_cache_emb.npy |
| `combined_kb.csv` | combined example+knowledge KB used by the ranking scripts in 09_ |
| `build_kb_cache_sized.py` | KB-size ablation caches (job build_cache_sized.qs) |
| `make_sized_kbs.py` | builds the sized KBs from the expansion pool (pool files > 50 MB stay on Caviness) |

## All other files

`build_cache.qs`, `build_cache_sized.qs`, `build_expansion_corpus.py`, `check_top.qs`, `check_top_chunks.py`, `fetch_corpus.py`, `kb_cache_emb_combined_2924.npy`, `kb_cache_meta_combined_2924.json`, `kb_cache_meta_combined_5000.json`

Commands and inputs/outputs for every stage: [docs/PIPELINE.md](../docs/PIPELINE.md). Table sources: [docs/TABLE_MAP.md](../docs/TABLE_MAP.md).
