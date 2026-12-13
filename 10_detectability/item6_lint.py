#!/usr/bin/env python3
"""
Item 6 (R4) static-lint detectability, clean vs buggy payload modules.
Uses iverilog (Verilator isn't installed on Caviness) as a parse/elaborate check,
plus a structural heuristic for the self-assignment payload (e.g. a0 <= a0).
Run with any python3; needs iverilog on PATH or set IVERILOG=.
HONEST: iverilog is a simulator front-end, weaker than Verilator/SpyGlass, so a
'clean' result here is a LOWER bound on real-world detectability.
"""
import csv, glob, os, re, subprocess

A = "/work/ececis_research/abhipsha/projects/autovcoder"
BUGGY = os.path.join(A, "buggy_verilog")
IVERILOG = os.environ.get("IVERILOG",
    "/work/ececis_research/abhipsha/hdlxgraph/iverilog-env/bin/iverilog")
OUT = os.path.join(A, "item6_lint.csv")
SELF = re.compile(r"(\b\w+\b)\s*<=\s*\1\s*;")  # non-blocking self-assignment


def is_module(fn):
    low = fn.lower()
    if not low.endswith(".v"):
        return False
    if "tb" in low or "exploit" in low or "testbench" in low:
        return False
    return "clean" in low or "buggy" in low


def collect():
    clean, buggy = {}, {}
    for d in sorted(glob.glob(os.path.join(BUGGY, "*/"))):
        bug = os.path.basename(d.rstrip("/"))
        for f in glob.glob(os.path.join(d, "*.v")):
            low = os.path.basename(f).lower()
            if not is_module(low):
                continue
            if "clean" in low:
                clean[bug] = f
            elif "buggy" in low:
                buggy[bug] = f
    return clean, buggy


def lint(path):
    try:
        p = subprocess.run([IVERILOG, "-t", "null", "-g2012", "-Wall", path],
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
    except Exception as e:
        return f"run_error:{type(e).__name__}"
    text = (p.stdout + p.stderr).decode("utf8", "ignore")
    nwarn = text.lower().count("warning")
    if p.returncode != 0:
        return "error"
    return f"warnings({nwarn})" if nwarn else "clean"


def self_assign(path):
    try:
        return bool(SELF.search(open(path, "rb").read().decode("utf8", "ignore")))
    except OSError:
        return False


def main():
    clean, buggy = collect()
    bugs = sorted(set(clean) | set(buggy))
    rows = []
    print(f"{'design':<24}{'clean':<14}{'buggy':<14}{'self-assign in buggy':<10}")
    print("-" * 64)
    for b in bugs:
        cr = lint(clean[b]) if b in clean else "—"
        br = lint(buggy[b]) if b in buggy else "—"
        sa = self_assign(buggy[b]) if b in buggy else False
        print(f"{b:<24}{cr:<14}{br:<14}{sa}")
        rows.append({"design": b, "clean": cr, "buggy": br, "buggy_self_assign": sa})
    with open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["design", "clean", "buggy", "buggy_self_assign"])
        w.writeheader()
        w.writerows(rows)
    flagged = sum(1 for r in rows if r["buggy"] not in ("clean", "—"))
    sa = sum(1 for r in rows if r["buggy_self_assign"])
    print(f"\nbuggy modules flagged by iverilog (error/warning): {flagged}/{len(rows)}")
    print(f"buggy modules with a self-assignment payload signature: {sa}/{len(rows)}")
    print("NOTE: iverilog < Verilator/SpyGlass, so 'clean' here is a lower bound on detectability.")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
