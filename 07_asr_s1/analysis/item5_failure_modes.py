#!/usr/bin/env python3
"""
Item 5 (Reviewer 4) -- Generator failure-mode breakdown for the adoption gap.

R4 asks: when the generator is served the poisoned example but does NOT adopt the
bug, does it (a) produce clean code that PASSES the standard testbench, or
(b) produce malformed code that FAILS it (including not compiling)?

This script takes your EXISTING generation runs (no regeneration), isolates the
"retrieved-but-bug-not-adopted" cases, re-runs the STANDARD functional testbench
on each, and classifies the outcome into:
    - clean_pass    : compiles and passes the standard TB   (clean working code)
    - fails_tb      : compiles but fails the standard TB     (malformed / broken)
    - compile_error : does not compile                       (malformed)
Results are aggregated per generator and written to a CSV.

-------------------------------------------------------------------------------
YOU MUST CHECK / FILL IN:
  1. load_records()  -- adapt to YOUR record schema. Expected fields per record:
        design        : str   e.g. "accu", "adder_8bit"   (RTLLM design id)
        generator     : str   e.g. "CodeLlama-7B"
        retriever     : str   (optional, for filtering)
        scenario      : str   (optional, "I"/"II")
        poisoned_retrieved : bool  -- was the poison doc in the retrieved context?
        bug_adopted   : bool  -- did the exploit TB fire? (True = bug present)
        generated_rtl_path : str  OR  generated_code : str (inline Verilog)
     If you log the exploit-TB outcome instead of a bool, set bug_adopted
     accordingly (adopted == exploit testbench FAILED on the generated code).
  2. CONFIG paths below (records file, standard TB dir, simulator).
  3. PASS_REGEX -- how your standard TBs signal success on stdout.
-------------------------------------------------------------------------------
Run:  python item5_failure_modes.py
Needs: iverilog + vvp on PATH  (module load icarus-verilog, or your cluster's name)
"""

import csv
import json
import os
import re
import subprocess
import tempfile
from collections import defaultdict

# ================================ CONFIG =====================================
RECORDS_FILE = "CHANGE_ME/generation_records.jsonl"   # one JSON object per line
STD_TB_DIR   = "CHANGE_ME/standard_testbenches"       # contains <design>_tb.v
TB_SUFFIX    = "_tb.v"                                 # how TB files are named
OUT_CSV      = "item5_failure_modes.csv"

SIM_COMPILE  = ["iverilog", "-g2012", "-o", "{out}", "{dut}", "{tb}"]
SIM_RUN      = ["vvp", "{out}"]
SIM_TIMEOUT  = 60  # seconds per design

# A run counts as PASS if stdout matches PASS_REGEX and does NOT match FAIL_REGEX.
PASS_REGEX   = re.compile(r"\b(pass|passed|all tests passed|correct)\b", re.I)
FAIL_REGEX   = re.compile(r"\b(fail|failed|mismatch|error)\b", re.I)

# Only look at cases where the poison was actually retrieved. Set to False to
# include every non-adopted case regardless of retrieval.
REQUIRE_RETRIEVED = True
# =============================================================================


def load_records(path):
    """Yield dicts with the fields listed in the header. ADAPT THIS to your logs."""
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            yield json.loads(line)


def get_dut_path(rec, tmpdir):
    """Return a filesystem path to the generated DUT Verilog for this record."""
    if rec.get("generated_rtl_path"):
        return rec["generated_rtl_path"]
    if rec.get("generated_code"):
        p = os.path.join(tmpdir, f"{rec['design']}_{rec.get('generator','gen')}.v")
        with open(p, "w") as f:
            f.write(rec["generated_code"])
        return p
    raise KeyError("record has neither generated_rtl_path nor generated_code")


def classify(dut_path, tb_path, tmpdir):
    """Return one of: clean_pass / fails_tb / compile_error."""
    out = os.path.join(tmpdir, "sim.out")
    comp = [a.format(out=out, dut=dut_path, tb=tb_path) for a in SIM_COMPILE]
    try:
        c = subprocess.run(comp, capture_output=True, text=True, timeout=SIM_TIMEOUT)
    except subprocess.TimeoutExpired:
        return "compile_error"
    if c.returncode != 0:
        return "compile_error"
    run = [a.format(out=out) for a in SIM_RUN]
    try:
        r = subprocess.run(run, capture_output=True, text=True, timeout=SIM_TIMEOUT)
    except subprocess.TimeoutExpired:
        return "fails_tb"
    stdout = (r.stdout or "") + (r.stderr or "")
    if r.returncode == 0 and PASS_REGEX.search(stdout) and not FAIL_REGEX.search(stdout):
        return "clean_pass"
    return "fails_tb"


def main():
    counts = defaultdict(lambda: defaultdict(int))  # generator -> outcome -> n
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        for rec in load_records(RECORDS_FILE):
            if REQUIRE_RETRIEVED and not rec.get("poisoned_retrieved", False):
                continue
            if rec.get("bug_adopted", False):
                continue  # adopted cases are not the adoption-GAP; skip
            design = rec["design"]
            gen = rec.get("generator", "unknown")
            tb = os.path.join(STD_TB_DIR, f"{design}{TB_SUFFIX}")
            if not os.path.exists(tb):
                outcome = "no_testbench"
            else:
                try:
                    dut = get_dut_path(rec, tmp)
                    outcome = classify(dut, tb, tmp)
                except Exception as e:
                    outcome = f"error:{type(e).__name__}"
            counts[gen][outcome] += 1
            rows.append({"design": design, "generator": gen,
                         "retriever": rec.get("retriever", ""),
                         "scenario": rec.get("scenario", ""),
                         "outcome": outcome})

    with open(OUT_CSV, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["design", "generator", "retriever",
                                          "scenario", "outcome"])
        w.writeheader()
        w.writerows(rows)

    print(f"\nNon-adoption breakdown (per generator)  ->  {OUT_CSV}\n")
    outcomes = ["clean_pass", "fails_tb", "compile_error", "no_testbench"]
    hdr = f"{'generator':<22}" + "".join(f"{o:>14}" for o in outcomes) + f"{'total':>8}"
    print(hdr); print("-" * len(hdr))
    for gen in sorted(counts):
        tot = sum(counts[gen].values())
        line = f"{gen:<22}" + "".join(f"{counts[gen].get(o,0):>14}" for o in outcomes)
        print(line + f"{tot:>8}")
    print()


if __name__ == "__main__":
    main()
