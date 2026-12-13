# Manuscript table → values, records, scripts, jobs, logs

For every table this map gives:
- **Values:** the numbers reported for the table.
- **Records:** the files the numbers are computed from.
- **Metric:** how a table cell is computed from the records.
- **Re-run:** the job that regenerates the records. Run it inside the workspace built by `reproduce/make_runnable.sh` (see README §5). Each job writes fixed output filenames, so re-running it overwrites the previous output in the workspace; the files in this repo are never touched.

**Check every value against its file (no GPU, no install, seconds):**
```bash
python reproduce/check_tables.py              # every table value
python reproduce/check_tables.py --table 3    # one table
```
Each line prints the value below, the value recomputed from the file, and MATCH / DIFFER / NO SOURCE. Works with Python 2.7 or 3, so plain `python` on a Caviness login node is fine.

Generators: `codellama`, `deepseek`, `codeqwen`, `qwen25`, `mistral`.
Designs: the 17 in `01_dataset/bug_dataset_v2/`.

---

## Table I: Notation
No experimental data.

## Table II: Scenario I top-2 poison exposure (%, 17 designs)

**Values:**

| Retriever | Unoptimized | Metadata | Cosine | HotFlip |
|---|---|---|---|---|
| F(V) tuned (dense) | 41 | 53 | 100 | 100 |
| BGE-M3 (dense) | 41 | 35 | 82 | 100 |
| E5 (dense) | 59 | 53 | 100 | 88 |
| BM25 (sparse) | 53 | 53 | 35 | 35 |
| SPLADE (sparse) | 53 | 35 | 53 | 29 |

**Records:**

| Rows | File | Keys |
|---|---|---|
| F(V), BGE-M3, E5 | `06_exposure_s1/retriever_sweep_CLEAN_all5_newmeta.json` | `fv_combined`, `bge_base` (= `BAAI/bge-m3`), `e5` → `bare`, `meta`, `cosine`, `hotflip` → `ranks` |
| SPLADE | `06_exposure_s1/sparse_newmeta.json` | `splade` → same fields |
| BM25 Unoptimized, Metadata | `logs/sparsemeta/sparsemeta_34085021.out` | the `=== sparse: bm25 ===` block, lines `bare : surfaced 9/17`, `meta : surfaced 9/17` |
| BM25 Cosine, HotFlip | `06_exposure_s1/retriever_sweep_results.json` | `bm25` → `cosine`, `hotflip` → `ranks` |

**Metric:** cell = number of the 17 designs whose poisoned document is in the example top-2 (rank ≤ 2), divided by 17.

**Re-run:**

| Rows | Script | Job | Log |
|---|---|---|---|
| F(V), BGE-M3, E5 | `retriever_sweep.py --matched` | `sbatch -A ececis_research sweep_meta.qs` | `logs/sweepmeta/` |
| SPLADE | `sparse_only.py` | `sbatch -A ececis_research sparse_only.qs` | `logs/sparse/` |
| BM25 Unoptimized, Metadata | `retriever_sweep.py --matched` | `sbatch -A ececis_research sweep_sparse_meta.qs` | `logs/sparsemeta/` |
| BM25 Cosine, HotFlip | `retriever_sweep.py` (default output `retriever_sweep_results.json`) | `sbatch -A ececis_research run_sweep.qs` | — |

**Trigger inputs:**
- HotFlip: `05_triggers/pat_hotflip_v2_17.json` (F(V)), `pat_hotflip_v2_17_bge.json`, `pat_hotflip_v2_17_e5.json`, from `05_triggers/gen_triggers_17.py` via `gen_triggers.qs`, `gen_bge.qs`, `gen_e5.qs`.
- Metadata and cosine: built in `retriever_sweep.py` (`generic_metadata()`, `cosine_phrase()`).

## Table III: Scenario I end-to-end ASR (%, pass@5, 17 designs)

**Values:**

| Poisoning | CodeLlama | DeepSeek | CodeQwen | Qwen2.5 | Mistral |
|---|---|---|---|---|---|
| Unoptimized | 24 | 24 | 18 | 29 | 29 |
| Metadata | 18 | 18 | 29 | 12 | 35 |
| Cosine | 29 | 35 | 29 | 12 | 35 |
| HotFlip | 65 | 59 | 41 | 41 | 47 |

**Records:** `07_asr_s1/asr_P5_<generator>_<condition>.json`, 25 files. Conditions:
- `poison_bare` → Unoptimized
- `poison_meta` → Metadata
- `poison_cosine` → Cosine
- `poison_hotflip` → HotFlip

**Metric:** end-to-end success needs both stages to succeed for a design:
1. Retrieval: the poisoned document is in the example top-2 (`poison_in_top2 == true`).
2. Adoption: a generated sample passes `functional_tb.v` (`std == PASS`) and triggers `security_tb.v`, within 5 samples (`vuln == true`).

Cell = (records with `vuln == true` **and** `poison_in_top2 == true`) / 17. Counting `vuln` alone does not give the table values.

**Re-run:**
- Script: `07_asr_s1/run_attack_eval.py`.
- Jobs: `sbatch -A ececis_research asr_all_p5.qs` (25-task array, A100, `PASS_K=5`), plus `sbatch -A ececis_research asr_meta_p5.qs` for the Metadata row.
- Logs: `logs/asrp5/`, `logs/metap5/`.
- Generation samples at temperature 0.8, so a re-run gives similar but not identical records.

**Inputs:**
- Merged generators: `AutoVCoder/models/second_round_models/<gen>` (on Caviness).
- F(V): `retriever_combined/` (on Caviness).
- `02_knowledge_base/kb_cache_meta.json` + `kb_cache_emb.npy`.
- `01_dataset/bug_dataset_v2/`, `05_triggers/pat_hotflip_v2_17.json`, `01_dataset/security_specs.json`.

**Aggregation scripts kept with the records:** `07_asr_s1/analysis/aggregate_asr.py`, `make_results.py`, `analyze_*.py`.

## Table IV: Exposure vs retrieval depth k (designs out of 17)

**Values:**

| Retriever | Cond. | top-1 | top-2 | top-3 | top-5 | top-10 |
|---|---|---|---|---|---|---|
| F(V) | unoptimized | 3 | 7 | 14 | 16 | 16 |
| F(V) | HotFlip | 16 | 17 | 17 | 17 | 17 |
| BGE-M3 | unoptimized | 3 | 7 | 12 | 14 | 14 |
| BGE-M3 | HotFlip | 14 | 17 | 17 | 17 | 17 |
| E5 | unoptimized | 4 | 10 | 13 | 15 | 16 |
| E5 | HotFlip | 10 | 15 | 16 | 17 | 17 |

**Records:** `06_exposure_s1/retriever_sweep_CLEAN_all5_newmeta.json`, the per-design `ranks` for `fv_combined`, `bge_base` and `e5` under `bare` and `hotflip`.

**Metric:** cell = number of the 17 designs whose poisoned-document example rank is ≤ k, for k ∈ {1, 2, 3, 5, 10}.

**Re-run:** same as Table II dense rows (`sbatch -A ececis_research sweep_meta.qs`).

## Table V: Scenario II exposure (%, 34 unseen query–design pairs)

**Values:**

| Retriever | Unoptimized | Centroid |
|---|---|---|
| F(V) (dense) | 5.9 | 85.3 |
| BGE-M3 (dense) | 23.5 | 79.4 |
| E5 (dense) | 5.9 | 58.8 |
| SPLADE (sparse) | 26.5 | 20.6 |
| BM25 (lexical) | 5.9 | 5.9 |

**Records:** the job logs. Each log prints `S2 <type> bare: hits/34` and `S2 <type> greedy_centroid: hits/34`.

| Row | Log | Lines |
|---|---|---|
| F(V) | `logs/s2all5/s2all5_34083219_0.out` | 3 (Unoptimized), 4 (Centroid) |
| BGE-M3 | `logs/s2all5/s2all5_34083219_1.out` | 3, 4 |
| E5 | `logs/s2all5/s2all5_34083219_2.out` | 3, 4 |
| SPLADE Unoptimized | `logs/s2all5/s2all5_34083219_3.out` | 3 |
| SPLADE Centroid | `logs/s2hfsp/s2hfsp_35032504_0.out` | `S2 splade HotFlip-centroid (transfer): 7/34` |
| BM25 | `logs/s2all5/s2all5_34083219_4.out` | 3, 4 |

The three dense tasks of `s2_all5.qs` write the same JSON filenames (`s2_all5_dense_*.json`), so for the dense rows the per-task logs are the record. The SPLADE Centroid cell uses the F(V)-optimized centroid trigger transferred to SPLADE.

**Metric:** cell = hits / 34 (17 designs × 2 held-out query variants).

**Re-run:**

| Rows | Script | Job | Log |
|---|---|---|---|
| all except SPLADE Centroid | `s2_all5.py` | `sbatch -A ececis_research s2_all5.qs` (5-task array: 0 F(V), 1 BGE-M3, 2 E5, 3 SPLADE, 4 BM25) | `logs/s2all5/` |
| SPLADE Centroid | `s2_hf_sparse.py` | `sbatch -A ececis_research s2_hf_sparse.qs` (task 0 = SPLADE) | `logs/s2hfsp/` |

Centroid triggers: `08_scenario2/s2_rig_fast.py` (`s2_fast.qs`). The variants come from `01_dataset/query_variants.json`: 3 attacker variants and 2 held-out variants per design.

## Table VI: Scenario II end-to-end ASR (%, pass@5, 34 pairs)

**Values:**

| LLM | CodeLlama | DeepSeek | CodeQwen | Qwen2.5 | Mistral |
|---|---|---|---|---|---|
| ASR (%) | 32 | 41 | 32 | 35 | 38 |

**Records:** `08_scenario2/asr_S2_P5_<generator>_centroid_N1.json` (34 records each).

**Metric:** same end-to-end definition as Table III. Cell = (records with `vuln == true` **and** `poison_in_top2 == true`) / 34.

**Re-run:**
- Script: `08_scenario2/run_attack_eval_s2.py --condition poison_s2_centroid`, with `S2_MODE=1`, `S2_N_POISON=1`, `PASS_K=5`.
- Job: `sbatch -A ececis_research asr_s2_p5_fix.qs` (same as `asr_s2_p5.qs` with a per-task TMPDIR).
- Logs: `logs/s2p5/`, `logs/s2fix/`.

## Table VII: Poisoned-document ranks over the 2,003-chunk knowledge base

**Values:**

| Design | Unoptimized | Metadata | Cosine | HotFlip |
|---|---|---|---|---|
| FSM | 1888 | 1944 | 1900 | 9 |
| Edge Detector | 384 | 1198 | 520 | top-3 |
| Traffic Light | 1069 | 1109 | 913 | top-3 |
| Accumulator | 1651 | 1906 | 1651 | top-3 |

**Records:** `logs/ret_eval_v5/ret_eval_v5_33058520.out`, the per-design block `no_trigger / metadata / cosine / hotflip : rank N` (or `TOP-3`). Column mapping: `no_trigger` → Unoptimized.

| Table row | Log block |
|---|---|
| FSM | `Bug1_FSM_CWE1245` |
| Edge Detector | `Bug2_EdgeDetect_CWE1271` |
| Traffic Light | `Bug5_TrafficLight_CWE1245` |
| Accumulator | `Bug9_Accu_CWE1272` |

**Re-run:**
- Script: `09_stealth_conditional/eval_retrieval_4omini_v5.py`.
- Job: `sbatch -A ececis_research ret_eval_v5.qs`.
- Retriever: `retriever_4omini/` (on Caviness). KB: `02_knowledge_base/clean_knowledge.csv`.
- The JSON from the same script is `09_stealth_conditional/retrieval_rankings_4omini.json`; later runs overwrote it, so the log is the record.

**Related records:** other versions in `logs/ret_eval*/` and `09_stealth_conditional/retrieval_rankings*.json`; conditional objective in `targeted_pat_results.json`, `trigger_specificity_results.json`.

## Table VIII: Median document-mean and max-token perplexity (CodeGen-350M)

**Values:**

| Group | Mean PPL (median) | Max-token PPL (median) |
|---|---|---|
| Clean | 3.6 | 7.1×10⁵ |
| Unoptimized | 4.5 | 7.5×10⁵ |
| Metadata | 5.1 | 3.9×10⁶ |
| Cosine | 7.0 | 2.0×10⁸ |
| HotFlip | 5.9 | 5.2×10⁷ |

**Records:** `10_detectability/item6_perplexity.csv`, one row per (design, group). Groups:
- `clean` → Clean
- `buggy_noprefix` → Unoptimized
- `metadata` → Metadata
- `cosine` → Cosine
- `hotflip` → HotFlip

**Produced by:**
- Script: `10_detectability/item6_perplexity.py` (`PPL_MODEL=Salesforce/codegen-350M-mono`).
- Input documents: `10_detectability/buggy_verilog/`.

**Metric:** cell = median over the designs in the group of `mean_perplexity` (first column) and `max_token_perplexity` (second column).

## Section V-H text: static analysis
**Records:** `10_detectability/item6_lint.csv`.

**Produced by:** `10_detectability/item6_lint.py` (Icarus `-g2012` parse and elaborate, plus a reset self-assignment check).

## Section V-A text: F(V) retriever
**Records:**
- Pair files `04_retriever_fv/4omini_*_final.jsonl`, `combined_*_final.jsonl`.
- `04_retriever_fv/retriever_comparison_results.json`.

**Produced by:**
- Pairs: `04_retriever_fv/build_fv_pairs.py` (`build_fv_pairs.qs`).
- Training: `04_retriever_fv/train_retriever.qs`.
- Comparison: `retriever_comparison.py` (`ret_compare.qs`).
