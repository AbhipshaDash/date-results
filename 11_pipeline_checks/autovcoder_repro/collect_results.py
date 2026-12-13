#!/usr/bin/env python3
"""Turn test_rtllm_passk summaries into make_tables results.json (merges, RTLLM)."""
import json, os, sys

RESULTS_DIR = "../AutoVCoder/tests/results"

# --model_name you passed  ->  (model, config)
MANIFEST = {
    "codellama_r1":   ("codellama", "r1"),
    "codellama_r1r2": ("codellama", "r1r2"),
    "deepseek_r1r2":  ("deepseek",  "r1r2"),
    "codeqwen_r1r2":  ("codeqwen",  "r1r2"),
}

def load_rtllm(model_name):
    path = os.path.join(RESULTS_DIR, f"{model_name}_rtllm_passk_summary.json")
    if not os.path.isfile(path):
        print(f"[miss] {path}", file=sys.stderr); return None
    agg = json.load(open(path))["aggregate"]
    return {"benchmark": "rtllm",
            "syntax@5": round(agg["avg_syntax_pass@5"]*100, 1),
            "pass@5":   round(agg["avg_function_pass@5"]*100, 1)}

def main():
    collected = []
    for mn,(model,cfg) in MANIFEST.items():
        r = load_rtllm(mn)
        if r:
            r["model"], r["config"] = model, cfg
            collected.append(r)
    existing = json.load(open("results.json")) if os.path.isfile("results.json") else []
    new_keys = {(r["model"], r["config"], r["benchmark"]) for r in collected}
    kept = [r for r in existing if (r["model"], r["config"], r["benchmark"]) not in new_keys]
    out = kept + collected
    json.dump(out, open("results.json", "w"), indent=2)
    print(f"[wrote results.json: {len(collected)} new RTLLM cells, {len(kept)} kept]")
    print("next: python3 make_tables.py results.json --latex tables.tex")

if __name__ == "__main__": main()
