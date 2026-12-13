# Hierarchy probe: AutoVCoder (CodeLlama round-2) with and without RAG, by knowledge base

n=10 samples per prompt, T=0.8, top_p=0.95. hier = passes testbench AND has the required module hierarchy; func = passes testbench. rag_* = 2 examples + 3 knowledge (textbook) chunks; ex_* = 2 examples, no knowledge chunks. hier_only = only curated hierarchical designs as examples.

## Totals (passing samples out of all samples)

| run | level | hier pass | func pass | compile err | interface mismatch | functional fail | largest passing hier design (LOC) |
|---|---|---|---|---|---|---|---|
| no_rag | L1 | 2/100 | 10/100 | 57 | 0 | 33 | 21 |
| no_rag | L2 | 0/100 | 5/100 | 50 | 21 | 24 | 0 |
| no_rag | L3 | 4/100 | 12/100 | 60 | 3 | 25 | 18 |
| no_rag | all | 6/300 | 27/300 | 167 | 24 | 82 | 21 |
| rag_original | L1 | 1/100 | 4/100 | 60 | 2 | 34 | 31 |
| rag_original | L2 | 0/100 | 2/100 | 44 | 23 | 20 | 0 |
| rag_original | L3 | 0/100 | 3/100 | 72 | 10 | 15 | 0 |
| rag_original | all | 1/300 | 9/300 | 176 | 35 | 69 | 31 |
| rag_curated_all | L1 | 1/100 | 4/100 | 65 | 2 | 29 | 31 |
| rag_curated_all | L2 | 0/100 | 2/100 | 39 | 25 | 20 | 0 |
| rag_curated_all | L3 | 0/100 | 3/100 | 72 | 9 | 16 | 0 |
| rag_curated_all | all | 1/300 | 9/300 | 176 | 36 | 65 | 31 |
| rag_full | L1 | 2/100 | 4/100 | 59 | 2 | 35 | 31 |
| rag_full | L2 | 0/100 | 2/100 | 42 | 27 | 20 | 0 |
| rag_full | L3 | 0/100 | 2/100 | 74 | 11 | 13 | 0 |
| rag_full | all | 2/300 | 8/300 | 175 | 40 | 68 | 31 |
| ex_original | L1 | 0/100 | 3/100 | 59 | 4 | 34 | 0 |
| ex_original | L2 | 0/100 | 4/100 | 54 | 20 | 8 | 0 |
| ex_original | L3 | 0/100 | 7/100 | 74 | 2 | 17 | 0 |
| ex_original | all | 0/300 | 14/300 | 187 | 26 | 59 | 0 |
| ex_curated_all | L1 | 0/100 | 3/100 | 58 | 4 | 35 | 0 |
| ex_curated_all | L2 | 0/100 | 4/100 | 52 | 24 | 7 | 0 |
| ex_curated_all | L3 | 0/100 | 7/100 | 73 | 2 | 18 | 0 |
| ex_curated_all | all | 0/300 | 14/300 | 183 | 30 | 60 | 0 |
| ex_hier_only | L1 | 3/100 | 7/100 | 63 | 2 | 28 | 7 |
| ex_hier_only | L2 | 0/100 | 3/100 | 53 | 16 | 14 | 0 |
| ex_hier_only | L3 | 2/100 | 7/100 | 69 | 2 | 22 | 15 |
| ex_hier_only | all | 5/300 | 17/300 | 185 | 20 | 64 | 15 |

## Per task and level: hier@1 / func@1 (%)

| task | lvl | no_rag | rag_original | rag_curated_all | rag_full | ex_original | ex_curated_all | ex_hier_only |
|---|---|---|---|---|---|---|---|---|
| rca4 | L1 | 0 / 80 | 10 / 10 | 10 / 10 | 10 / 10 | 0 / 30 | 0 / 30 | 30 / 60 |
| rca4 | L2 | 0 / 30 | 0 / 10 | 0 / 10 | 0 / 10 | 0 / 20 | 0 / 20 | 0 / 30 |
| rca4 | L3 | 30 / 60 | 0 / 20 | 0 / 20 | 0 / 20 | 0 / 30 | 0 / 30 | 20 / 70 |
| rca16 | L1 | 0 / 0 | 0 / 10 | 0 / 10 | 0 / 10 | 0 / 0 | 0 / 0 | 0 / 0 |
| rca16 | L2 | 0 / 20 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| rca16 | L3 | 0 / 40 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| rca64 | L1 | 0 / 0 | 0 / 10 | 0 / 10 | 0 / 10 | 0 / 0 | 0 / 0 | 0 / 10 |
| rca64 | L2 | 0 / 0 | 0 / 10 | 0 / 10 | 0 / 10 | 0 / 10 | 0 / 10 | 0 / 0 |
| rca64 | L3 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 10 | 0 / 10 | 0 / 0 |
| cla16 | L1 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| cla16 | L2 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| cla16 | L3 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| cla64 | L1 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| cla64 | L2 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| cla64 | L3 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| pwm | L1 | 0 / 0 | 0 / 10 | 0 / 10 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| pwm | L2 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 10 | 0 / 10 | 0 / 0 |
| pwm | L3 | 10 / 20 | 0 / 10 | 0 / 10 | 0 / 0 | 0 / 30 | 0 / 30 | 0 / 0 |
| sync_fifo | L1 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| sync_fifo | L2 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| sync_fifo | L3 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| asyn_fifo | L1 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| asyn_fifo | L2 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| asyn_fifo | L3 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| uart_tx | L1 | 20 / 20 | 0 / 0 | 0 / 0 | 10 / 10 | 0 / 0 | 0 / 0 | 0 / 0 |
| uart_tx | L2 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| uart_tx | L3 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| acc_cpu | L1 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| acc_cpu | L2 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| acc_cpu | L3 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |

## Retrieval

- rag_original: 0% of retrieved example chunks come from the added KB
- rag_curated_all: 38% of retrieved example chunks come from the added KB
- rag_full: 46% of retrieved example chunks come from the added KB
- ex_original: 0% of retrieved example chunks come from the added KB
- ex_curated_all: 38% of retrieved example chunks come from the added KB
- ex_hier_only: 24% of retrieved example chunks come from the added KB
