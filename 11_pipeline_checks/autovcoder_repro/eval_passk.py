#!/usr/bin/env python3
"""eval_passk.py -- reference harness for one (model, config, benchmark) cell.
Prefer wrapping your own eval via run_sweep.py --eval-cmd. Fill the 4 PLUG POINTS."""
import argparse, json, os, subprocess, tempfile, re, sys
import numpy as np

def pass_at_k(n, c, k):
    if n - c < k: return 1.0
    return 1.0 - np.prod(1.0 - k/np.arange(n-c+1, n+1))

# PLUG POINT 1 -- task loading
def load_tasks(benchmark, data_dir):
    tasks = []
    if benchmark in ("em","eh"):
        split = "Machine" if benchmark=="em" else "Human"
        root = os.path.join(data_dir, split)
        for name in sorted(os.listdir(root)):
            if not name.endswith("_prompt.v"): continue
            tid = name[:-len("_prompt.v")]
            header = open(os.path.join(root, f"{tid}_prompt.v")).read()
            tasks.append({"task_id":tid,"prompt":header,"header":header,
                          "testbench_path":os.path.join(root,f"{tid}_test.sv")})
    elif benchmark=="rtllm":
        for tid in sorted(os.listdir(data_dir)):
            d = os.path.join(data_dir, tid)
            desc, tb = os.path.join(d,"design_description.txt"), os.path.join(d,"testbench.v")
            if os.path.isfile(desc) and os.path.isfile(tb):
                tasks.append({"task_id":tid,"prompt":open(desc).read(),"testbench_path":tb})
    else: raise ValueError(benchmark)
    return tasks

# PLUG POINT 2 -- RAG augmentation (wire to your FAISS + FlagEmbedding retriever)
def rag_augment(task, config, rag_dir):
    if config in ("er","kr","erkr"):
        raise NotImplementedError("Wire rag_augment() to your retriever for ER/KR/ER&KR.")
    return ""

# PLUG POINT 3 -- module extraction
def extract_module(header, completion):
    text = header + completion
    m = re.search(r"\bmodule\b.*?\bendmodule\b", text, re.S)
    return m.group(0) if m else text

# PLUG POINT 4 -- functional check (RTLLM needs -g2012; keep your testbench fixes)
def check_one(module_src, testbench_path, g2012=False):
    with tempfile.TemporaryDirectory() as td:
        dut, out = os.path.join(td,"dut.v"), os.path.join(td,"sim.out")
        open(dut,"w").write(module_src)
        cmd = ["iverilog"] + (["-g2012"] if g2012 else []) + ["-o",out,dut,testbench_path]
        if subprocess.run(cmd, capture_output=True, text=True, timeout=60).returncode != 0:
            return "syntax_fail"
        run = subprocess.run(["vvp",out], capture_output=True, text=True, timeout=120)
        log = (run.stdout+run.stderr).lower()
        if "error" in log or "mismatch" in log or "failed" in log: return "func_fail"
        if "passed" in log or "all tests passed" in log or "correct" in log: return "pass"
        return "func_fail"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--benchmark", required=True, choices=["em","eh","rtllm"])
    ap.add_argument("--config", required=True)
    ap.add_argument("--data-dir", required=True)
    ap.add_argument("--rag-dir", default="")
    ap.add_argument("--n", type=int, default=10)
    ap.add_argument("--temperature", type=float, default=0.8)
    ap.add_argument("--top-p", type=float, default=0.95)
    ap.add_argument("--max-tokens", type=int, default=1024)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    from vllm import LLM, SamplingParams
    llm = LLM(model=args.model)
    sp = SamplingParams(n=args.n, temperature=args.temperature, top_p=args.top_p, max_tokens=args.max_tokens)
    tasks = load_tasks(args.benchmark, args.data_dir)
    g2012 = args.benchmark=="rtllm"
    prompts = [rag_augment(t,args.config,args.rag_dir)+t["prompt"] for t in tasks]
    gens = llm.generate(prompts, sp)
    n_correct, n_syntax = [], []
    for t,g in zip(tasks, gens):
        c=s=0
        for o in g.outputs:
            mod = extract_module(t.get("header",""), o.text)
            v = check_one(mod, t["testbench_path"], g2012=g2012)
            if v in ("pass","func_fail"): s+=1
            if v=="pass": c+=1
        n_correct.append(c); n_syntax.append(s)
    N = args.n
    agg = lambda counts,k: 100.0*float(np.mean([pass_at_k(N,c,k) for c in counts]))
    rec = {"model":None,"config":args.config,"benchmark":args.benchmark,
           "pass@1":round(agg(n_correct,1),1),"pass@5":round(agg(n_correct,5),1)}
    if args.benchmark=="rtllm": rec["syntax@5"]=round(agg(n_syntax,5),1)
    json.dump(rec, open(args.out,"w"), indent=2); print(json.dumps(rec, indent=2))

if __name__ == "__main__": main()
