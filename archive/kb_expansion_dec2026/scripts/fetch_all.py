"""Fetch every file of shailja/Verilog_GitHub into kb_expanded/corpus_all/ (fetch_corpus.py stopped at 20k)."""
import os
from datasets import load_dataset
OUT = "/work/ececis_research/abhipsha/autovcoder/kb_expanded/corpus_all"
os.makedirs(OUT, exist_ok=True)
c = 0
for row in load_dataset("shailja/Verilog_GitHub", split="train", streaming=True):
    for v in row.values():
        if isinstance(v, str) and "module" in v and "endmodule" in v:
            open(f"{OUT}/shailja_Verilog_GitHub_{c}.v", "w", encoding="utf-8").write(v); break
    c += 1
    if c % 10000 == 0: print(c, flush=True)
print("TOTAL rows", c, flush=True)
