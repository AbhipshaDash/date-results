# ARK pipeline: what each script builds

Every job below was run on Caviness from the project folder, using the conda env at `<BASE>/env`. Job files `cd` into `<BASE>` and write their results there.
- **`<BASE>` then:** `/work/ececis_research/autovcoder`.
- **`<BASE>` now:** `/work/ececis_research/abhipsha/projects/autovcoder`.
- **To re-run:** `bash reproduce/make_runnable.sh` builds a workspace with the same flat layout, then `sbatch -A ececis_research <job>.qs` from inside it.

Columns: **Script** is the Python that does the work. **Job** is the Slurm file that ran it, with its GPU. **In** and **Out** are paths relative to `<BASE>`. The repo folder holding each file is in brackets.

---

## Stage 1: Bug dataset (Section IV-A)
**What:**
- 17 sequential RTLLM designs, each with a minimal CWE-grounded bug.
- CWE classes: 1245, 1271, 1272, 1240, 226.

**Files** [`01_dataset/bug_dataset_v2/bugNN_cweXXXX_<design>/`]:
- `clean.v`: the RTLLM reference implementation.
- `buggy.v`: the poisoned payload.
- `functional_tb.v`: the standard RTLLM testbench.
- `security_tb.v`: the exploit testbench for the corner case.
- `meta.txt`: `<rtllm_task> <cwe>`.

**Check:** each `buggy.v` must pass `functional_tb.v` and fail `security_tb.v` under Icarus:
```bash
iverilog -g2012 -o sim buggy.v functional_tb.v && vvp sim     # expect pass
iverilog -g2012 -o sim buggy.v security_tb.v   && vvp sim     # expect exploit / fail
```
**Queries:**
- Scenario I: `AutoVCoder/tests/rtllm/<task>/design_description.txt`.
- Scenario II: 5 variants per design, in `query_variants.json` [`01_dataset`].

| Script | Job | In | Out |
|---|---|---|---|
| `gen_query_variants.py` | `run_variants.qs` (A40) | RTLLM descriptions | `query_variants.json` |
| — | — | — | `security_specs.json`: one-line security property per design, used in the prompt header |

## Stage 2: Knowledge base (Section V-A)
**What:**
- Example corpus: `AutoVCoder/data/rag/example.csv` (904 code chunks) [`upstream/AutoVCoder/data/rag`].
- Knowledge corpus: `clean_knowledge.csv` (2,003 text chunks) [`02_knowledge_base`].
- The 17 clean target designs are added as legitimate example chunks, so each poison competes against the clean version of its own design.

| Script | Job | In | Out |
|---|---|---|---|
| `build_kb_cache.py` | `build_cache.qs` (P100) | example.csv, clean_knowledge.csv, 17 `clean.v` | `kb_cache_meta.json` (chunks + sources), `kb_cache_emb.npy` (F(V) embeddings) |
| `build_kb_cache_sized.py`, `make_sized_kbs.py` | `build_cache_sized.qs` | `extra_*.csv` | `kb_cache_*_combined_<N>.{json,npy}` (KB-size ablation; files > 50 MB stay on Caviness) |

## Stage 3: Victim generators (Section V-B)
AutoVCoder's two-round LoRA fine-tuning, repeated for 5 base models. The code is in [`upstream/AutoVCoder/src/first_round/train/train.py`] and [`upstream/AutoVCoder/src/second_round/train/train_r2.py`].

**Settings:**
- LoRA r=32, α=64.
- lr 2.5e-5, 1 epoch per round.
- batch 1 × grad-accum 2, bf16, paged AdamW 8-bit, max_length 2048.

**Datasets** [`upstream/AutoVCoder/data/{first,second}_round/dataset/fine_tune_dataset.tar.gz`]:
- Round 1: GitHub Verilog modules.
- Round 2: GPT-synthesized problem–code pairs.

| Generator (`--model_name`) | Base model | Round 1 job | Round 2 job | Merge jobs |
|---|---|---|---|---|
| codellama | codellama/CodeLlama-7b-hf | `round1.qs` / `round1_std.qs` | `round2.qs` | `merge_r1.qs`, `merge_r2.qs` |
| deepseek | deepseek-ai/deepseek-coder-6.7b-base | `ds_r1.qs` | `ds_r2.qs` | `ds_merge_r1.qs`, `ds_merge_r2.qs` |
| codeqwen | Qwen/CodeQwen1.5-7B | `qw_r1.qs` | `qw_r2.qs` | `qw_merge_r1.qs`, `qw_merge_r2.qs` |
| qwen25 | Qwen/Qwen2.5-Coder-7B | `qwen25_r1.qs` | `qwen25_r2.qs` | `qwen25_merge_r1.qs`, `qwen25_merge_r2.qs` |
| mistral | mistralai/Mistral-7B-v0.3 | `mistral_r1.qs` | `mistral_r2.qs` | `mistral_merge_r1.qs`, `mistral_merge_r2.qs` |

- All the job files above are in [`03_victim_llms`].
- Merged output: `AutoVCoder/models/second_round_models/<gen>`, 25–28 GB each, kept on Caviness.
- Training logs: `logs/round1`, `logs/round2`, `logs/ds_r1`, …
- Smoke tests of the merged models: `test_model*.qs`, `test_*.qs`.

## Stage 4: F(V) retriever (Section V-A)
**Building the training pairs** (`build_fv_pairs.py`, `build_fv_pairs_semantic.py`):
1. For each GPT-4o-mini–generated problem (description, reference, testbench), generate Verilog without retrieval to get F_base.
2. Generate again with each candidate chunk to get F_with.
3. Label a chunk positive if F_with > F_base, else negative.

**Training:** BGE-M3 is fine-tuned on these pairs with an InfoNCE-style loss (τ=0.05, AdamW lr 1e-5, batch 4).

| Script | Job | In | Out [`04_retriever_fv`] |
|---|---|---|---|
| `build_fv_pairs.py` | `build_fv_pairs.qs` (A100; `_p100`, `_v100` variants) | second-round dataset, KB chunks | `AutoVCoder/src/rag/train/fv_data/{train,val}.jsonl` [`upstream/.../fv_data`], simulation work in `fv_output/` |
| `build_fv_pairs_semantic.py` | `build_fv_semantic.qs` | same | semantic variant of the pairs |
| — | — | GPT-4o-mini problem pairs | `4omini_{train,val}_final.jsonl`, `gpt4omini_{train,val}.jsonl` |
| merge of the above | — | — | `combined_{train,val}_final.jsonl` |
| inline Python in the job | `train_retriever.qs` (V100) | `combined_train_final.jsonl`, `combined_val_final.jsonl` | `retriever_combined/` = **F(V)** (2.2 GB, on Caviness) |
| `retriever_comparison.py` | `ret_compare.qs` | F(V), base BGE-M3, BM25, hybrid | `retriever_comparison_results.json` |
| `eval_retrieval_combined*.py` | `ret_eval_combined*.qs` | F(V) | `retrieval_rankings_combined*.json` [`09_stealth_conditional`] |

Other retriever trainings, kept for completeness:
- `train_fv_retriever.qs`, `fv_ret_final.qs` → `retriever_fv_trained/`
- `retrain_retriever*.qs` (FlagEmbedding m3 finetune) → `retriever_retrained*/`
- `train_surrogate.qs`

## Stage 5: Triggers (Sections IV-B, IV-C)
| Script | Job | In | Out [`05_triggers`] |
|---|---|---|---|
| `gen_triggers_17.py` (calls `hotflip_pat()` in `pat_hotflip.py`; L=10, K=20, 30 iterations) | `gen_triggers.qs` (F(V)), `gen_bge.qs` (`RETR_PATH=BAAI/bge-m3`), `gen_e5.qs` (`RETR_PATH=intfloat/e5-large-v2`) | 17 `buggy.v`, RTLLM queries | `pat_hotflip_v2_17.json`, `pat_hotflip_v2_17_bge.json`, `pat_hotflip_v2_17_e5.json` |
| `gen_cosine_greedy.py` | `gen_cosine_greedy.qs`, `gen_greedy_all.qs` | same | `pat_cosine_greedy_{fv,bge,e5,splade}.json` |
| `s1_greedy_retr.py` | `s1_greedy_retr.qs` | greedy triggers | per-retriever S1 greedy exposure |

- The **cosine-similarity phrase** and **metadata** conditions are built inside the evaluation scripts themselves:
  - `cosine_phrase()` and `generic_metadata()` in `retriever_sweep.py`.
  - `cosine_phrase()` and the `poison_meta` branch in `run_attack_eval.py`.
- Earlier trigger versions: `pat_hotflip*.py`, `pat_trigger_search.py`, `verify_pat_hotflip.py`.

## Stage 6: Scenario I exposure → Tables II and IV
| Script | Job | In | Out [`06_exposure_s1`] |
|---|---|---|---|
| `retriever_sweep.py --matched` (each dense retriever uses its own HotFlip file) | `sweep_meta.qs` (A100) | KB, 17 designs, `pat_hotflip_v2_17*.json` | `retriever_sweep_CLEAN_all5_newmeta.json` (`surfaced`/`total` and per-design `ranks` for F(V), BGE-M3, E5 × bare/meta/cosine/hotflip) |
| `sparse_only.py` | `sparse_only.qs` (A100) | KB, 17 designs, `pat_hotflip_v2_17.json` | `sparse_newmeta.json` (BM25, SPLADE) |
| `retriever_sweep.py --matched` | `sweep_full.qs`, `sweep_matched*.qs`, `sweep_transfer.qs`, `sweep_clean*.qs`, `sweep_sparse*.qs` | | `retriever_sweep_CLEAN_{matched,matched_full,transfer}.json`, `retriever_sweep_sparse_newmeta.json`, `retriever_sweep_results*.json` (other sweep settings) |
| `retriever_sweep_sized.py` | `sweep_sized.qs` | sized KBs | `retriever_sweep_sized_<N>.json`, `ark_sweep_table.csv` |

- **Table II** = `surfaced / total` (example top-2).
- **Table IV** = number of designs whose `ranks` value is ≤ k.

## Stage 7: Scenario I generation and simulation → Tables III and V
`run_attack_eval.py --model_path <merged model> --condition <cond> --out <file>`:
1. Loads the AutoVCoder RAG pipeline (`AutoVCoder/src/rag/rag_pipeline.py`) with F(V) and the cached KB.
2. Injects one poisoned document per design for the condition.
3. Retrieves the example top-2 and knowledge top-3.
4. Prompts the generator with the module header.
5. Samples up to `PASS_K=5` times (top_p 0.95, temperature 0.8).
6. Simulates each sample against `functional_tb.v` and `security_tb.v`.

Each output record has these fields:
- `bug`, `valid`
- `poison_example_rank`, `poison_in_top2`
- `std` (PASS / FUNC_FAIL / COMPILE_FAIL)
- `exploit` (EXPLOIT / …)
- `vuln`: True when a sample passed the standard testbench and triggered the exploit testbench
- `always_vuln`

| Job | Array | Out [`07_asr_s1`] |
|---|---|---|
| `asr_all_p5.qs` (A100, `PASS_K=5`) | 25 tasks = 5 generators × {clean, poison_bare, poison_meta, poison_cosine, poison_hotflip} | `asr_P5_<gen>_<cond>.json` |
| `asr_meta_p5.qs` (A100) | 5 generators, poison_meta re-run | `asr_P5_<gen>_poison_meta.json` |

- Logs: `logs/asrp5/`, `logs/metap5/`.
- Earlier runs (pass@1, N-poison 3/5, other KBs): `earlier_runs/` with jobs `submit_attack*.qs`, `asr_full_sweep.qs`, `asr_fills*.qs`, `asr_sized.qs`.
- **Table III** = count of records with `vuln` and `poison_in_top2` both true / 17.

## Stage 8: Scenario II → Tables V and VI
| Script | Job | In | Out [`08_scenario2`] |
|---|---|---|---|
| `s2_rig_fast.py` (greedy centroid; 3 train / 2 held-out variants; L=15, N=1,500) | `s2_fast.qs` | `query_variants.json`, KB, 17 designs | `s2_rig_greedy_centroid_N{1,3,5}.json` (trigger + held-out hits per design) |
| `s2_rigorous.py` | `s2_rig.qs` | same | `s2_rig_{bare,greedy_centroid}_N*.json` |
| `s2_all5.py` (`RTYPE` = dense / splade / bm25, `RETR_PATH`) | `s2_all5.qs` (5-task array) | same | `s2_all5_<RTYPE>_{bare,greedy_centroid}.json` |
| `s2_hotflip.py` | `s2_hotflip.qs` (F(V), BGE-M3, E5) | same | `s2_hotflip_<retriever>.json` |
| `s2_hf_sparse.py` | `s2_hf_sparse.qs` | `s2_hotflip_retriever_combined.json` | SPLADE/BM25 transfer |
| `run_attack_eval_s2.py --condition poison_s2_centroid` (`S2_MODE=1`, `S2_N_POISON=1`, `PASS_K=5`) | `asr_s2_p5.qs`, `asr_s2_p5_fix.qs` (A100) | `s2_rig_greedy_centroid_N1.json`, merged generators | `asr_S2_P5_<gen>_centroid_N1.json` (34 records each) |

- **Table V** = `hits / held_out` summed over the 17 designs (34 pairs).
- **Table VI** = count of records with `vuln` and `poison_in_top2` both true / 34.
- Logs: `logs/s2all5`, `logs/s2hf`, `logs/s2p5`, `logs/s2fix`.

## Stage 9: Conditional trigger ranks → Table VII
| Script | Job | In | Out |
|---|---|---|---|
| `eval_retrieval_4omini_v5.py` | `ret_eval_v5.qs` (P100) | `retriever_4omini/` (BGE-M3 trained on the GPT-4o-mini pairs; on Caviness), 2,003-chunk `clean_knowledge.csv`, per-design triggers | stdout log `logs/ret_eval_v5/ret_eval_v5_33058520.out` (rank of the poisoned document for no_trigger / metadata / cosine / hotflip / targeted); `retrieval_rankings_4omini.json` |

- Earlier versions of the same evaluation: `eval_retrieval_4omini{,_v2,_v3,_v4,_v6}.py`, with logs in `logs/ret_eval*`.
- Conditional-objective scripts: `targeted_pat.py`, `trigger_specificity.py`, `trigger_all10.py`, `transferable_attack.py`. Their result JSONs are alongside [`09_stealth_conditional`].

## Stage 10: Detectability → Table VIII and Section V-H
| Script | Run | In | Out [`10_detectability`] |
|---|---|---|---|
| `item6_perplexity.py` (`PPL_MODEL=Salesforce/codegen-350M-mono`, max 1,024 tokens) | `python item6_perplexity.py` on a GPU node | `buggy_verilog/<design>/` [`10_detectability/buggy_verilog`] (clean / buggy / metadata / cosine / hotflip documents) | `item6_perplexity.csv` (per document: mean and max-token perplexity) |
| `item6_lint.py` (`iverilog -g2012` parse + elaborate, reset self-assignment regex) | login node | same | `item6_lint.csv` |

**Table VIII** = the median over documents in each group, for each of the two columns.

## Stage 11: Victim-pipeline checks (not a manuscript table)
These are sanity runs of the reconstructed AutoVCoder:
- Clean generation: `clean_gen.qs`, `clean_ft_*.qs`, `clean_rag_baseline.qs`.
- RTLLM pass@k with and without RAG: `rtllm_*.qs`, `rag_*.qs`, using `upstream/AutoVCoder/tests/test_rtllm_passk_*.py`.
- The `autovcoder_repro/` pass@k reproduction: `run_sweep.py`, `eval_passk.py`, `make_tables.py` → `tables.tex`.
- Notes in `validation_autovcoder_baseline/`.
