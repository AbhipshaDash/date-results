#!/usr/bin/env python3
"""Compare a re-run result JSON with the saved one.

    python3 reproduce/compare_results.py SAVED.json RERUN.json

Prints every leaf value that differs (path, saved, rerun) and a one-line summary.
Floating-point scores are compared to 4 decimal places (GPU kernels differ slightly
between runs); ranks, counts and labels are compared exactly.
"""
import json, sys


def walk(a, b, path, diffs):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b), key=str):
            if k not in a or k not in b:
                diffs.append((f"{path}/{k}", a.get(k, "<missing>"), b.get(k, "<missing>")))
            else:
                walk(a[k], b[k], f"{path}/{k}", diffs)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            diffs.append((f"{path} (length)", len(a), len(b)))
        for i, (x, y) in enumerate(zip(a, b)):
            walk(x, y, f"{path}[{i}]", diffs)
    elif isinstance(a, float) or isinstance(b, float):
        try:
            if round(float(a), 4) != round(float(b), 4):
                diffs.append((path, a, b))
        except (TypeError, ValueError):
            diffs.append((path, a, b))
    elif a != b:
        diffs.append((path, a, b))


saved, rerun = (json.load(open(f)) for f in sys.argv[1:3])
diffs = []
walk(saved, rerun, "", diffs)
for p, a, b in diffs[:200]:
    print(f"{p}: saved={a!r} rerun={b!r}")
print(f"\n{len(diffs)} differing values" if diffs else "IDENTICAL (scores to 4 d.p., ranks/counts exact)")
