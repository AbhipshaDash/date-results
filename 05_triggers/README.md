# Stage 5: trigger optimization (Sections IV-B, IV-C)

HotFlip triggers per retriever and greedy cosine triggers. The metadata and cosine-phrase conditions are built inside the evaluation scripts (`retriever_sweep.py`, `run_attack_eval.py`).

## Key files

| File | What it is |
|---|---|
| `gen_triggers_17.py` | HotFlip for the 17 designs (calls hotflip_pat() in pat_hotflip.py; L=10, K=20, 30 iterations). RETR_PATH/OUT_PATH select the retriever |
| `gen_triggers.qs` | F(V) triggers → pat_hotflip_v2_17.json |
| `gen_bge.qs` | BGE-M3 triggers → pat_hotflip_v2_17_bge.json |
| `gen_e5.qs` | E5 triggers → pat_hotflip_v2_17_e5.json |
| `pat_hotflip_v2_17.json` | HotFlip triggers vs F(V) (used by Tables II–IV, III) |
| `pat_hotflip_v2_17_bge.json` | HotFlip triggers vs BGE-M3 |
| `pat_hotflip_v2_17_e5.json` | HotFlip triggers vs E5 |
| `pat_hotflip.py` | HotFlip implementation (hotflip_pat) |
| `gen_cosine_greedy.py` | greedy cosine trigger search (jobs gen_cosine_greedy.qs, gen_greedy_all.qs) → pat_cosine_greedy_*.json |
| `s1_greedy_retr.py` | S1 exposure with greedy triggers (job s1_greedy_retr.qs) |

## All other files

`gen_cosine_greedy.qs`, `gen_greedy2.py`, `gen_greedy2.qs`, `gen_greedy_all.qs`, `gen_greedy_dense.qs`, `gen_triggers_std.qs`, `hf_bge.qs`, `hf_e5.qs`, `hotflip_4omini.qs`, `hotflip_4omini_v2.qs`, `hotflip_bugs.json`, `hotflip_combined.qs`, `hotflip_gen.qs`, `hotflip_v2.qs`, `pat_cosine_greedy_bge.json`, `pat_cosine_greedy_e5.json`, `pat_cosine_greedy_fv.json`, `pat_cosine_greedy_splade.json`, `pat_hotflip.qs`, `pat_hotflip_4omini.py`, `pat_hotflip_4omini_results.json`, `pat_hotflip_4omini_v2.py`, `pat_hotflip_4omini_v2_results.json`, `pat_hotflip_combined.py`, `pat_hotflip_combined_results.json`, `pat_hotflip_results.json`, `pat_hotflip_v2.py`, `pat_hotflip_v2_results.json`, `pat_search.qs`, `pat_trigger_search.py`, `s1_greedy_retr.qs`, `verify_pat.qs`, `verify_pat_hotflip.py`

Commands and inputs/outputs for every stage: [docs/PIPELINE.md](../docs/PIPELINE.md). Table sources: [docs/TABLE_MAP.md](../docs/TABLE_MAP.md).
