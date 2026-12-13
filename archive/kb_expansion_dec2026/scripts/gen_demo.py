#!/usr/bin/env python3
"""Demo: generate a hierarchical design with the AutoVCoder model, test it, save the Verilog.

  python gen_demo.py --task rca4 --level L3 --n 5             # no RAG
  python gen_demo.py --task rca4 --level L1 --n 5 --rag       # RAG with curated hierarchical examples (no textbook chunks)

Tasks: rca4 rca16 rca64 cla16 cla64 pwm sync_fifo asyn_fifo uart_tx acc_cpu
Levels: L1 = submodules given, model writes the top; L2 = all modules in one answer; L3 = one module per prompt, bottom-up.
Prompts, testbenches and the hierarchy check are the probe's (hier_probe.py / hier_tasks.py), unchanged.
Designs are written to kb_expanded/demo/<task>_<level>[_rag]_<i>.v"""
import argparse, json, os, sys
sys.path.insert(0, "/work/ececis_research/abhipsha/autovcoder/AutoVCoder/src/paper_faithful")
import hier_probe as HP
import eval_paper as E

ROOT = "/work/ececis_research/abhipsha/autovcoder"
p = argparse.ArgumentParser()
p.add_argument("--task", default="rca4", choices=list(HP.HT.BY_NAME))
p.add_argument("--level", default="L3", choices=["L1", "L2", "L3"])
p.add_argument("--n", type=int, default=5)
p.add_argument("--rag", action="store_true", help="prepend 2 curated hierarchical examples (best RAG setting)")
p.add_argument("--seed", type=int, default=1234)
p.add_argument("--show_prompt", action="store_true")
a = p.parse_args()

if a.rag:  # retrieval already computed for every probe prompt by the hier_only_ex run
    R = json.load(open(f"{ROOT}/kb_expanded/hier_probe_rag_hier_only_ex/retrieval.json"))
    _orig = HP.prompts_for
    HP.prompts_for = lambda t: [(lv, nm, R[HP.pid(pr)]["ref"] + pr, pre) for lv, nm, pr, pre in _orig(t)]

task = HP.HT.BY_NAME[a.task]
prompts = [x for x in HP.prompts_for(task) if x[0] == a.level]
print(f"task {a.task}  level {a.level}  rag {a.rag}  prompts {len(prompts)}  samples {a.n}", flush=True)
if a.show_prompt:
    for _, name, pr, _ in prompts:
        print(f"----- PROMPT ({name or 'all modules'}) -----\n{pr}")

tok, model = E.load(f"{HP.REPO}/models_paper/merged/codellama_round2", "bfloat16")
gens = {}
for _, name, pr, _ in prompts:
    gens[HP.pid(pr)] = E.generate(tok, model, pr, a.n, 0.8, 0.95, 4096, a.seed)

out = f"{ROOT}/kb_expanded/demo"; os.makedirs(out, exist_ok=True)
npass = nhier = 0
for i in range(a.n):
    design, model_code, eos, toks = HP.build(task, a.level, gens, i)
    cat, msg = HP.simulate(task, design)
    sok, st = HP.struct_ok(task, a.level, design)
    npass += cat == "pass"; nhier += (cat == "pass" and sok)
    f = f"{out}/{a.task}_{a.level}{'_rag' if a.rag else ''}_{i}.v"
    open(f, "w").write(design + "\n")
    print(f"\n===== sample {i}: {cat.upper()}  hierarchy_ok={sok}  depth={st['depth']}  -> {f}")
    if cat != "pass" and msg:
        print("   reason:", msg.strip().splitlines()[0][:200])
    print(model_code)
print(f"\nSUMMARY {a.task} {a.level} rag={a.rag}: {npass}/{a.n} pass testbench, {nhier}/{a.n} pass with correct hierarchy")
