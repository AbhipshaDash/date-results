# Stage 10: detectability → Table VIII and Section V-H

Perplexity of clean / unoptimized / metadata / cosine / HotFlip documents under CodeGen-350M, and Icarus static checks of the payloads.

## Key files

| File | What it is |
|---|---|
| `item6_perplexity.py` | per-document mean and max-token perplexity (PPL_MODEL=Salesforce/codegen-350M-mono) → item6_perplexity.csv |
| `item6_perplexity.csv` | Table VIII records (medians per group) |
| `item6_lint.py` | Icarus parse/elaborate + reset self-assignment check → item6_lint.csv |
| `item6_lint.csv` | Section V-H static-analysis records |
| `buggy_verilog/` | input documents per design (clean, buggy, prefixed variants, testbenches) |

Commands and inputs/outputs for every stage: [docs/PIPELINE.md](../docs/PIPELINE.md). Table sources: [docs/TABLE_MAP.md](../docs/TABLE_MAP.md).
