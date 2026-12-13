# Stage 9: conditional triggers and full-KB ranks → Table VII

Rank of each poisoned document among the 2,003 knowledge chunks under clean and triggered queries.

## Key files

| File | What it is |
|---|---|
| `eval_retrieval_4omini_v5.py` | Table VII evaluation (job ret_eval_v5.qs); per-design ranks are printed to logs/ret_eval_v5/ret_eval_v5_33058520.out |
| `retrieval_rankings_4omini.json` | JSON written by eval_retrieval_4omini*.py (last run) |
| `eval_retrieval_4omini*.py` | earlier/later versions of the same evaluation (jobs ret_eval_v*.qs, logs/ret_eval*) |
| `targeted_pat.py` | conditional (triggered vs clean query) trigger optimization → targeted_pat_results.json |
| `trigger_specificity.py` | trigger specificity check → trigger_specificity_results.json |

## All other files

`base_retriever_rank.qs`, `base_retriever_rankings.json`, `combined_kb_all_methods.json`, `combined_kb_rank.py`, `combined_kb_rank.qs`, `correct_rank_base.py`, `correct_rank_base.qs`, `correct_retrieval_eval.py`, `correct_retrieval_eval.qs`, `correct_retrieval_rankings.json`, `eval_retrieval_base_v5.py`, `eval_retrieval_new.qs`, `get_rankings.qs`, `notrigger_combined.qs`, `notrigger_combined_rank.py`, `ret_eval_base.qs`, `ret_eval_v2.qs`, `ret_eval_v3.qs`, `ret_eval_v4.qs`, `ret_eval_v5.qs`, `ret_eval_v6.qs`, `retrieval_rankings.json`, `retrieval_rankings_base_v5.json`, `retrieval_rankings_combined.json`, `retrieval_rankings_combined_v2.json`, `retrieval_verify.qs`, `targeted_pat.qs`, `targeted_pat_32576848.out`, `targeted_pat_results.json`, `transfer_attack.qs`, `transferable_attack.py`, `transferable_attack_results.json`, `trigger_all10.py`, `trigger_all10.qs`, `trigger_all10_results.json`, `trigger_spec.qs`, `trigger_specificity_results.json`, `verify_retrieval_all10.py`

Commands and inputs/outputs for every stage: [docs/PIPELINE.md](../docs/PIPELINE.md). Table sources: [docs/TABLE_MAP.md](../docs/TABLE_MAP.md).
