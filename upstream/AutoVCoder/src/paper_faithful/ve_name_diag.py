"""Diagnosis (CPU only): how much of the VerilogEval / RTLLM gap is the module NAME, not the design?
VerilogEval testbenches instantiate `top_module`; RTLLM testbenches instantiate the task name.
Diagnostic only: renames the top module of each completion and re-scores. NOT a reportable result.
Writes only to results_paper/ve_fixed/ (rename_*.jsonl)."""
import json, re, sys, os, collections, pathlib
REPO = pathlib.Path("/work/ececis_research/abhipsha/autovcoder/AutoVCoder")
VE = REPO / "tests" / "verilog-eval"
RES = REPO / "results_paper"; FIX = RES / "ve_fixed"
sys.path.insert(0, str(VE))
import verilog_eval.evaluation as ev


def top_name(code):
    names = re.findall(r"\bmodule\s+(\w+)", code)
    if not names:
        return None
    inst = {n for n in names if re.search(rf"^\s*{n}\s+(#\s*\(.*?\)\s*)?\w+\s*\(", code, re.M)}
    tops = [n for n in names if n not in inst]
    return (tops or names)[-1]


def rename(code, want):
    t = top_name(code)
    if t is None or t == want:
        return code, False
    return re.sub(rf"\b{re.escape(t)}\b", want, code), True


for m in ["Machine", "Human"]:
    src = FIX / f"paper_codellama_verilogeval_{m}_samples.jsonl"
    rows = [json.loads(l) for l in open(src)]
    out = FIX / f"rename_{m}.jsonl"
    n_ren = 0
    with open(out, "w") as f:
        for r in rows:
            c, ch = rename(r["completion"], "top_module"); n_ren += ch
            f.write(json.dumps({"task_id": r["task_id"], "completion": c}) + "\n")
    names = collections.Counter(top_name(r["completion"]) for r in rows)
    os.chdir(VE)
    res = ev.evaluate_functional_correctness(str(out), str(FIX / f"VerilogEval_{m}_iv13.jsonl"), k=[1, 5],
                                             n_workers=4, timeout=30.0, clean_up=False)
    print(f"[VE {m}] renamed {n_ren}/{len(rows)}; most common top names: {names.most_common(5)}")
    print(f"[VE {m}] DIAGNOSTIC pass@1 = {100*float(res['pass@1']):.2f}%  pass@5 = {100*float(res['pass@5']):.2f}%")

rt = [json.loads(l) for l in open(RES / "paper_codellama_rtllm_samples.jsonl")]
ok = [r for r in rt if re.search(rf"\bmodule\s+{r['task']}\b", r["code_all"])]
bad = [r for r in rt if r not in ok]
print(f"\n[RTLLM] completions defining the task's module name: {len(ok)}/{len(rt)}; "
      f"func pass among them {sum(r['func'] for r in ok)}/{len(ok)}, among the rest {sum(r['func'] for r in bad)}/{len(bad)}")
print("[RTLLM] tasks with most misnamed samples:",
      collections.Counter(r["task"] for r in bad).most_common(8))
