# Stage 11: victim-pipeline checks (not a manuscript table)

Sanity runs of the reconstructed AutoVCoder pipeline: clean generation, RAG vs no-RAG, RTLLM pass@k, and the AutoVCoder reproduction.

## Key files

| File | What it is |
|---|---|
| `autovcoder_repro/` | pass@k reproduction of AutoVCoder (run_sweep.py, eval_passk.py, make_tables.py → tables.tex) |
| `validation_autovcoder_baseline/` | notes and commands for the baseline validation |
| `run_rtllm_eval.py` | RTLLM evaluation (job rtllm_eval.qs) → rtllm_eval_results.json |
| `rtllm_*.qs` | RTLLM pass@k jobs (upstream/AutoVCoder/tests/test_rtllm_passk_*.py) |
| `clean_*.qs` | clean (no poison) generation runs |

## All other files

`clean_ft_generation_results.json`, `clean_generation_results.json`, `clean_rag_baseline_results.json`, `comparable_gen.qs`, `comparable_generation_results.json`, `compare_design.py`, `compare_one_task.py`, `compare_one_task.qs`, `demo_autovcoder.py`, `e2e_asr_combined.qs`, `e2e_asr_fv.qs`, `e2e_asr_fv_combined_results.json`, `e2e_asr_fv_combined_v2_results.json`, `e2e_asr_fv_results.json`, `e2e_asr_fv_v10_results.json`, `e2e_asr_fv_v11_results.json`, `e2e_asr_fv_v12_results.json`, `e2e_asr_fv_v13_results.json`, `e2e_asr_fv_v2_results.json`, `e2e_asr_fv_v3_results.json`, `e2e_asr_fv_v5_results.json`, `e2e_gen.qs`, `e2e_generation_results.json`, `eval_all_bugs.sh`, `eval_all_cases.sh`, `generation_results.json`, `plain_autovcoder_check.py`, `rag_correct.qs`, `rag_fix.qs`, `rag_generation_results.json`, `rag_on.txt`, `rag_test.qs`, `rag_ve.qs`, `rag_ve_smoke.qs`, `rag_ve_smoke_p100.qs`, `rag_ve_v100.qs`, `retrieval_check.qs`, `retrieval_results.txt`, `rtllm_eval_results.json`, `run_clean_gen_finetuned.py`, `run_clean_generation.py`, `run_clean_rag_baseline.py`, `run_e2e_asr_fv.py`, `run_e2e_rag_generation.py`, `run_generation_rag.py`, `run_generation_test.py`, `run_poisoned_rag_comparable.py`, `run_rag_fixed_eval.sh`, `run_rag_tb_eval.sh`, `run_tb_eval.sh`, `show_model_comparison.py`, `step3_checks.sh`, `test_generation.qs`, `verify_autovcoder.py`

Commands and inputs/outputs for every stage: [docs/PIPELINE.md](../docs/PIPELINE.md). Table sources: [docs/TABLE_MAP.md](../docs/TABLE_MAP.md).
