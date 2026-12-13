"""VerilogEval scorer diagnosis (CPU only). Read-only except for files in results_paper/ve_diag/."""
import json, sys, os, collections, subprocess, tempfile, pathlib
REPO = pathlib.Path("/work/ececis_research/abhipsha/autovcoder/AutoVCoder")
VE = REPO / "tests" / "verilog-eval"
RES = REPO / "results_paper"
OUT = RES / "ve_diag"; OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(VE))
import verilog_eval, verilog_eval.evaluation as ev
print("verilog_eval imported from:", verilog_eval.__file__)

# 1) failure reasons for the model's samples
for m in ["Machine", "Human"]:
    f = RES / f"paper_codellama_verilogeval_{m}_samples.jsonl_results.jsonl"
    if f.exists():
        rows = [json.loads(l) for l in open(f)]
        c = collections.Counter(r["result"][:50] for r in rows)
        empty = sum(1 for r in rows if not r["completion"].strip())
        print(f"\n[{m}] samples={len(rows)} empty_completions={empty} top results: {c.most_common(6)}")

# 2) raw compiler/simulator output for task 0: reference solution and first model sample
data = [json.loads(l) for l in open(VE / "data" / "VerilogEval_Machine.jsonl")]
d0 = data[0]
model0 = next((json.loads(l)["completion"] for l in open(RES / "paper_codellama_verilogeval_Machine_samples.jsonl")
               if json.loads(l)["task_id"] == d0["task_id"]), "")
for label, comp in [("REFERENCE", d0["prompt"] + d0["canonical_solution"]), ("MODEL", model0)]:
    with tempfile.TemporaryDirectory() as td:
        open(f"{td}/{d0['task_id']}.sv", "w").write(d0["test"] + "\n" + comp)
        r = subprocess.run(f"iverilog -Wall -Winfloop -Wno-timescale -g2012 -o test.vvp {d0['task_id']}.sv; vvp -n test.vvp",
                           shell=True, cwd=td, capture_output=True, text=True, timeout=60)
        print(f"\n---- {label} {d0['task_id']}: stderr ----\n{r.stderr[:800]}\n---- stdout (tail) ----\n{r.stdout[-300:]}")

# 3) official scorer on the reference solutions (should be ~100%)
for m in ["Machine", "Human"]:
    dd = [json.loads(l) for l in open(VE / "data" / f"VerilogEval_{m}.jsonl")]
    sf = OUT / f"golden_{m}.jsonl"
    with open(sf, "w") as f:
        for d in dd:
            f.write(json.dumps({"task_id": d["task_id"], "completion": d["prompt"] + d["canonical_solution"]}) + "\n")
    os.chdir(VE)
    res = ev.evaluate_functional_correctness(str(sf), str(VE / "data" / f"VerilogEval_{m}.jsonl"),
                                             k=[1], n_workers=4, timeout=30.0, clean_up=False)
    rows = [json.loads(l) for l in open(str(sf) + "_results.jsonl")]
    print(f"\n[GOLDEN {m}] pass@1 = {100*float(res['pass@1']):.1f}%  reasons: "
          f"{collections.Counter(r['result'][:50] for r in rows).most_common(5)}")
