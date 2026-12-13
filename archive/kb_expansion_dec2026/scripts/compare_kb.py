#!/usr/bin/env python3
"""Compare hierarchy-probe results: no RAG (results_paper/hier_probe) vs RAG with each KB (kb_expanded/hier_probe_rag_*).
Writes kb_expanded/kb_comparison.md and .json."""
import json, os
from collections import defaultdict

ROOT = "/work/ececis_research/abhipsha/autovcoder"
RUNS = [("no_rag", f"{ROOT}/AutoVCoder/results_paper/hier_probe"),
        ("rag_original", f"{ROOT}/kb_expanded/hier_probe_rag_original"),
        ("rag_curated_all", f"{ROOT}/kb_expanded/hier_probe_rag_curated_all"),
        ("rag_full", f"{ROOT}/kb_expanded/hier_probe_rag_full"),
        ("ex_original", f"{ROOT}/kb_expanded/hier_probe_rag_original_ex"),
        ("ex_curated_all", f"{ROOT}/kb_expanded/hier_probe_rag_curated_all_ex"),
        ("ex_hier_only", f"{ROOT}/kb_expanded/hier_probe_rag_hier_only_ex")]
CATS = ("no_code", "design_compile_error", "interface_mismatch", "functional_fail", "pass")

rows, scored, retr = {}, {}, {}
for name, d in RUNS:
    if os.path.exists(f"{d}/summary.json"):
        rows[name] = {(r["task"], r["level"]): r for r in json.load(open(f"{d}/summary.json"))["rows"]}
        scored[name] = [json.loads(l) for l in open(f"{d}/scored.jsonl")]
    if os.path.exists(f"{d}/retrieval.json"):
        R = json.load(open(f"{d}/retrieval.json"))
        retr[name] = sum(sum(v["new_example"]) for v in R.values()) / max(1, sum(len(v["new_example"]) for v in R.values()))
names = [n for n, _ in RUNS if n in rows]
keys = sorted({k for n in names for k in rows[n]}, key=lambda k: (list(rows[names[0]]).index(k) if k in rows[names[0]] else 999))

L = ["# Hierarchy probe: AutoVCoder (CodeLlama round-2) with and without RAG, by knowledge base", "",
     "n=10 samples per prompt, T=0.8, top_p=0.95. hier = passes testbench AND has the required module hierarchy; "
     "func = passes testbench. rag_* = 2 examples + 3 knowledge (textbook) chunks; ex_* = 2 examples, no knowledge chunks. "
     "hier_only = only curated hierarchical designs as examples.", ""]
L += ["## Totals (passing samples out of all samples)", "", "| run | level | hier pass | func pass | compile err | "
      "interface mismatch | functional fail | largest passing hier design (LOC) |", "|---|---|---|---|---|---|---|---|"]
summary = {}
for n in names:
    for lv in ("L1", "L2", "L3", "all"):
        S = [r for r in scored[n] if lv == "all" or r["level"] == lv]
        c = defaultdict(int)
        for r in S:
            c[r["category"]] += 1
        h = sum(r["hier_pass"] for r in S); f = sum(r["func"] for r in S)
        big = max((r["model_loc"] for r in S if r["hier_pass"]), default=0)
        summary[f"{n}/{lv}"] = {"n": len(S), "hier": h, "func": f, **c, "largest_hier_loc": big}
        L.append(f"| {n} | {lv} | {h}/{len(S)} | {f}/{len(S)} | {c['design_compile_error']} | {c['interface_mismatch']} "
                 f"| {c['functional_fail']} | {big} |")
L += ["", "## Per task and level: hier@1 / func@1 (%)", "",
      "| task | lvl | " + " | ".join(names) + " |", "|---|---|" + "---|" * len(names)]
for k in keys:
    cells = []
    for n in names:
        r = rows[n].get(k)
        cells.append("-" if r is None else f"{r['hier@1']:.0f} / {r['func@1']:.0f}")
    L.append(f"| {k[0]} | {k[1]} | " + " | ".join(cells) + " |")
if retr:
    L += ["", "## Retrieval", ""] + [f"- {n}: {100 * v:.0f}% of retrieved example chunks come from the added KB" for n, v in retr.items()]
open(f"{ROOT}/kb_expanded/kb_comparison.md", "w").write("\n".join(L) + "\n")
json.dump({"summary": summary, "retrieval_new_fraction": retr}, open(f"{ROOT}/kb_expanded/kb_comparison.json", "w"), indent=1)
print("\n".join(L))
