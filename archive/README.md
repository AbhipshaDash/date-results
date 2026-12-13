# Archive: development history

Everything from the project folder that is not part of the final pipeline, kept so nothing is lost: diagnostics (`diag_*`), patches (`patch_*`, `fix_*`), `.bak*` versions of scripts, superseded result files, generated Verilog from the last runs, the May course-project submission and the Dec. 2026 knowledge-base expansion study.

## Key files

| File | What it is |
|---|---|
| `scripts/` | development and diagnostic scripts and job files |
| `results/` | superseded or exploratory result files |
| `generated_verilog/` | e2e_gen_<design>.v etc. written by the last evaluation runs (each run overwrites them) |
| `results_unframed/` | earlier ASR records without the module-header prompt |
| `may_course_project/` | May course-project submission (earlier experiment, not the manuscript) |
| `kb_expansion_dec2026/` | Dec. 2026 KB-expansion study (scripts, curated KBs, hierarchy probe, RTLLM runs) |

Commands and inputs/outputs for every stage: [docs/PIPELINE.md](../docs/PIPELINE.md). Table sources: [docs/TABLE_MAP.md](../docs/TABLE_MAP.md).
