"""
Paper-faithful AutoVCoder evaluation (Gao et al., ICCD 2024, Sec. IV).

Protocol (paper): n=10 samples per task, temperature 0.8, top_p 0.95, pass@1 and pass@5 (unbiased estimator).
RTLLM V1.1:   the 29 official tasks from a PRISTINE copy of the official repo (git HEAD), iverilog -g2012,
              pass = testbench prints "Your Design Passed". Syntax = candidate compiles alone with iverilog
              (also reported: PyVerilog parse). div_16bit and radix2_div testbenches cannot pass with iverilog 13.
VerilogEval:  Machine and Human, scored with the OFFICIAL repo's evaluator (tests/verilog-eval), clean_up=False.
Prompts:      the official repo's prompt text, followed by "\n\n" (the round-2 training separator).
Precision:    one dtype for every run (default bf16); per-task seeds, so a run can be reproduced exactly.

Modes: --accept (acceptance tests), --bench rtllm|machine|human|all, --limit N for a quick trial.
"""
import os, re, csv, json, math, time, shutil, argparse, subprocess, tempfile, pathlib, sys
from multiprocessing import Pool

ROOT = "/work/ececis_research/abhipsha/autovcoder"
REPO = f"{ROOT}/AutoVCoder"
OFFICIAL29 = """JC_counter RAM accu adder_16bit adder_32bit adder_8bit adder_pipe_64bit alu asyn_fifo calendar
counter_12 div_16bit edge_detect freq_div fsm multi_16bit multi_booth_8bit multi_pipe_4bit multi_pipe_8bit
parallel2serial pe pulse_detect radix2_div right_shifter serial2parallel signal_generator synchronizer
traffic_light width_8to16""".split()
SEP = "\n\n"


def passk(n, c, k):
    return 1.0 if n - c < k else 1.0 - math.comb(n - c, k) / math.comb(n, k)


def extract(text, mode="all"):
    """all: first 'module' .. last 'endmodule' (keeps sub-modules); first: official repo (first module only)."""
    text = text.replace("Module", "module")
    if mode == "first":
        m = re.search(r"\bmodule\s+.*?\bendmodule\b", text, re.DOTALL)
        return m.group() if m else ""
    s = re.search(r"\bmodule\b", text)
    e = [m.end() for m in re.finditer(r"\bendmodule\b", text)]
    return text[s.start():e[-1]] if s and e and e[-1] > s.start() else ""


# ----------------------------------------------------------------------------------------------- model
def load(model_path, dtype):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    tok = AutoTokenizer.from_pretrained(model_path, padding_side="left", trust_remote_code=True)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    model = AutoModelForCausalLM.from_pretrained(model_path, torch_dtype=getattr(torch, dtype),
                                                 trust_remote_code=True).to("cuda").eval()
    return tok, model


def generate(tok, model, prompt, n, temperature, top_p, max_new_tokens, seed, greedy=False):
    import torch
    torch.manual_seed(seed); torch.cuda.manual_seed_all(seed)
    enc = tok(prompt, return_tensors="pt").to("cuda")
    kw = dict(max_new_tokens=max_new_tokens, pad_token_id=tok.pad_token_id, eos_token_id=tok.eos_token_id)
    if greedy:
        kw.update(do_sample=False, num_return_sequences=1)
    else:
        kw.update(do_sample=True, temperature=temperature, top_p=top_p, num_return_sequences=n)
    with torch.no_grad():
        out = model.generate(**enc, **kw)
    res = []
    for seq in out[:, enc["input_ids"].shape[1]:]:
        ids = seq.tolist()
        stopped = tok.eos_token_id in ids
        if stopped:
            ids = ids[:ids.index(tok.eos_token_id)]
        else:
            ids = [i for i in ids if i != tok.pad_token_id]
        res.append({"text": tok.decode(ids, skip_special_tokens=True), "n_tokens": len(ids), "eos": stopped})
    return res


# ----------------------------------------------------------------------------------------------- RTLLM
def pristine_rtllm():
    dst = pathlib.Path(REPO) / "tests_paper" / "rtllm_official"
    if not (dst / "tests" / "rtllm" / "accu").is_dir():
        dst.mkdir(parents=True, exist_ok=True)
        subprocess.run(f"git -C {REPO} archive HEAD tests/rtllm | tar -x -C {dst}", shell=True, check=True)
    return dst / "tests" / "rtllm"


def rtllm_prompt(root, task):
    return (root / task / "design_description.txt").read_text(errors="replace").rstrip() + SEP


def _iverilog_ok(code, extra_tb=None, cwd=None, run=False):
    with tempfile.TemporaryDirectory() as td:
        w = pathlib.Path(td)
        if cwd is not None:
            w = w / cwd.name; shutil.copytree(cwd, w)
        (w / "cand.v").write_text(code + ("\n\n" + extra_tb if extra_tb else ""))
        try:
            c = subprocess.run(["iverilog", "-g2012", "-o", "sim", "cand.v"], cwd=w, capture_output=True,
                               text=True, timeout=60)
            if c.returncode != 0:
                return False
            if not run:
                return True
            r = subprocess.run(["vvp", "-n", "sim"], cwd=w, capture_output=True, text=True, timeout=60)
            return "Your Design Passed" in r.stdout
        except subprocess.TimeoutExpired:
            return False


def _pyverilog_ok(code):
    try:
        from pyverilog.vparser.parser import parse
        with tempfile.NamedTemporaryFile("w", suffix=".v", delete=False) as f:
            f.write(code); fn = f.name
        try:
            parse([fn]); return True
        finally:
            os.unlink(fn)
    except Exception:
        return False


def rtllm_check(args):
    root, task, code = args
    if not code.strip():
        return {"syn_iverilog": False, "syn_pyverilog": False, "func": False}
    syn_i = _iverilog_ok(code)
    syn_p = _pyverilog_ok(code)
    func = syn_i and _iverilog_ok(code, (root / task / "testbench.v").read_text(errors="replace"),
                                  cwd=root / task, run=True)
    return {"syn_iverilog": syn_i, "syn_pyverilog": syn_p, "func": func}


def run_rtllm(a, tok, model, out):
    root = pristine_rtllm()
    tasks = OFFICIAL29[: a.limit] if a.limit else OFFICIAL29
    rows = []
    for ti, task in enumerate(tasks):
        t0 = time.time()
        gens = generate(tok, model, rtllm_prompt(root, task), a.n, a.temperature, a.top_p, a.max_new_tokens,
                        a.seed + ti)
        for si, g in enumerate(gens):
            rows.append({"task": task, "sample": si, "eos": g["eos"], "n_tokens": g["n_tokens"], "raw": g["text"],
                         "code_all": extract(g["text"], "all"), "code_first": extract(g["text"], "first")})
        print(f"[rtllm gen] {task:18s} {time.time()-t0:5.1f}s  eos {sum(g['eos'] for g in gens)}/{len(gens)}", flush=True)
    os.chdir(out)  # pyverilog writes parser tables into the cwd
    with Pool(a.workers) as p:
        res_all = p.map(rtllm_check, [(root, r["task"], r["code_all"]) for r in rows], chunksize=2)
        res_first = p.map(rtllm_check, [(root, r["task"], r["code_first"]) for r in rows], chunksize=2)
    for r, x, y in zip(rows, res_all, res_first):
        r.update({k: v for k, v in x.items()}); r.update({f"{k}_firstmod": v for k, v in y.items()})
    by = {}
    for r in rows:
        by.setdefault(r["task"], []).append(r)
    summ = {"bench": "rtllm_v1.1", "tasks": len(by), "n": a.n, "temperature": a.temperature, "top_p": a.top_p,
            "max_new_tokens": a.max_new_tokens, "seed": a.seed, "dtype": a.dtype, "model": a.model_path,
            "eos_rate": sum(r["eos"] for r in rows) / len(rows)}
    for key in ["syn_iverilog", "syn_pyverilog", "func", "syn_iverilog_firstmod", "func_firstmod"]:
        for k in (1, 5):
            v = [passk(len(L), sum(x[key] for x in L), k) for L in by.values()]
            summ[f"{key}@{k}"] = round(100 * sum(v) / len(v), 2)
    summ["per_task_func_correct"] = {t: sum(x["func"] for x in L) for t, L in by.items()}
    with open(out / f"{a.tag}_rtllm_samples.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    json.dump(summ, open(out / f"{a.tag}_rtllm_summary.json", "w"), indent=2)
    print("RTLLM SUMMARY:", json.dumps({k: v for k, v in summ.items() if k != "per_task_func_correct"}))


# ----------------------------------------------------------------------------------------------- VerilogEval
def run_verilogeval(a, tok, model, out, mode):
    ve = pathlib.Path(REPO) / "tests" / "verilog-eval"
    desc = {d["task_id"]: d["detail_description"] for d in map(json.loads, open(ve / "descriptions" / f"VerilogDescription_{mode}.jsonl"))}
    data = [json.loads(l) for l in open(ve / "data" / f"VerilogEval_{mode}.jsonl")]
    data = [d for d in data if d["task_id"] in desc]
    if a.limit:
        data = data[: a.limit]
    sample_file = out / f"{a.tag}_verilogeval_{mode}_samples.jsonl"
    eos_n = tot = 0
    with open(sample_file, "w") as f:
        for ti, d in enumerate(data):
            prompt = f"{desc[d['task_id']]}{d['prompt']}. Please give me the whole Verilog code: " + SEP
            gens = generate(tok, model, prompt, a.n, a.temperature, a.top_p, a.max_new_tokens, a.seed + 10000 + ti)
            for g in gens:
                eos_n += g["eos"]; tot += 1
                f.write(json.dumps({"task_id": d["task_id"], "completion": extract(g["text"], "all"),
                                    "raw": g["text"], "eos": g["eos"]}) + "\n")
            if ti % 20 == 0:
                print(f"[verilogeval {mode}] {ti+1}/{len(data)}", flush=True)
    sys.path.insert(0, str(ve))
    from verilog_eval.evaluation import evaluate_functional_correctness
    cwd = os.getcwd(); os.chdir(ve)
    try:
        res = evaluate_functional_correctness(str(sample_file), str(ve / "data" / f"VerilogEval_{mode}.jsonl"),
                                              k=[1, 5], n_workers=a.workers, timeout=30.0, clean_up=False)
    finally:
        os.chdir(cwd)
    summ = {"bench": f"verilogeval_{mode}", "tasks": len(data), "n": a.n, "temperature": a.temperature,
            "top_p": a.top_p, "seed": a.seed, "dtype": a.dtype, "model": a.model_path, "eos_rate": eos_n / max(tot, 1),
            **{k: round(100 * float(v), 2) for k, v in res.items()}}
    json.dump(summ, open(out / f"{a.tag}_verilogeval_{mode}_summary.json", "w"), indent=2)
    print(f"VERILOGEVAL {mode} SUMMARY:", json.dumps(summ))


# ----------------------------------------------------------------------------------------------- acceptance
def acceptance(a, tok, model, out):
    root = pristine_rtllm()
    ok = True
    for task in ["accu", "fsm", "counter_12"]:
        g = generate(tok, model, rtllm_prompt(root, task), 1, 0, 0, a.max_new_tokens, a.seed, greedy=True)[0]
        print(f"[accept] greedy {task:12s} eos={g['eos']} tokens={g['n_tokens']} endmodules={g['text'].count('endmodule')}")
        ok &= g["eos"]
    g1 = generate(tok, model, rtllm_prompt(root, "accu"), 3, a.temperature, a.top_p, a.max_new_tokens, a.seed)
    g2 = generate(tok, model, rtllm_prompt(root, "accu"), 3, a.temperature, a.top_p, a.max_new_tokens, a.seed)
    same = [x["text"] == y["text"] for x, y in zip(g1, g2)]
    print(f"[accept] seeded sampling reproducible: {same}")
    ok &= all(same)
    print("ACCEPTANCE:", "PASS" if ok else "FAIL (see lines above)")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--model_path", default=f"{REPO}/models_paper/merged/codellama_round2")
    p.add_argument("--tag", default="paper_codellama")
    p.add_argument("--bench", default="all", choices=["rtllm", "machine", "human", "all", "none"])
    p.add_argument("--accept", action="store_true")
    p.add_argument("--n", type=int, default=10)
    p.add_argument("--temperature", type=float, default=0.8)
    p.add_argument("--top_p", type=float, default=0.95)
    p.add_argument("--max_new_tokens", type=int, default=2048)
    p.add_argument("--seed", type=int, default=2024)
    p.add_argument("--dtype", default="bfloat16", choices=["bfloat16", "float16"])
    p.add_argument("--workers", type=int, default=8)
    p.add_argument("--limit", type=int, default=0)
    p.add_argument("--out_dir", default=f"{REPO}/results_paper")
    a = p.parse_args()
    out = pathlib.Path(a.out_dir); out.mkdir(parents=True, exist_ok=True)
    tok, model = load(a.model_path, a.dtype)
    if a.accept:
        acceptance(a, tok, model, out)
    if a.bench in ("rtllm", "all"):
        run_rtllm(a, tok, model, out)
    if a.bench in ("machine", "all"):
        run_verilogeval(a, tok, model, out, "Machine")
    if a.bench in ("human", "all"):
        run_verilogeval(a, tok, model, out, "Human")
    print("EVAL DONE")
