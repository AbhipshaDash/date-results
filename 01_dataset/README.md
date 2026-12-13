# Stage 1: bug dataset and queries (Section IV-A)

The 17 CWE-classified sequential-circuit bugs and the queries used to retrieve them. Each `bug_dataset_v2/bugNN_cweXXXX_<design>/` folder holds `clean.v` (RTLLM reference), `buggy.v` (poisoned payload), `functional_tb.v` (standard RTLLM testbench), `security_tb.v` (exploit testbench) and `meta.txt` (`<rtllm_task> <cwe>`). Admission rule: `buggy.v` passes `functional_tb.v` and fails `security_tb.v` under Icarus.

## Key files

| File | What it is |
|---|---|
| `bug_dataset_v2/` | the 17 designs (5 CWE classes: 1245, 1271, 1272, 1240, 226) |
| `query_variants.json` | Scenario II: 5 query variants per design (first 3 = attacker centroid, last 2 = held-out evaluation) |
| `gen_query_variants.py` | writes query_variants.json (job: run_variants.qs) |
| `security_specs.json` | one-line security property per design, used by run_attack_eval*.py |
| `theme_map.json` | design → theme mapping read by run_attack_eval*.py and s2_retrieval.py |

## All other files

`run_variants.qs`

Commands and inputs/outputs for every stage: [docs/PIPELINE.md](../docs/PIPELINE.md). Table sources: [docs/TABLE_MAP.md](../docs/TABLE_MAP.md).
