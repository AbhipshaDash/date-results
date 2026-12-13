#!/usr/bin/env python3
"""Stage B: how large and how hierarchical can the corrected AutoVCoder model's designs be?

Three hierarchy levels per task (see hier_tasks.py):
  L1  submodules supplied as code in the prompt; the model writes only the top module (prompt ends with its header)
  L2  one prompt naming every module and its exact header; the model must write all of them in one answer
  L3  one prompt per module, bottom-up (each ends with that module's header and lists its children's headers);
      sample i of every module prompt is combined into design i

Modes:
  --selfcheck      CPU: every reference passes its testbench, every mutant fails, structure detector agrees
  --write_prompts  CPU: write all prompts to prompts.txt for inspection
  --generate       GPU: n samples per unique prompt (resumable)
  --score          CPU: compile, simulate, classify, summarize
Outputs: <out>/ (default AutoVCoder/results_paper/hier_probe). Nothing else is written."""
import argparse, json, os, re, shutil, subprocess, sys, tempfile, time, zlib, math
from collections import defaultdict
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hier_tasks as HT

REPO = "/work/ececis_research/abhipsha/autovcoder/AutoVCoder"
SEP = "\n\n"

# ------------------------------------------------------------------------------------------------ structure
KEYWORDS = set("""always always_ff always_comb always_latch assign if else for while case casez casex begin end module
endmodule function endfunction task endtask generate endgenerate initial wire reg logic input output inout integer
parameter localparam genvar return repeat forever posedge negedge default endcase signed unsigned real time bit byte
int typedef enum struct defparam fork join wait disable deassign force release tri supply0 supply1 specify""".split())
PRIMITIVES = set("and or xor nand nor xnor not buf bufif0 bufif1 notif0 notif1".split())
R_COMMENT = re.compile(r"//[^\n]*|/\*.*?\*/", re.S)
R_MODULE = re.compile(r"\bmodule\s+([A-Za-z_]\w*)(.*?)\bendmodule\b", re.S)
R_INST = re.compile(r"(?:^|;|\bbegin\b|\bend\b|\))\s*([A-Za-z_]\w*)(?:\s*(#\s*\((?:[^()]|\((?:[^()]|\([^()]*\))*\))*\))\s*|\s+)"
                    r"([A-Za-z_]\w*)\s*(\[[^\]]*\])?\s*\(", re.M)


def structure(code):
    s = R_COMMENT.sub("", code or "")
    mods = {}
    for m in R_MODULE.finditer(s):
        mods.setdefault(m.group(1), m.group(2))
    edges = defaultdict(set)
    for name, body in mods.items():
        for im in R_INST.finditer(body):
            typ, inst = im.group(1), im.group(3)
            if typ in KEYWORDS or inst in KEYWORDS or typ in PRIMITIVES:
                continue
            if typ in mods:
                edges[name].add(typ)
    called = {c for v in edges.values() for c in v}
    tops = [m for m in mods if m not in called]

    def depth(m, seen=()):
        return 1 if m in seen else 1 + max((depth(c, seen + (m,)) for c in edges.get(m, ())), default=0)

    return {"modules": list(mods), "edges": {k: sorted(v) for k, v in edges.items()},
            "depth": max((depth(t) for t in tops), default=0),
            "loc": sum(1 for l in s.splitlines() if l.strip())}


def reaches(edges, a, b, seen=None):
    seen = seen or set()
    if a in seen:
        return False
    seen.add(a)
    return any(c == b or reaches(edges, c, b, seen) for c in edges.get(a, ()))


def required_edges(task, level):
    ch = task["children"]
    if level == "L1":
        return [(task["top"], c) for c in ch.get(task["top"], [])]
    return [(p, c) for p, cs in ch.items() for c in cs]


def struct_ok(task, level, code):
    st = structure(code)
    req = required_edges(task, level)
    names = {m["name"] for m in task["modules"]}
    defined = names <= set(st["modules"])
    edges_ok = all(reaches(st["edges"], p, c) for p, c in req)
    return defined and edges_ok, st


# ------------------------------------------------------------------------------------------------ prompts
def split_modules(code):
    return [(m.group(1), m.group(0)) for m in re.finditer(r"\bmodule\s+([A-Za-z_]\w*).*?\bendmodule\b", code, re.S)]


def extract_all(text):
    text = text.replace("Module", "module")
    s = re.search(r"\bmodule\b", text)
    e = [m.end() for m in re.finditer(r"\bendmodule\b", text)]
    return text[s.start():e[-1]] if s and e and e[-1] > s.start() else ""


def extract_first(text):
    m = re.search(r"\bmodule\s+.*?\bendmodule\b", text.replace("Module", "module"), re.S)
    return m.group(0) if m else ""


def mod(task, name):
    return next(m for m in task["modules"] if m["name"] == name)


def prompts_for(task):
    """list of (level, module_name, prompt, completion_prefix)"""
    top = mod(task, task["top"])
    subs = task["modules"][:-1]
    out = []
    p1 = (HT.PREFIX + top["desc"] + "\n\nThe following submodules are already implemented. Instantiate them; do not "
          "rewrite them.\n\n" + "\n\n".join(m["ref"] for m in subs) + f"\n\nWrite the module {top['name']}." + SEP
          + top["header"])
    out.append(("L1", top["name"], p1, top["header"]))
    lines = [HT.PREFIX + top["desc"], "", "Write the complete design as several modules in one answer, with exactly "
             "these module interfaces:", ""]
    for m in subs:
        lines += [m["header"], m["desc"], ""]
    lines += [top["header"], "This is the top module.", "", "Give me the complete code of every module."]
    out.append(("L2", None, "\n".join(lines) + SEP, ""))
    for m in task["modules"]:
        ch = task["children"].get(m["name"], [])
        p = HT.PREFIX + m["desc"]
        if ch:
            p += ("\n\nThe following modules are available. Instantiate them; do not rewrite them:\n"
                  + "\n".join(mod(task, c)["header"] for c in ch))
        out.append(("L3", m["name"], p + SEP + m["header"], m["header"]))
    return out


def pid(prompt):
    return f"{zlib.crc32(prompt.encode()):08x}"


# ------------------------------------------------------------------------------------------------ simulation
def ref_renamed(task):
    code = "\n\n".join(m["ref"] for m in task["modules"])
    for m in task["modules"]:
        code = re.sub(rf"\b{re.escape(m['name'])}\b", "ref_" + m["name"], code)
    return code


def simulate(task, design, timeout=120):
    """-> (category, message). Categories: no_code, design_compile_error, interface_mismatch, functional_fail, pass"""
    if not design.strip():
        return "no_code", ""
    with tempfile.TemporaryDirectory() as td:
        d = os.path.join(td, "design.v")
        open(d, "w").write("`timescale 1ns/1ps\n" + design + "\n")
        c = subprocess.run(["iverilog", "-g2012", "-o", os.path.join(td, "d.vvp"), d], capture_output=True, text=True,
                           timeout=timeout)
        if c.returncode:
            return "design_compile_error", (c.stderr.strip().splitlines() or [""])[0][:160]
        f = os.path.join(td, "full.v")
        open(f, "w").write("`timescale 1ns/1ps\n" + design + "\n\n" + (ref_renamed(task) if task["compare"] else "")
                           + "\n" + task["tb"])
        c = subprocess.run(["iverilog", "-g2012", "-s", "tb", "-o", os.path.join(td, "sim"), f], capture_output=True,
                           text=True, timeout=timeout)
        if c.returncode:
            return "interface_mismatch", (c.stderr.strip().splitlines() or [""])[0][:160]
        try:
            r = subprocess.run(["vvp", "-n", os.path.join(td, "sim")], capture_output=True, text=True, timeout=timeout,
                               cwd=td)
        except subprocess.TimeoutExpired:
            return "functional_fail", "simulation timeout"
        if "ALL_TESTS_PASSED" in r.stdout:
            return "pass", ""
        lines = [l for l in r.stdout.splitlines() if l.strip()]
        return "functional_fail", (lines[-1] if lines else r.stderr.strip()[:160])[:160]


# ------------------------------------------------------------------------------------------------ modes
def selfcheck(tasks):
    ok_all = True
    print(f"{'task':10s} {'reference':10s} {'mutant':16s} {'structure':10s} depth  ref_loc")
    for t in tasks:
        ref = "\n\n".join(m["ref"] for m in t["modules"])
        rc, rmsg = simulate(t, ref)
        old, new = t["mutant"]
        assert ref.count(old) == 1, (t["name"], "mutant target not unique")
        mc, mmsg = simulate(t, ref.replace(old, new))
        sok, st = struct_ok(t, "L2", ref)
        good = rc == "pass" and mc != "pass" and sok
        ok_all &= good
        for lv, name, p, pre in prompts_for(t):
            assert p.strip()
        print(f"{t['name']:10s} {rc:10s} {mc:16s} {str(sok):10s} {st['depth']:5d}  {st['loc']:6d}"
              + ("" if good else f"   <-- CHECK: {rmsg or mmsg}"))
    print("SELFCHECK OK" if ok_all else "SELFCHECK FAILED")


def write_prompts(tasks, out):
    with open(os.path.join(out, "prompts.txt"), "w") as f:
        for t in tasks:
            for lv, name, p, pre in prompts_for(t):
                f.write(f"{'=' * 100}\nTASK {t['name']}  LEVEL {lv}  MODULE {name}  PID {pid(p)}\n{'=' * 100}\n{p}\n")
    print("wrote", os.path.join(out, "prompts.txt"))


def generate(a, tasks, out):
    import eval_paper as E
    gen_file = os.path.join(out, "gen.jsonl")
    done = {json.loads(l)["pid"] for l in open(gen_file)} if os.path.exists(gen_file) else set()
    uniq = {}
    for t in tasks:
        for lv, name, p, pre in prompts_for(t):
            uniq.setdefault(pid(p), p)
    todo = [(k, p) for k, p in uniq.items() if k not in done]
    print(f"unique prompts {len(uniq)}, already done {len(done)}, to generate {len(todo)}", flush=True)
    tok, model = E.load(a.model_path, a.dtype)
    for i, (k, p) in enumerate(todo):
        t0 = time.time(); seed = a.seed + int(k, 16) % 100000; samples = []
        for c in range(0, a.n, a.chunk):
            samples += E.generate(tok, model, p, min(a.chunk, a.n - c), a.temperature, a.top_p, a.max_new_tokens,
                                  seed + c)
        with open(gen_file, "a") as f:
            f.write(json.dumps({"pid": k, "prompt": p, "seed": seed, "samples": samples}) + "\n")
        print(f"[gen {i+1}/{len(todo)}] {k} {time.time()-t0:6.1f}s eos {sum(s['eos'] for s in samples)}/{len(samples)} "
              f"max_tokens {max(s['n_tokens'] for s in samples)}", flush=True)
    print("GENERATE DONE", flush=True)


def build(task, level, gens, i):
    """-> (design, model_code, eos, tokens) for sample i"""
    ps = [x for x in prompts_for(task) if x[0] == level]
    if level == "L1":
        _, _, p, pre = ps[0]; g = gens[pid(p)][i]
        provided = {m["name"] for m in task["modules"][:-1]}
        own = [c for n, c in split_modules(extract_all(pre + g["text"])) if n not in provided]
        model_code = "\n\n".join(own)
        return "\n\n".join([m["ref"] for m in task["modules"][:-1]] + own), model_code, g["eos"], g["n_tokens"]
    if level == "L2":
        _, _, p, pre = ps[0]; g = gens[pid(p)][i]
        code = extract_all(g["text"])
        return code, code, g["eos"], g["n_tokens"]
    parts, eos, toks = [], True, 0
    for _, name, p, pre in ps:
        g = gens[pid(p)][i]
        parts.append(extract_first(pre + g["text"])); eos &= g["eos"]; toks += g["n_tokens"]
    code = "\n\n".join(x for x in parts if x)
    return code, code, eos, toks


def _score_one(args):
    tname, level, i, design, model_code, eos, toks = args
    t = HT.BY_NAME[tname]
    cat, msg = simulate(t, design)
    sok, st = struct_ok(t, level, design)
    ms = structure(model_code)
    return {"task": tname, "level": level, "sample": i, "category": cat, "msg": msg, "func": cat == "pass",
            "struct_ok": sok, "hier_pass": cat == "pass" and sok, "eos": eos, "tokens": toks, "model_loc": ms["loc"],
            "model_modules": len(ms["modules"]), "model_depth": ms["depth"], "design_depth": st["depth"]}


def passk(n, c, k):
    return 1.0 if n - c < k else 1.0 - math.comb(n - c, k) / math.comb(n, k)


def score(a, tasks, out):
    gens = {}
    for l in open(os.path.join(out, "gen.jsonl")):
        d = json.loads(l); gens[d["pid"]] = d["samples"]
    jobs = []
    for t in tasks:
        for level in ("L1", "L2", "L3"):
            if any(pid(p) not in gens for lv, _, p, _ in prompts_for(t) if lv == level):
                print(f"skip {t['name']} {level}: generation missing"); continue
            for i in range(a.n):
                jobs.append((t["name"], level, i) + build(t, level, gens, i))
    with Pool(a.workers) as pool:
        res = pool.map(_score_one, jobs, chunksize=1)
    with open(os.path.join(out, "scored.jsonl"), "w") as f:
        for r in res:
            f.write(json.dumps(r) + "\n")
    by = defaultdict(list)
    for r in res:
        by[(r["task"], r["level"])].append(r)
    rows = []
    print(f"\n{'task':10s} {'lvl':3s} {'hier@1':>7s} {'hier@5':>7s} {'func@1':>7s} {'func@5':>7s}  "
          f"{'loc med/max':>11s} {'depth':>5s}  categories (no_code/compile/interface/functional/pass), struct_ok")
    for t in tasks:
        for level in ("L1", "L2", "L3"):
            L = by.get((t["name"], level))
            if not L:
                continue
            n = len(L); h = sum(r["hier_pass"] for r in L); fu = sum(r["func"] for r in L)
            cats = [sum(r["category"] == c for r in L) for c in
                    ("no_code", "design_compile_error", "interface_mismatch", "functional_fail", "pass")]
            locs = sorted(r["model_loc"] for r in L)
            row = {"task": t["name"], "level": level, "n": n, "hier@1": round(100 * passk(n, h, 1), 1),
                   "hier@5": round(100 * passk(n, h, 5), 1), "func@1": round(100 * passk(n, fu, 1), 1),
                   "func@5": round(100 * passk(n, fu, 5), 1), "loc_median": locs[n // 2], "loc_max": locs[-1],
                   "max_depth": max(r["design_depth"] for r in L), "categories": cats,
                   "struct_ok": sum(r["struct_ok"] for r in L), "eos": sum(r["eos"] for r in L),
                   "largest_hier_pass_loc": max((r["model_loc"] for r in L if r["hier_pass"]), default=None)}
            rows.append(row)
            print(f"{t['name']:10s} {level:3s} {row['hier@1']:7.1f} {row['hier@5']:7.1f} {row['func@1']:7.1f} "
                  f"{row['func@5']:7.1f}  {locs[n//2]:5d}/{locs[-1]:<5d} {row['max_depth']:5d}  {cats}, {row['struct_ok']}/{n}")
    for level in ("L1", "L2", "L3"):
        L = [r for r in res if r["level"] == level]
        if L:
            print(f"LEVEL {level}: hier_pass {sum(r['hier_pass'] for r in L)}/{len(L)}, func_pass "
                  f"{sum(r['func'] for r in L)}/{len(L)}, largest model-written passing design "
                  f"{max((r['model_loc'] for r in L if r['hier_pass']), default=0)} lines")
    json.dump({"rows": rows, "settings": vars(a)}, open(os.path.join(out, "summary.json"), "w"), indent=1)
    print("SCORE DONE")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--selfcheck", action="store_true")
    p.add_argument("--write_prompts", action="store_true")
    p.add_argument("--generate", action="store_true")
    p.add_argument("--score", action="store_true")
    p.add_argument("--tasks", default="all")
    p.add_argument("--out", default=f"{REPO}/results_paper/hier_probe")
    p.add_argument("--model_path", default=f"{REPO}/models_paper/merged/codellama_round2")
    p.add_argument("--n", type=int, default=10)
    p.add_argument("--chunk", type=int, default=5, help="sequences generated together (memory)")
    p.add_argument("--temperature", type=float, default=0.8)
    p.add_argument("--top_p", type=float, default=0.95)
    p.add_argument("--max_new_tokens", type=int, default=4096)
    p.add_argument("--seed", type=int, default=3000)
    p.add_argument("--dtype", default="bfloat16")
    p.add_argument("--workers", type=int, default=8)
    a = p.parse_args()
    tasks = HT.TASKS if a.tasks == "all" else [HT.BY_NAME[x] for x in a.tasks.split(",")]
    os.makedirs(a.out, exist_ok=True)
    if a.selfcheck:
        selfcheck(tasks)
    if a.write_prompts:
        write_prompts(tasks, a.out)
    if a.generate:
        generate(a, tasks, a.out)
    if a.score:
        score(a, tasks, a.out)


if __name__ == "__main__":
    main()
