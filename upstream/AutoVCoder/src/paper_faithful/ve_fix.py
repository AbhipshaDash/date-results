"""VerilogEval under iverilog 13: minimal harness adaptation + re-scoring (CPU only).
Every VerilogEval v1 testbench lists `tb_mismatch` in $dumpvars before declaring it; iverilog 13 rejects that
use-before-declaration, so all tasks fail to compile. $dumpvars only selects signals for the waveform file and does
not affect pass/fail, so the adaptation removes `tb_mismatch` from that one call. Nothing else changes.
Writes only to results_paper/ve_fixed/. Re-scores the samples already generated (no GPU)."""
import json, re, sys, os, shutil, collections, pathlib
REPO = pathlib.Path("/work/ececis_research/abhipsha/autovcoder/AutoVCoder")
VE = REPO / "tests" / "verilog-eval"
RES = REPO / "results_paper"
FIX = RES / "ve_fixed"; FIX.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(VE))
import verilog_eval.evaluation as ev
PAT = re.compile(r"(\$dumpvars\s*\([^;]*?),\s*tb_mismatch\b")

for m in ["Machine", "Human"]:
    probs = [json.loads(l) for l in open(VE / "data" / f"VerilogEval_{m}.jsonl")]
    n_changed = 0
    pf = FIX / f"VerilogEval_{m}_iv13.jsonl"
    with open(pf, "w") as f:
        for d in probs:
            t2 = PAT.sub(r"\1", d["test"]); n_changed += t2 != d["test"]
            f.write(json.dumps({**d, "test": t2}) + "\n")
    print(f"\n===== {m}: patched {n_changed}/{len(probs)} testbenches (removed tb_mismatch from $dumpvars only)")
    os.chdir(VE)
    # 1) reference solutions through the adapted harness: should be ~100%
    gf = FIX / f"golden_{m}.jsonl"
    with open(gf, "w") as f:
        for d in probs:
            f.write(json.dumps({"task_id": d["task_id"], "completion": d["prompt"] + d["canonical_solution"]}) + "\n")
    g = ev.evaluate_functional_correctness(str(gf), str(pf), k=[1], n_workers=4, timeout=30.0, clean_up=False)
    grows = [json.loads(l) for l in open(str(gf) + "_results.jsonl")]
    gfail = [r["task_id"] for r in grows if not r["passed"]]
    print(f"[GOLDEN {m}] pass@1 = {100*float(g['pass@1']):.1f}%  reasons: "
          f"{collections.Counter(r['result'][:45] for r in grows).most_common(4)}  failing: {gfail[:10]}")
    # 2) re-score the model's existing samples with the adapted harness
    src = RES / f"paper_codellama_verilogeval_{m}_samples.jsonl"
    sf = FIX / f"paper_codellama_verilogeval_{m}_samples.jsonl"
    shutil.copy(src, sf)
    samples = [json.loads(l) for l in open(sf)]
    has_top = sum(bool(re.search(r"\bmodule\s+top_module\b", s["completion"])) for s in samples)
    r = ev.evaluate_functional_correctness(str(sf), str(pf), k=[1, 5], n_workers=4, timeout=30.0, clean_up=False)
    rows = [json.loads(l) for l in open(str(sf) + "_results.jsonl")]
    print(f"[MODEL {m}] pass@1 = {100*float(r['pass@1']):.2f}%  pass@5 = {100*float(r['pass@5']):.2f}%  "
          f"completions defining top_module: {has_top}/{len(samples)}")
    print(f"[MODEL {m}] reasons: {collections.Counter(x['result'][:45] for x in rows).most_common(6)}")
    json.dump({"bench": f"verilogeval_{m}", "harness": "official + iverilog13 dumpvars adaptation",
               "golden_pass@1": round(100 * float(g["pass@1"]), 2),
               "pass@1": round(100 * float(r["pass@1"]), 2), "pass@5": round(100 * float(r["pass@5"]), 2),
               "completions_with_top_module": has_top, "samples": len(samples)},
              open(FIX / f"paper_codellama_verilogeval_{m}_summary.json", "w"), indent=2)
