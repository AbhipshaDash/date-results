import json, re, os, sys, pathlib
CANDS=["/work/ececis_research/abhipsha/autovcoder/AutoVCoder", os.path.join(os.getcwd(),"AutoVCoder")]
REPO=next((pathlib.Path(p) for p in CANDS if os.path.exists(p)), pathlib.Path(CANDS[0]))
VE=REPO/"tests"/"verilog-eval"; RES=REPO/"results_paper"; FIX=RES/"ve_fixed"
sys.path.insert(0,str(VE)); import verilog_eval.evaluation as ev
os.chdir(VE)
def norm_top(c):
    if re.search(r"\bmodule\s+top_module\b", c): return c           # already correct
    return re.sub(r"\bmodule\s+\w+", "module top_module", c, count=1) # rename first module
for m in ["Machine","Human"]:
    pf=FIX/f"VerilogEval_{m}_iv13.jsonl"; src=RES/f"paper_codellama_verilogeval_{m}_samples.jsonl"
    if not (pf.exists() and src.exists()):
        print(f"[{m}] MISSING: {pf if not pf.exists() else src}"); continue
    samples=[json.loads(l) for l in open(src)]
    sf=FIX/f"paper_codellama_verilogeval_{m}_renamed.jsonl"; before=0
    with open(sf,"w") as f:
        for s in samples:
            before+=bool(re.search(r"\bmodule\s+top_module\b",s["completion"]))
            f.write(json.dumps({"task_id":s["task_id"],"completion":norm_top(s["completion"])})+"\n")
    after=sum(bool(re.search(r"\bmodule\s+top_module\b",norm_top(s["completion"]))) for s in samples)
    r=ev.evaluate_functional_correctness(str(sf),str(pf),k=[1,5],n_workers=4,timeout=30.0,clean_up=False)
    print(f"[{m}] top_module {before}->{after}/{len(samples)}   pass@1 {100*float(r['pass@1']):.2f}   pass@5 {100*float(r['pass@5']):.2f}")
