#!/usr/bin/env python3
"""run_sweep.py -- orchestrate the AutoVCoder reproduction sweep."""
import argparse, json, os, subprocess, sys

MODELS = {
    "codellama": {
        "base": "/path/codellama-7b",
        "r1":   "/path/ckpts/codellama-r1",
        "r2":   "/path/ckpts/codellama-r2",
        "r1r2": "/path/ckpts/codellama-r1r2",
        "norag": "/path/ckpts/codellama-r1r2",
        "er":    "/path/ckpts/codellama-r1r2",
        "kr":    "/path/ckpts/codellama-r1r2",
        "erkr":  "/path/ckpts/codellama-r1r2",
    },
    "deepseek":  {k: None for k in ["base","r1","r2","r1r2","norag","er","kr","erkr"]},
    "codeqwen":  {k: None for k in ["base","r1","r2","r1r2","norag","er","kr","erkr"]},
}
TWO_ROUND = ["base","r1","r2","r1r2"]
RETRIEVER = ["norag","er","kr","erkr"]
DEFAULT_EVAL = (f"{sys.executable} -I {os.path.join(os.path.dirname(__file__),'eval_passk.py')} "
               "--model {model_path} --benchmark {benchmark} --config {config} "
               "--data-dir {data_dir} --out {out}")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", default=["codellama"], choices=list(MODELS))
    ap.add_argument("--axis", choices=["tworound","retriever","both"], default="tworound")
    ap.add_argument("--benchmarks", nargs="+", default=["em","eh","rtllm"], choices=["em","eh","rtllm"])
    ap.add_argument("--data-dir", default="{benchmark}")
    ap.add_argument("--eval-cmd", default=DEFAULT_EVAL)
    ap.add_argument("--out", default="results.json")
    ap.add_argument("--workdir", default="cells")
    args = ap.parse_args()
    configs = TWO_ROUND if args.axis=="tworound" else RETRIEVER if args.axis=="retriever" else TWO_ROUND+RETRIEVER
    os.makedirs(args.workdir, exist_ok=True)
    results = []
    for model in args.models:
        for cfg in configs:
            ckpt = MODELS[model].get(cfg)
            if not ckpt:
                print(f"[skip] {model}/{cfg}: no checkpoint set", file=sys.stderr); continue
            for bench in args.benchmarks:
                out = os.path.join(args.workdir, f"{model}_{cfg}_{bench}.json")
                cmd = args.eval_cmd.format(model_path=ckpt, benchmark=bench, config=cfg,
                        out=out, data_dir=args.data_dir.format(benchmark=bench))
                print(f"[run ] {model}/{cfg}/{bench}\n       {cmd}", file=sys.stderr)
                r = subprocess.run(cmd, shell=True)
                if r.returncode != 0 or not os.path.isfile(out):
                    print(f"[FAIL] {model}/{cfg}/{bench} rc={r.returncode}", file=sys.stderr); continue
                rec = json.load(open(out)); rec["model"]=model; rec["config"]=cfg; rec["benchmark"]=bench
                results.append(rec)
    with open(args.out,"w") as f: json.dump(results, f, indent=2)
    print(f"\n[done] {len(results)} cells -> {args.out}")
    print(f"       next: python make_tables.py {args.out} --latex tables.tex")

if __name__ == "__main__": main()
