CISC484 Final Project — RAG Knowledge Base Poisoning Against Verilog Code Generation
Abhipsha Dash | University of Delaware

CONTENTS:
bug_dataset/   10 CWE-classified hardware bugs, each with clean Verilog, buggy Verilog, 
               standard testbench (from RTLLM), and custom exploit testbench
scripts/
  targeted_pat.py             HotFlip PAT optimization for retrieval adoption
  run_e2e_rag_generation.py   End-to-end RAG attack through full pipeline
  run_clean_rag_baseline.py   Clean RAG baseline generation

results/
  pat_hotflip_results.json        HotFlip trigger optimization results (scores, triggers)
  clean_rag_baseline_results.json Clean baseline generation (0% ASR confirmed)
  targeted_pat_results.json       Targeted conditional attack results (rank gaps)
  e2e_generation_results.json     End-to-end RAG generation log

SYSTEM: University of Delaware Caviness HPC
MODEL:  CodeLlama-7b-hf (AutoVCoder two-round fine-tuned)
RETRIEVER: BAAI/bge-m3
SIMULATOR: Icarus Verilog

  run_poisoned_rag_comparable.py
    Generates Verilog under all four poisoning conditions (no trigger,
    metadata, cosine similarity PAT, HotFlip PAT) using the same prompt
    format for fair comparison. Used to produce the generation results
    in Table 2 of the report.

  fix_metadata_manual.py
    Regenerates metadata and cosine similarity PAT conditions with the
    trigger placed after the natural language description but before the
    Verilog module declaration, to avoid disrupting LLM generation.

  eval_all_bugs.sh
    Shell script that runs Icarus Verilog simulation for all 8 active
    designs across all poisoning conditions, checking both standard
    testbench pass and exploit testbench failure to compute final ASR.
