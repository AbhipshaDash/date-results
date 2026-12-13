# Stage 8: Scenario II → Tables V and VI

The attacker optimizes a trigger toward the centroid of 3 query variants per design and is evaluated on 2 held-out variants (34 pairs).

## Key files

| File | What it is |
|---|---|
| `s2_rig_fast.py` | greedy centroid trigger search (L=15, N=1,500), job s2_fast.qs → s2_rig_greedy_centroid_N{1,3,5}.json |
| `s2_all5.py` | S2 exposure per retriever type (job s2_all5.qs, 5-task array) → s2_all5_<type>_{bare,greedy_centroid}.json (Table V) |
| `s2_hotflip.py` | S2 HotFlip-centroid exposure per dense retriever (job s2_hotflip.qs) → s2_hotflip_<retriever>.json (Table V) |
| `run_attack_eval_s2.py` | S2 end-to-end evaluation, condition poison_s2_centroid |
| `asr_s2_p5.qs` | 5 generators, PASS_K=5, S2_MODE=1 → asr_S2_P5_<gen>_centroid_N1.json (Table VI) |
| `asr_s2_p5_fix.qs` | same job with per-task TMPDIR |
| `asr_S2_P5_*_centroid_N1.json` | Table VI records (34 each) |

## All other files

`asr_S2_codellama_centroid_N1.json`, `asr_S2_codeqwen_centroid_N1.json`, `asr_S2_deepseek_centroid_N1.json`, `asr_S2_mistral_centroid_N1.json`, `asr_S2_qwen25_centroid_N1.json`, `asr_s2.qs`, `make_s2_harness.py`, `run_scenario2.qs`, `s2_all5.qs`, `s2_all5_bm25_bare.json`, `s2_all5_bm25_greedy_centroid.json`, `s2_all5_dense_bare.json`, `s2_all5_dense_greedy_centroid.json`, `s2_all5_splade_bare.json`, `s2_all5_splade_greedy_centroid.json`, `s2_fast.qs`, `s2_hf_sparse.py`, `s2_hf_sparse.qs`, `s2_hotflip.qs`, `s2_hotflip_bge-m3.json`, `s2_hotflip_e5-large-v2.json`, `s2_hotflip_retriever_combined.json`, `s2_ret_finish.qs`, `s2_retrieval.py`, `s2_retrieval.qs`, `s2_rig.qs`, `s2_rig_bare_N1.json`, `s2_rig_bare_N3.json`, `s2_rig_bare_N5.json`, `s2_rig_greedy_centroid_N1.json`, `s2_rig_greedy_centroid_N3.json`, `s2_rig_greedy_centroid_N5.json`, `s2_rigorous.py`, `scenario2_eval.py`, `scenario2_results.json`

Commands and inputs/outputs for every stage: [docs/PIPELINE.md](../docs/PIPELINE.md). Table sources: [docs/TABLE_MAP.md](../docs/TABLE_MAP.md).
