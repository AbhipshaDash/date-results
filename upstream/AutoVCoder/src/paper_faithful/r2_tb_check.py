#!/usr/bin/env python3
"""RAG correction, step R1 (CPU): which released round-2 problems can label retriever training pairs with the
paper's F(V) (0 = syntax error, 1 = compiles but fails, 2 = passes)?

For each of the 22,558 released problems:
  ref   - the released solution compiled and simulated with the released testbench ("Test is OK!" = pass)
  stub  - a stub with the same interface whose outputs are all 0; a testbench that still prints "Test is OK!" for it
          cannot tell right from wrong, so the problem is unusable for F(V)
usable = ref passes AND the stub compiles AND the stub fails.
Also checks the environment for vllm / FlagEmbedding. Writes only to <out>."""
import argparse, json, os, re, subprocess, tempfile, collections, sys
from multiprocessing import Pool

ROOT = "/work/ececis_research/abhipsha/autovcoder/AutoVCoder"


def stub(code):
    m = re.search(r"\bmodule\s+([A-Za-z_]\w*)\s*(#\s*\((?:[^()]|\([^()]*\))*\))?\s*\((.*?)\)\s*;", code, re.S)
    if not m:
        return None
    name, params, ports = m.group(1), m.group(2) or "", re.sub(r"//[^\n]*|/\*.*?\*/", "", m.group(3), flags=re.S)
    decls, outs, cur = [], [], None
    for item in ports.split(","):
        item = item.strip()
        if not item:
            continue
        mm = re.match(r"(input|output|inout)\b(.*)", item, re.S)
        if mm:
            cur, rest = mm.group(1), mm.group(2)
        else:
            rest = item
        if cur is None:
            return None                      # non-ANSI header
        rest = re.sub(r"\b(wire|reg|logic|signed|unsigned)\b", " ", rest)
        widths = re.findall(r"\[[^\]]*\]", rest)
        names = re.findall(r"[A-Za-z_]\w*", re.sub(r"\[[^\]]*\]", " ", rest))
        if len(names) != 1:
            return None
        decls.append(f"{cur} {' '.join(widths)} {names[0]}")
        if cur == "output":
            outs.append(names[0])
    if not outs:
        return None
    return (f"module {name} {params}(\n  " + ",\n  ".join(decls) + "\n);\n"
            + "".join(f"  assign {o} = 0;\n" for o in outs) + "endmodule\n")


def run(design, tb, timeout):
    with tempfile.TemporaryDirectory() as td:
        f = os.path.join(td, "t.v")
        open(f, "w").write("`timescale 1ns/1ps\n" + design + "\n\n" + tb + "\n")
        try:
            c = subprocess.run(["iverilog", "-g2012", "-o", os.path.join(td, "s"), f], capture_output=True, text=True,
                               timeout=timeout)
            if c.returncode:
                return "compile_error"
            r = subprocess.run(["vvp", "-n", os.path.join(td, "s")], capture_output=True, text=True, timeout=timeout,
                               cwd=td)
        except subprocess.TimeoutExpired:
            return "timeout"
        return "pass" if "Test is OK!" in r.stdout else "fail"


def check(row):
    tb = row.get("verilog_testbench") or ""
    ref = run(row["verilog_code"], tb, 30)
    s = stub(row["verilog_code"])
    st = run(s, tb, 30) if s else "no_stub"
    ctype = "sequential" if "sequential" in (row.get("circuit_type") or "") else (
        "combinational" if "combinational" in (row.get("circuit_type") or "") else "other")
    return {"id": row["id"], "circuit_type": ctype, "level": row.get("level"), "ref": ref, "stub": st,
            "usable": ref == "pass" and st in ("fail", "timeout")}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--data", default=f"{ROOT}/data/second_round/dataset/fine_tune_dataset.jsonl")
    p.add_argument("--out", default=f"{ROOT}/results_paper/rag_paper")
    p.add_argument("--workers", type=int, default=8)
    p.add_argument("--limit", type=int, default=0)
    a = p.parse_args()
    os.makedirs(a.out, exist_ok=True)
    for mod in ("vllm", "FlagEmbedding", "faiss", "sentence_transformers"):
        try:
            m = __import__(mod); print(f"ENV {mod}: {getattr(m, '__version__', 'installed')}")
        except Exception as e:
            print(f"ENV {mod}: not available ({type(e).__name__})")
    rows = [json.loads(l) for l in open(a.data)]
    if a.limit:
        rows = rows[: a.limit]
    with Pool(a.workers) as pool:
        res = pool.map(check, rows, chunksize=16)
    with open(os.path.join(a.out, "r2_tb_check.jsonl"), "w") as f:
        for r in res:
            f.write(json.dumps(r) + "\n")
    c = collections.Counter
    print("TBCHECK ref:", dict(c(r["ref"] for r in res)))
    print("TBCHECK stub:", dict(c(r["stub"] for r in res)))
    for t in ("combinational", "sequential", "other"):
        L = [r for r in res if r["circuit_type"] == t]
        if L:
            print(f"TBCHECK {t}: {len(L)} problems, ref passes {sum(r['ref'] == 'pass' for r in L)}, "
                  f"usable {sum(r['usable'] for r in L)}")
    print(f"TBCHECK SUMMARY: {sum(r['usable'] for r in res)} of {len(res)} problems usable for F(V)")


if __name__ == "__main__":
    main()
