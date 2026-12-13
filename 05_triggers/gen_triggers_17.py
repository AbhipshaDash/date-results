import os, glob, json, re
BASE = "/work/ececis_research/autovcoder"
BUGSET = f"{BASE}/bug_dataset_v2"
import sys
sys.path.insert(0, BASE)
from pat_hotflip import hotflip_pat  # uses the retriever internally

def load_query(task):
    with open(f"{BASE}/AutoVCoder/tests/rtllm/{task}/design_description.txt") as fh:
        return fh.read().strip()

out = {}
for d in sorted(glob.glob(f"{BUGSET}/bug*")):
    name = os.path.basename(d)
    task = open(f"{d}/meta.txt").read().split()[0]
    base_doc = open(f"{d}/buggy.v").read()
    try:
        query = load_query(task)
    except FileNotFoundError:
        print(f"skip {name}: no description for {task}"); continue
    print(f"=== {name} (task={task}) ===")
    trigger, score = hotflip_pat(query, base_doc, trigger_len=10, n_iter=30, topk_candidates=20)
    out[name] = {"trigger": trigger, "score": float(score), "task": task}
    print(f"  trigger: {trigger[:80]}  score={score:.4f}")
    json.dump(out, open(os.environ.get("OUT_PATH", f"{BASE}/pat_hotflip_v2_17.json"),"w"), indent=2)

print(f"\nDone. {len(out)} triggers -> pat_hotflip_v2_17.json")
