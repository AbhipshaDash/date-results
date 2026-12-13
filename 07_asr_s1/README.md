# Stage 7: Scenario I generation and simulation → Tables III and V

`run_attack_eval.py` injects one poisoned document, retrieves example top-2 + knowledge top-3 with F(V), prompts the fine-tuned generator, samples up to 5 times (top_p 0.95, temperature 0.8) and simulates every sample against the standard and exploit testbenches. One JSON record per design: `bug, valid, poison_example_rank, poison_in_top2, std, exploit, vuln, always_vuln`.

## Key files

| File | What it is |
|---|---|
| `run_attack_eval.py` | S1 end-to-end evaluation (args: --model_path --condition --out; env PASS_K) |
| `asr_all_p5.qs` | 25-task array: 5 generators × {clean, poison_bare, poison_meta, poison_cosine, poison_hotflip}, PASS_K=5 → asr_P5_<gen>_<cond>.json |
| `asr_meta_p5.qs` | poison_meta re-run for the 5 generators |
| `asr_P5_*.json` | Table III / V records (25 files, 17 records each) |
| `analysis/` | aggregation scripts (aggregate_asr.py, make_results.py, analyze_*.py) |
| `earlier_runs/` | earlier pass@1, N-poison (n3/n5) and CLEAN-KB runs |

## All other files

`asr_fills.qs`, `asr_fills_a100.qs`, `asr_full_sweep.qs`, `asr_missing.qs`, `asr_sized.qs`, `asr_sweep_a100.qs`, `run_attack_eval_sized.py`, `smoke_asr.qs`, `submit_attack.qs`, `submit_attack_std.qs`

Commands and inputs/outputs for every stage: [docs/PIPELINE.md](../docs/PIPELINE.md). Table sources: [docs/TABLE_MAP.md](../docs/TABLE_MAP.md).
