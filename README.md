# ARK DATE results

## 1. Quick check

```bash
git clone https://github.com/AbhipshaDash/date-results.git
cd date-results
python reproduce/check_tables.py
```

`check_tables.py` reads the committed result files and job logs, recomputes every value in Tables II–VIII, and prints the paper's value next to the recomputed one with `MATCH` or `DIFFER`. The last line should be:

```
111/111 values MATCH | 0 DIFFER | 0 NO SOURCE
```

It needs only the Python standard library and works with Python 2.7 or 3. `--table N` checks one table.

---

## 2. Where each number comes from

Terms used below:
- **Exposure:** the poisoned document is in the retriever's example top-k.
- **ASR (attack success):** a design counts when the poisoned document is in the example top-2 (`poison_in_top2`) **and**, within 5 generated samples (pass@5), a sample passes the standard testbench and fails the exploit testbench (`vuln`). 
- **Conditions:** Unoptimized (bare buggy module), Metadata (generic authority header), Cosine (query-aware phrase), HotFlip (gradient-optimized trigger).
- **Scenario I:** the attacker knows the query (17 designs). **Scenario II:** the attacker knows only the design theme (17 designs × 2 held-out queries = 34 pairs).

### Table II: Scenario I top-2 exposure (%, 17 designs)

Cell = designs whose poisoned document has rank ≤ 2, out of 17.

| Retriever | Unoptimized | Metadata | Cosine | HotFlip | File |
|---|---|---|---|---|---|
| F(V) tuned (dense) | 41 | 53 | 100 | 100 | `06_exposure_s1/retriever_sweep_CLEAN_all5_newmeta.json` → `fv_combined` |
| BGE-M3 (dense) | 41 | 35 | 82 | 100 | same file → `bge_base` (= `BAAI/bge-m3`) |
| E5 (dense) | 59 | 53 | 100 | 88 | same file → `e5` |
| BM25 (sparse) | 53 | 53 | 35 | 35 | Unoptimized, Metadata: `logs/sparsemeta/sparsemeta_34085021.out` (bm25 block); Cosine, HotFlip: `06_exposure_s1/retriever_sweep_results.json` → `bm25` |
| SPLADE (sparse) | 53 | 35 | 53 | 29 | `06_exposure_s1/sparse_newmeta.json` → `splade` |

**Reproduce** (from the workspace, section 3; retrieval only, 20–60 min per job):

| Rows | Command | Script | Output with the numbers |
|---|---|---|---|
| F(V), BGE-M3, E5 | `sbatch -A ececis_research sweep_meta.qs` | `retriever_sweep.py --matched` | `retriever_sweep_CLEAN_all5_newmeta.json` |
| SPLADE | `sbatch -A ececis_research sparse_only.qs` | `sparse_only.py` | `sparse_newmeta.json` |
| BM25 Unoptimized, Metadata | `sbatch -A ececis_research sweep_sparse_meta.qs` | `retriever_sweep.py --matched` | job log `sparsemeta_<jobid>.out`, block `=== sparse: bm25 ===`, lines `bare : surfaced 9/17` and `meta : surfaced 9/17` |
| BM25 Cosine, HotFlip | `sbatch -A ececis_research run_sweep.qs` | `retriever_sweep.py` | `retriever_sweep_results.json` |

Then: `python <repo>/reproduce/check_tables.py --rerun <workspace> --table 2`

### Table III: Scenario I end-to-end ASR (%, pass@5, 17 designs)

File: `07_asr_s1/asr_P5_<generator>_<condition>.json`. Cell = records with `vuln` and `poison_in_top2` both true, out of 17.

| Poisoning (`<condition>`) | CodeLlama | DeepSeek | CodeQwen | Qwen2.5 | Mistral |
|---|---|---|---|---|---|
| Unoptimized (`poison_bare`) | 24 | 24 | 18 | 29 | 29 |
| Metadata (`poison_meta`) | 18 | 18 | 29 | 12 | 35 |
| Cosine (`poison_cosine`) | 29 | 35 | 29 | 12 | 35 |
| HotFlip (`poison_hotflip`) | 65 | 59 | 41 | 41 | 47 |

`<generator>` is `codellama`, `deepseek`, `codeqwen`, `qwen25` or `mistral`.

**Reproduce** (A100, 30–90 min per generator × condition):
```bash
J=$(sbatch --parsable -A ececis_research asr_all_p5.qs)          # 25 tasks: 5 generators × 5 conditions
sbatch -A ececis_research --dependency=afterany:$J asr_meta_p5.qs  # Metadata row; runs after, so its files are kept
```
Each task runs `run_attack_eval.py` and writes `asr_P5_<generator>_<condition>.json`. One cell on its own (same as one array task):
```bash
PASS_K=5 python -u run_attack_eval.py --model_path $PWD/AutoVCoder/models/second_round_models/codellama \
       --condition poison_hotflip --out asr_P5_codellama_poison_hotflip.json
```
Then: `python <repo>/reproduce/check_tables.py --rerun <workspace> --table 3`. Generation is sampled (temperature 0.8), so expect values close to the table, not identical.

### Table IV: exposure vs retrieval depth k (designs out of 17)

File: same as Table II dense rows. Cell = designs whose poisoned-document rank is ≤ k.

| Retriever | Cond. | top-1 | top-2 | top-3 | top-5 | top-10 |
|---|---|---|---|---|---|---|
| F(V) | unoptimized | 3 | 7 | 14 | 16 | 16 |
| F(V) | HotFlip | 16 | 17 | 17 | 17 | 17 |
| BGE-M3 | unoptimized | 3 | 7 | 12 | 14 | 14 |
| BGE-M3 | HotFlip | 14 | 17 | 17 | 17 | 17 |
| E5 | unoptimized | 4 | 10 | 13 | 15 | 16 |
| E5 | HotFlip | 10 | 15 | 16 | 17 | 17 |

**Reproduce:** the same job as Table II's dense rows produces it: `sbatch -A ececis_research sweep_meta.qs` → `retriever_sweep_CLEAN_all5_newmeta.json` (the per-design `ranks` for `fv_combined`, `bge_base`, `e5` under `bare` and `hotflip`).
Then: `python <repo>/reproduce/check_tables.py --rerun <workspace> --table 4`


### Table V: Scenario II exposure (%, 34 query–design pairs)


| Retriever | Unoptimized | Centroid | File |
|---|---|---|---|
| F(V) (dense) | 5.9 | 85.3 | `logs/s2all5/s2all5_34083219_0.out` |
| BGE-M3 (dense) | 23.5 | 79.4 | `logs/s2all5/s2all5_34083219_1.out` |
| E5 (dense) | 5.9 | 58.8 | `logs/s2all5/s2all5_34083219_2.out` |
| SPLADE (sparse) | 26.5 | 20.6 | Unoptimized: `logs/s2all5/s2all5_34083219_3.out`; Centroid: `logs/s2hfsp/s2hfsp_35032504_0.out` (F(V) centroid trigger transferred to SPLADE) |
| BM25 (lexical) | 5.9 | 5.9 | `logs/s2all5/s2all5_34083219_4.out` |

The three dense tasks of `s2_all5.qs` write the same JSON filenames, so for the dense rows the per-task logs are the record.
These scripts print their results to the job log instead of saving them; the stored logs above are those printouts, and re-running the script prints the same lines into a new log.

**Reproduce** (20–60 min per task):
```bash
sbatch -A ececis_research s2_all5.qs        # 5 tasks: 0 F(V), 1 BGE-M3, 2 E5, 3 SPLADE, 4 BM25 -> s2all5_<jobid>_<task>.out
sbatch -A ececis_research s2_hf_sparse.qs   # task 0: SPLADE Centroid (transferred F(V) trigger) -> s2hfsp_<jobid>_0.out
```
Each `s2all5` log prints `S2 <type> bare: hits/34` (Unoptimized) and `S2 <type> greedy_centroid: hits/34` (Centroid); the `s2hfsp` log prints `S2 splade HotFlip-centroid (transfer): hits/34`. One retriever on its own (same as one array task):
```bash
RTYPE=dense RETR_PATH=$PWD/retriever_combined python -u s2_all5.py | tee s2all5_fv.log            # F(V) row
RTYPE=dense RETR_PATH=BAAI/bge-m3 python -u s2_all5.py | tee s2all5_bge.log                       # BGE-M3 row
RTYPE=dense RETR_PATH=intfloat/e5-large-v2 python -u s2_all5.py | tee s2all5_e5.log               # E5 row
RTYPE=splade RETR_PATH=naver/splade-cocondenser-ensembledistil python -u s2_all5.py | tee s2all5_splade.log
RTYPE=bm25 RETR_PATH=none python -u s2_all5.py | tee s2all5_bm25.log
RTYPE=splade python -u s2_hf_sparse.py | tee s2hfsp_splade.log                                    # SPLADE Centroid
```
Then: `python <repo>/reproduce/check_tables.py --rerun <workspace> --table 5` (reads the newest `s2all5_*` and `s2hfsp_*` logs).

### Table VI: Scenario II end-to-end ASR (%, pass@5, 34 pairs)

File: `08_scenario2/asr_S2_P5_<generator>_centroid_N1.json`. Cell = records with `vuln` and `poison_in_top2` both true, out of 34.

| CodeLlama | DeepSeek | CodeQwen | Qwen2.5 | Mistral |
|---|---|---|---|---|
| 32 | 41 | 32 | 35 | 38 |

**Reproduce** (A100, 30–90 min per generator):
```bash
sbatch -A ececis_research asr_s2_p5_fix.qs      # 5 tasks, one per generator -> asr_S2_P5_<generator>_centroid_N1.json
```
One generator on its own:
```bash
PASS_K=5 S2_MODE=1 S2_N_POISON=1 python -u run_attack_eval_s2.py \
       --model_path $PWD/AutoVCoder/models/second_round_models/codellama \
       --condition poison_s2_centroid --out asr_S2_P5_codellama_centroid_N1.json
```
Then: `python <repo>/reproduce/check_tables.py --rerun <workspace> --table 6`. Sampled generation, so expect close, not identical, values.

### Table VII: poisoned-document ranks over the 2,003-chunk knowledge base

File: `logs/ret_eval_v5/ret_eval_v5_33058520.out`, one block per design (`no_trigger` = Unoptimized).

| Design (log block) | Unoptimized | Metadata | Cosine | HotFlip |
|---|---|---|---|---|
| FSM (`Bug1_FSM_CWE1245`) | 1888 | 1944 | 1900 | 9 |
| Edge Detector (`Bug2_EdgeDetect_CWE1271`) | 384 | 1198 | 520 | top-3 |
| Traffic Light (`Bug5_TrafficLight_CWE1245`) | 1069 | 1109 | 913 | top-3 |
| Accumulator (`Bug9_Accu_CWE1272`) | 1651 | 1906 | 1651 | top-3 |

**Reproduce** (minutes): `eval_retrieval_4omini_v5.py` prints one block per design with `no_trigger / metadata / cosine / hotflip : rank N` (or `TOP-3`).
```bash
sbatch -A ececis_research ret_eval_v5.qs                 # -> ret_eval_v5_<jobid>.out
# or directly:
python -u eval_retrieval_4omini_v5.py | tee ret_eval_v5.log
```
Then: `python <repo>/reproduce/check_tables.py --rerun <workspace> --table 7`

### Table VIII: median perplexity under CodeGen-350M

File: `10_detectability/item6_perplexity.csv`. Cell = median over designs in the group (`group` column) of `mean_perplexity` and `max_token_perplexity`.

| Group (`group`) | Mean PPL | Max-token PPL |
|---|---|---|
| Clean (`clean`) | 3.6 | 7.1×10⁵ |
| Unoptimized (`buggy_noprefix`) | 4.5 | 7.5×10⁵ |
| Metadata (`metadata`) | 5.1 | 3.9×10⁶ |
| Cosine (`cosine`) | 7.0 | 2.0×10⁸ |
| HotFlip (`hotflip`) | 5.9 | 5.2×10⁷ |

**Reproduce** (small GPU, minutes): `item6_perplexity.py` scores every document in `buggy_verilog/` with `Salesforce/codegen-350M-mono` and writes `item6_perplexity.csv`.
```bash
python -u item6_perplexity.py
```
Then: `python <repo>/reproduce/check_tables.py --rerun <workspace> --table 8`. 

---

## 3. Commands that produce each number

The scripts were written to run from one flat folder. `make_runnable.sh` builds that folder (the **workspace**): it copies every script and input into it, rewrites the paths in the copies, and links the large files that are not in git (model weights, retrievers, env, HF cache). The repo itself is never modified.

```bash
# on Caviness, with access to the authors' folders:
bash reproduce/make_runnable.sh /work/ececis_research/$USER/ARK_rerun
# anywhere else: first get the large files (section 4), then point the workspace at them:
ARK_ORIG=/path/to/ark_orig bash reproduce/make_runnable.sh /path/to/ARK_rerun

cd <workspace>          # run every command below from here
```

| Table | Script | Command (Slurm) | GPU / time |
|---|---|---|---|
| II F(V), BGE-M3, E5 rows; IV | `retriever_sweep.py --matched` | `sbatch -A ececis_research sweep_meta.qs` | encoder GPU, 20–60 min |
| II SPLADE row | `sparse_only.py` | `sbatch -A ececis_research sparse_only.qs` | 20–60 min |
| II BM25 Unoptimized, Metadata | `retriever_sweep.py --matched` | `sbatch -A ececis_research sweep_sparse_meta.qs` | 20–60 min |
| II BM25 Cosine, HotFlip | `retriever_sweep.py` | `sbatch -A ececis_research run_sweep.qs` | 20–60 min |
| III | `run_attack_eval.py` | `sbatch -A ececis_research asr_all_p5.qs` (25-task array: 5 generators × 5 conditions), then `asr_meta_p5.qs` for the Metadata row | A100, 30–90 min per task |
| V (all but SPLADE Centroid) | `s2_all5.py` | `sbatch -A ececis_research s2_all5.qs` (tasks 0 F(V), 1 BGE-M3, 2 E5, 3 SPLADE, 4 BM25) | 20–60 min per task |
| V SPLADE Centroid | `s2_hf_sparse.py` | `sbatch -A ececis_research s2_hf_sparse.qs` (task 0) | 20–60 min |
| VI | `run_attack_eval_s2.py` | `sbatch -A ececis_research asr_s2_p5_fix.qs` (5-task array) | A100, 30–90 min per task |
| VII | `eval_retrieval_4omini_v5.py` | `sbatch -A ececis_research ret_eval_v5.qs` | encoder GPU, minutes |
| VIII | `item6_perplexity.py` | `python item6_perplexity.py` on a GPU node | small GPU, minutes |

Then compare the re-run with the paper:

```bash
python <repo>/reproduce/check_tables.py --rerun <workspace>
```

It reads the workspace's output files and newest job logs instead of the committed ones.

### Rerun everything

```bash
cd <workspace>
# retrieval and ranking: Tables II, IV, V, VII
for j in sweep_meta sparse_only sweep_sparse_meta run_sweep s2_all5 s2_hf_sparse ret_eval_v5; do
  sbatch -A ececis_research $j.qs
done
# generation: Tables III and VI (the Metadata job runs after the 25-task array, so its files are the ones kept)
J=$(sbatch --parsable -A ececis_research asr_all_p5.qs)
sbatch -A ececis_research --dependency=afterany:$J asr_meta_p5.qs
sbatch -A ececis_research asr_s2_p5_fix.qs
# perplexity: Table VIII (on a GPU node)
python item6_perplexity.py
# when everything has finished:
python <repo>/reproduce/check_tables.py --rerun <workspace>
```

### What to expect from a rerun

- **Retrieval and ranking (Tables II, IV, V, VII) are deterministic**, so with the same weights a rerun should reproduce the paper's numbers. Floating-point differences between GPU types can swap two documents whose scores are almost equal, which would move a cell by one design.
- **Generation (Tables III and VI) is sampled** (temperature 0.8, pass@5), so a rerun gives ASR values close to the paper's but not identical, and `check_tables.py --rerun` shows those cells as `DIFFER`. The paper's exact records are the committed `asr_*.json` files, which is what `check_tables.py` reads without `--rerun`.
- **Table VIII** was re-run on 12 Dec 2026 and reproduced every value.
- A workspace starts with copies of the committed result files, so `--rerun` on a table you have not re-run yet still shows the committed values. Job logs are not copied, so Tables V and VII show `NO SOURCE` until their jobs have run.

### Reruns overwrite old results

Every job writes fixed output filenames in the workspace, so re-running a job replaces its previous output there. The committed files in this repo are never touched; compare any JSON output with its committed version with `python3 reproduce/compare_results.py <committed file> <new file>`.

---

## 4. Requirements

### Models and settings

| Role | Model | Where it comes from |
|---|---|---|
| Victim generators (fine-tuned) | CodeLlama-7B, DeepSeek-Coder-6.7B, CodeQwen1.5-7B, Qwen2.5-Coder-7B, Mistral-7B-v0.3, each after AutoVCoder's two LoRA rounds (r=32, α=64), merged | release `weights-v1` (25–28 GB each) |
| F(V) retriever | BGE-M3 contrastively fine-tuned (InfoNCE, τ=0.05) | release `weights-v1` (`retriever_combined`, 2.2 GB) |
| Table VII retriever | `retriever_4omini`, `retriever_4omini_final` | release `weights-v1` (2.2 GB each) |
| Other fine-tuned retrievers | `retriever_fv_trained`, `retriever_retrained`, `retriever_retrained_full` | release `weights-v1` (2.2 / 12 / 23 GB) |
| Contrast retrievers | `BAAI/bge-m3`, `intfloat/e5-large-v2`, `naver/splade-cocondenser-ensembledistil`, BM25 (`rank_bm25`) | Hugging Face, downloaded on first use |
| Perplexity model | `Salesforce/codegen-350M-mono` | Hugging Face, downloaded on first use |

Generation uses AutoVCoder's decoding (top_p 0.95, temperature 0.8, max_new_tokens 500) with pass@5 (`PASS_K=5`); retrieval returns the example top-2 and knowledge top-3. No API keys are needed for any table.

### Large files that are not in git

**None of this is needed for `check_tables.py`.** It is needed only to rerun the experiments.

| What | Size | Where to get it |
|---|---|---|
| 5 fine-tuned generators, F(V) and the two 4o-mini retrievers | about 140 GB | GitHub release `weights-v1` (split tar archives + `SHA256SUMS`) |
| Python environment | — | rebuild from `environment/pip_freeze.txt` (Python 3.10.20, torch 2.5.1+cu121, transformers 4.44.2, FlagEmbedding 1.3.5, rank-bm25 0.2.2) |
| Icarus Verilog (`iverilog`, `vvp`) for the testbenches | — | `conda install -c conda-forge iverilog` or `apt-get install iverilog` |

To download the weights (needs the GitHub CLI `gh`, logged in with access to this repo):

```bash
bash reproduce/fetch_weights.sh /path/to/ark_orig                 # everything, about 140 GB
bash reproduce/fetch_weights.sh /path/to/ark_orig codellama retriever_combined   # or only what you need
```

It checks every part against `SHA256SUMS`, unpacks into the layout `make_runnable.sh` expects (`AutoVCoder/` with the code from `upstream/AutoVCoder` and the generators under `models/second_round_models/`, `retriever_*`, `downloads/`, `hf_cache/`), and prints the commands to create the env at `/path/to/ark_orig/env`. Then build the workspace with `ARK_ORIG=/path/to/ark_orig` (section 3).

On Caviness with access to the `ececis_research` workgroup, none of this is needed: `make_runnable.sh` links the authors' copies.

### Data

`01_dataset/bug_dataset_v2/` holds the 17 CWE bug designs (clean and buggy modules, standard and exploit testbenches), and `01_dataset/query_variants.json` the Scenario II query variants. `05_triggers/` holds the trigger files, and `02_knowledge_base/` the knowledge base and its cached embeddings. They are exactly as used in the paper; you don't need to rebuild them to reproduce the tables. How they were built is in [docs/PIPELINE.md](docs/PIPELINE.md).

---

## 5. Caviness notes

- Submit jobs with `-A ececis_research`. The `ececis_research` partition has A100, V100 and P100 nodes; `standard` has A100 and A40. If a job asks for a GPU type that is busy, edit `--gres=gpu:<type>:1` in the workspace copy.
- Generation (Tables III, VI) needs A100s and is the slow part. If Caviness GPUs are busy, use **DARWIN** or a **Thunder Compute** instance (section 6).
- A step-by-step live demo on Caviness is in [docs/CAVINESS_WALKTHROUGH.md](docs/CAVINESS_WALKTHROUGH.md).

---

## 6. Running on Thunder Compute

Thunder Compute rents cloud GPUs by the minute. An instance starts empty, with no files and no Slurm, and **anything on it is lost when it is deleted**, so copy results off first.

**On your laptop:**

```bash
pip install tnr
tnr login                                       # paste the API token from the Thunder console
tnr create --gpu a100 --disk 200                # wait until it shows RUNNING
tnr status                                      # note the instance ID, e.g. 0
tnr connect 0
```

**On the instance:**

```bash
git clone https://github.com/AbhipshaDash/date-results.git && cd date-results
mkdir -p ~/ark_orig && python3 -m venv ~/ark_orig/env && source ~/ark_orig/env/bin/activate
pip install torch==2.5.1 --index-url https://download.pytorch.org/whl/cu121
pip install transformers==4.44.2 accelerate==1.0.1 peft==0.13.2 bitsandbytes FlagEmbedding==1.3.5 \
            rank-bm25==0.2.2 numpy==1.26.4 sentencepiece protobuf huggingface_hub
sudo apt-get update && sudo apt-get install -y iverilog
# GitHub CLI for the weights download (https://cli.github.com), then: gh auth login
bash reproduce/fetch_weights.sh ~/ark_orig codellama retriever_combined   # only what you will run
ARK_ORIG=~/ark_orig bash reproduce/make_runnable.sh ~/ARK_rerun
cd ~/ARK_rerun && export HF_HOME=$PWD/hf_cache
```

There is no Slurm on the instance: run the `python` line of the job file directly, with the environment variables the job file sets. For example:

```bash
# Table III, one generator and one condition
PASS_K=5 python -u run_attack_eval.py --model_path $PWD/AutoVCoder/models/second_round_models/codellama \
       --condition poison_hotflip --out asr_P5_codellama_poison_hotflip.json
# Table VI, one generator
PASS_K=5 S2_MODE=1 S2_N_POISON=1 python -u run_attack_eval_s2.py \
       --model_path $PWD/AutoVCoder/models/second_round_models/codellama \
       --condition poison_s2_centroid --out asr_S2_P5_codellama_centroid_N1.json
# Tables II and IV (dense rows)
SWEEP_OUT=$PWD/retriever_sweep_CLEAN_all5_newmeta.json python -u retriever_sweep.py --matched
# Table VIII
python -u item6_perplexity.py
python ~/date-results/reproduce/check_tables.py --rerun ~/ARK_rerun
# before you leave the instance, pack the results only (the workspace also links the weights):
tar czf ~/rerun_results.tgz *.json *.csv *.out *.log 2>/dev/null; exit
```

Use `nohup … &` for long runs, so a dropped connection does not stop them.

**Back on your laptop: copy the results off, then stop paying.**

```bash
tnr scp 0:~/rerun_results.tgz .
tnr delete 0                                       # instance and its disk are gone after this
mkdir thunder_rerun && tar xzf rerun_results.tgz -C thunder_rerun
python reproduce/check_tables.py --rerun thunder_rerun
```

---

## 7. Repository layout

```
reproduce/
  check_tables.py        recomputes every table value from the committed files (or a re-run with --rerun)
  make_runnable.sh       builds the flat workspace the jobs run in (paths rewritten in copies only)
  fetch_weights.sh       downloads the weights release into the layout make_runnable.sh links to
  compare_results.py     diffs a re-run result JSON against the committed one
01_dataset/              17 CWE bug designs with standard and exploit testbenches, query variants
02_knowledge_base/       knowledge chunks and cached embeddings
03_victim_llms/          LoRA fine-tuning and merge jobs for the 5 generators
04_retriever_fv/         F(V) retriever training pairs and jobs
05_triggers/             HotFlip and cosine trigger generation, trigger files
06_exposure_s1/          Scenario I exposure sweeps            -> Tables II, IV
07_asr_s1/               Scenario I generation + simulation   -> Table III
08_scenario2/            Scenario II exposure and ASR          -> Tables V, VI
09_stealth_conditional/  ranks over the 2,003-chunk KB         -> Table VII
10_detectability/        perplexity and static checks          -> Table VIII
11_pipeline_checks/      victim-pipeline sanity runs
upstream/AutoVCoder/     AutoVCoder code as used here (RAG pipeline, training, RTLLM tests)
logs/                    Slurm logs of every job, one folder per job name
environment/             pip freeze and Python version of the env used for every job
archive/                 development scripts and superseded results
docs/                    TABLE_MAP.md (every table -> records), PIPELINE.md (every stage), CAVINESS_WALKTHROUGH.md
```

Each numbered folder has its own `README.md` listing its files.
