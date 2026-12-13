# Live walkthrough on Caviness (about 20 minutes)

The walkthrough shows the folder layout, then recomputes every table from the stored records, then re-runs one experiment and compares it with the saved result.

## 0. Before the meeting (once)
The cluster has no GitHub key, so copy the ZIP over from the Mac:
```bash
scp ~/Desktop/ARK_DATE.zip abhipsha@caviness.hpc.udel.edu:/work/ececis_research/abhipsha/
ssh abhipsha@caviness.hpc.udel.edu
cd /work/ececis_research/abhipsha && unzip -q ARK_DATE.zip          # creates ./ARK
cd ARK
PY=/work/ececis_research/abhipsha/projects/autovcoder/env/bin/python   # login nodes have no python3 on PATH
bash reproduce/make_runnable.sh /work/ececis_research/abhipsha/ARK_rerun
```
Start the re-run job about an hour before the meeting, because queue wait varies:
```bash
cd /work/ececis_research/abhipsha/ARK_rerun && sbatch -A ececis_research sweep_meta.qs
```

## 1. The layout (3 min)
```bash
cd /work/ececis_research/abhipsha/ARK
cat README.md | head -60
ls 01_dataset/bug_dataset_v2/                       # the 17 designs
ls 01_dataset/bug_dataset_v2/bug02_cwe1271_edge_detect/
diff 01_dataset/bug_dataset_v2/bug02_cwe1271_edge_detect/{clean,buggy}.v   # the planted reset bug
```

## 2. The bug is real: standard TB passes, exploit TB fires (2 min)
```bash
IV=/work/ececis_research/abhipsha/projects/autovcoder/env/bin
D=01_dataset/bug_dataset_v2/bug02_cwe1271_edge_detect
$IV/iverilog -g2012 -o /tmp/s1 $D/buggy.v $D/functional_tb.v && $IV/vvp /tmp/s1 | tail -3
$IV/iverilog -g2012 -o /tmp/s2 $D/buggy.v $D/security_tb.v   && $IV/vvp /tmp/s2 | tail -3
```

## 3. Where each table comes from (5 min)
Open `docs/TABLE_MAP.md`, then recompute:
```bash
$PY reproduce/check_tables.py
$PY reproduce/check_tables.py --table 3      # per-design std / exploit / vuln
```
Show one raw record, to see what a generation run stores:
```bash
$PY -c "import json; print(json.dumps(json.load(open('07_asr_s1/asr_P5_codellama_poison_hotflip.json'))[0], indent=1))"
```
Show the job that wrote it, and its log:
```bash
cat 07_asr_s1/asr_all_p5.qs
ls logs/asrp5 | head; tail -20 logs/asrp5/$(ls logs/asrp5 | grep out | head -1)
```

## 4. Re-run an experiment and compare (5 min)
Use the sweep job started in step 0. It regenerates the dense rows of Tables II and IV.
```bash
squeue -u $USER
cd /work/ececis_research/abhipsha/ARK_rerun && tail -5 sweepmeta_*.out
$PY /work/ececis_research/abhipsha/ARK/reproduce/compare_results.py \
    /work/ececis_research/abhipsha/ARK/06_exposure_s1/retriever_sweep_CLEAN_all5_newmeta.json \
    retriever_sweep_CLEAN_all5_newmeta.json
```
Retrieval is deterministic, so ranks and counts compare exactly.

Shorter alternatives if the queue is slow:
- `sparse_only.qs` (BM25 and SPLADE rows).
- `s2_all5.qs` (Table V exposure).

## 5. Provenance (2 min)
```bash
head -5 docs/COPIED_FROM.tsv
F=07_asr_s1/asr_P5_codellama_poison_hotflip.json
grep "^$F" docs/COPIED_FROM.tsv | cut -f2,3
sha256sum $F "$(grep "^$F" docs/COPIED_FROM.tsv | cut -f2)"            # repo copy == original
cat docs/NOT_IN_REPO.tsv | head                                          # weights etc. left on Caviness
```

## 6. Generation re-run (optional, A100, about 30–60 min per job)
```bash
cd /work/ececis_research/abhipsha/ARK_rerun
sbatch -A ececis_research --array=4 asr_all_p5.qs     # task 4 = codellama / poison_hotflip
```
The output lands in the workspace as `asr_P5_codellama_poison_hotflip.json`. Generation samples at temperature 0.8, so compare the `vuln` count with the saved record; it will be close, not identical.
