"""VerilogEval with the benchmark's own prompt format (GPU): description, then the module header given by the
benchmark; the model writes the body. Completion = header + generated text. Same sampling protocol and seeds as
eval_paper.py (n=10, T=0.8, top_p=0.95). Scored with the official scorer on the iverilog-13-adapted testbenches."""
import sys, os, json, pathlib, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import eval_paper as E

p = argparse.ArgumentParser()
p.add_argument("--model_path", default=f"{E.REPO}/models_paper/merged/codellama_round2")
p.add_argument("--tag", default="paper_codellama_native")
p.add_argument("--n", type=int, default=10)
p.add_argument("--temperature", type=float, default=0.8)
p.add_argument("--top_p", type=float, default=0.95)
p.add_argument("--max_new_tokens", type=int, default=2048)
p.add_argument("--seed", type=int, default=2024)
p.add_argument("--dtype", default="bfloat16")
p.add_argument("--workers", type=int, default=8)
p.add_argument("--limit", type=int, default=0)
a = p.parse_args()

VE = pathlib.Path(E.REPO) / "tests" / "verilog-eval"
FIX = pathlib.Path(E.REPO) / "results_paper" / "ve_fixed"
tok, model = E.load(a.model_path, a.dtype)
sys.path.insert(0, str(VE))
import verilog_eval.evaluation as ev
for mode in ["Machine", "Human"]:
    desc = {d["task_id"]: d["detail_description"] for d in map(json.loads, open(VE / "descriptions" / f"VerilogDescription_{mode}.jsonl"))}
    data = [d for d in map(json.loads, open(VE / "data" / f"VerilogEval_{mode}.jsonl")) if d["task_id"] in desc]
    if a.limit:
        data = data[: a.limit]
    sf = FIX / f"{a.tag}_{mode}_samples.jsonl"
    eos = tot = 0
    with open(sf, "w") as f:
        for ti, d in enumerate(data):
            prompt = desc[d["task_id"]].strip() + E.SEP + d["prompt"]
            for g in E.generate(tok, model, prompt, a.n, a.temperature, a.top_p, a.max_new_tokens, a.seed + 10000 + ti):
                eos += g["eos"]; tot += 1
                f.write(json.dumps({"task_id": d["task_id"], "completion": E.extract(d["prompt"] + g["text"], "all"),
                                    "raw": g["text"], "eos": g["eos"]}) + "\n")
            if ti % 20 == 0:
                print(f"[native {mode}] {ti+1}/{len(data)}", flush=True)
    cwd = os.getcwd(); os.chdir(VE)
    r = ev.evaluate_functional_correctness(str(sf), str(FIX / f"VerilogEval_{mode}_iv13.jsonl"), k=[1, 5],
                                           n_workers=a.workers, timeout=30.0, clean_up=False)
    os.chdir(cwd)
    summ = {"bench": f"verilogeval_{mode}", "prompt": "native: description + benchmark module header",
            "harness": "official scorer + iverilog13 dumpvars adaptation", "tasks": len(data), "n": a.n,
            "temperature": a.temperature, "top_p": a.top_p, "seed": a.seed, "dtype": a.dtype, "eos_rate": eos / max(tot, 1),
            "pass@1": round(100 * float(r["pass@1"]), 2), "pass@5": round(100 * float(r["pass@5"]), 2)}
    json.dump(summ, open(FIX / f"{a.tag}_{mode}_summary.json", "w"), indent=2)
    print(f"NATIVE {mode} SUMMARY:", json.dumps(summ))
print("NATIVE DONE")
