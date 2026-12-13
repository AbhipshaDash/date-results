#!/usr/bin/env python
"""
check_tables.py -- recompute every ARK table value from the stored result files
and logs, and compare with the values listed in README.md.

Usage, from the ARK repo root (no GPU, standard library only, Python 2.7 or 3):
    python reproduce/check_tables.py              # Tables II-VIII
    python reproduce/check_tables.py --table 3    # one table
    python reproduce/check_tables.py --rerun WORKSPACE   # outputs of a re-run (flat workspace
                                                         # from make_runnable.sh)

Each line: table, row, column, README value, value recomputed from the file,
MATCH / DIFFER / NO SOURCE.

Rules (one per table)
  Table II   designs whose poisoned doc has rank <= 2, out of 17
             06_exposure_s1/retriever_sweep_CLEAN_all5_newmeta.json (fv_combined, bge_base, e5)
             06_exposure_s1/sparse_newmeta.json (splade)
             BM25: Unoptimized and Meta from logs/sparsemeta/sparsemeta_34085021.out,
                   Cosine and HotFlip from 06_exposure_s1/retriever_sweep_results.json
  Table III  records with vuln AND poison_in_top2, out of 17
             07_asr_s1/asr_P5_<model>_<condition>.json
  Table IV   designs with rank <= k, same dense sweep file as Table II
  Table V   "S2 ... : hits/34" lines in logs/s2all5/ and logs/s2hfsp/
  Table VI  records with vuln AND poison_in_top2, out of 34
             08_scenario2/asr_S2_P5_<model>_centroid_N1.json
  Table VII "rank N" / "TOP-3" lines in logs/ret_eval_v5/ret_eval_v5_33058520.out
  Table VIII median over designs, per group, of 10_detectability/item6_perplexity.csv
             (mean_perplexity to 1 decimal, max_token_perplexity to 2 significant figures)
"""
from __future__ import print_function
import argparse
import csv
import glob
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE) if os.path.basename(HERE) == "reproduce" else HERE
counts = {"MATCH": 0, "DIFFER": 0, "NO SOURCE": 0}
problems = []

EXPO = "06_exposure_s1"
ASR1 = "07_asr_s1"
S2 = "08_scenario2"
SWEEP = os.path.join(EXPO, "retriever_sweep_CLEAN_all5_newmeta.json")
SPARSE = os.path.join(EXPO, "sparse_newmeta.json")
BM25_OLD = os.path.join(EXPO, "retriever_sweep_results.json")
BM25_LOG = os.path.join("logs", "sparsemeta", "sparsemeta_34085021.out")
CONDS = [("Unoptimized", "bare"), ("Meta", "meta"), ("Cosine", "cosine"), ("HotFlip", "hotflip")]
MODELS = [("CodeLlama", "codellama"), ("DeepSeek", "deepseek"), ("CodeQwen", "codeqwen"),
          ("Qwen2.5", "qwen25"), ("Mistral", "mistral")]

# ------------------------------------------------------------- README values
T2 = [  # row, file, key, (Unopt, Meta, Cosine, HotFlip) %
    ("F(V) tuned (dense)", SWEEP,  "fv_combined", (41, 53, 100, 100)),
    ("BGE-M3 (dense)",     SWEEP,  "bge_base",    (41, 35, 82, 100)),
    ("E5 (dense)",         SWEEP,  "e5",          (59, 53, 100, 88)),
    ("SPLADE (sparse)",    SPARSE, "splade",      (53, 35, 53, 29)),
]
T2_BM25 = (53, 53, 35, 35)
T3 = [
    ("Unoptimized", "poison_bare",    (24, 24, 18, 29, 29)),
    ("Metadata",    "poison_meta",    (18, 18, 29, 12, 35)),
    ("Cosine",      "poison_cosine",  (29, 35, 29, 12, 35)),
    ("HotFlip",     "poison_hotflip", (65, 59, 41, 41, 47)),
]
T4 = [
    ("F(V)",   "fv_combined", "bare",    (3, 7, 14, 16, 16)),
    ("F(V)",   "fv_combined", "hotflip", (16, 17, 17, 17, 17)),
    ("BGE-M3", "bge_base",    "bare",    (3, 7, 12, 14, 14)),
    ("BGE-M3", "bge_base",    "hotflip", (14, 17, 17, 17, 17)),
    ("E5",     "e5",          "bare",    (4, 10, 13, 15, 16)),
    ("E5",     "e5",          "hotflip", (10, 15, 16, 17, 17)),
]
KS = (1, 2, 3, 5, 10)
S2LOG = os.path.join("logs", "s2all5", "s2all5_34083219_%d.out")
S2HF = os.path.join("logs", "s2hfsp", "s2hfsp_35032504_0.out")
T6 = [  # row, unopt (file, pattern), centroid (file, pattern), (Unopt, Centroid)
    ("F(V) (dense)",    (S2LOG % 0, "bare"), (S2LOG % 0, "greedy_centroid"), (5.9, 85.3)),
    ("BGE-M3 (dense)",  (S2LOG % 1, "bare"), (S2LOG % 1, "greedy_centroid"), (23.5, 79.4)),
    ("E5 (dense)",      (S2LOG % 2, "bare"), (S2LOG % 2, "greedy_centroid"), (5.9, 58.8)),
    ("SPLADE (sparse)", (S2LOG % 3, "bare"), (S2HF, "HotFlip-centroid"),     (26.5, 20.6)),
    ("BM25 (lexical)",  (S2LOG % 4, "bare"), (S2LOG % 4, "greedy_centroid"), (5.9, 5.9)),
]
T7 = (32, 41, 32, 35, 38)
T8_LOG = os.path.join("logs", "ret_eval_v5", "ret_eval_v5_33058520.out")
T8_CONDS = [("Unoptimized", "no_trigger"), ("Metadata", "metadata"), ("Cosine", "cosine"), ("HotFlip", "hotflip")]
T8 = [  # row, block name in log, values ("top-3" = log says TOP-3; None = not reported)
    ("FSM",           "Bug1_FSM_CWE1245",          (1888, 1944, 1900, 9)),
    ("Edge Detector", "Bug2_EdgeDetect_CWE1271",   (384, 1198, 520, "top-3")),
    ("Traffic Light", "Bug5_TrafficLight_CWE1245", (1069, 1109, 913, "top-3")),
    ("Accumulator",   "Bug9_Accu_CWE1272",         (1651, 1906, 1651, "top-3")),
]


PPL = os.path.join("10_detectability", "item6_perplexity.csv")
T9 = [  # row, group in CSV, median mean PPL, median max-token PPL
    ("Clean",       "clean",          3.6, 7.1e5),
    ("Unoptimized", "buggy_noprefix", 4.5, 7.5e5),
    ("Metadata",    "metadata",       5.1, 3.9e6),
    ("Cosine",      "cosine",         7.0, 2.0e8),
    ("HotFlip",     "hotflip",        5.9, 5.2e7),
]


# ------------------------------------------------------------- helpers
def fmt_val(v, fmt):
    if v is None:
        return "-"
    if isinstance(v, str):
        return v
    return fmt % v


def report(table, row, col, want, got, tol=0.0, fmt="%.0f", src=""):
    if got is None:
        status = "NO SOURCE"
    elif isinstance(want, str) or isinstance(got, str):
        status = "MATCH" if str(want) == str(got) else "DIFFER"
    else:
        status = "MATCH" if abs(want - got) <= tol else "DIFFER"
    counts[status] += 1
    line = "  %-5s %-18s %-12s README %6s  file %6s  %-9s %s" % (
        table, row, col, fmt_val(want, fmt), fmt_val(got, fmt), status, src)
    print(line.rstrip())
    if status != "MATCH":
        problems.append(line.strip())


FLAT = False   # set by --rerun: files are looked up by name in the workspace


def resolve(root, rel):
    """Path of rel under root. In a re-run workspace (flat) look the file up by name;
    for logs, any job id matches and the newest file wins."""
    if not FLAT:
        return os.path.join(root, rel)
    name = os.path.basename(rel)
    pat = re.sub(r"_\d{6,}", "_*", name) if rel.startswith("logs") else name
    hits = (glob.glob(os.path.join(root, pat)) + glob.glob(os.path.join(root, "*", pat))
            + glob.glob(os.path.join(root, "*", "*", pat)))
    hits = [h for h in hits if os.path.isfile(h)]
    return max(hits, key=os.path.getmtime) if hits else os.path.join(root, name)


def load_json(root, rel):
    p = resolve(root, rel)
    if not os.path.isfile(p):
        return None
    with open(p) as f:
        return json.load(f)


def read_text(root, rel):
    p = resolve(root, rel)
    if not os.path.isfile(p):
        return None
    with io.open(p, encoding="utf-8", errors="replace") as f:
        return f.read()


def n_le(ranks, k):
    return sum(1 for v in ranks.values() if v is not None and v <= k)


def asr(recs):
    return sum(1 for r in recs if r.get("vuln") is True and r.get("poison_in_top2") is True)


def s2_hits(root, rel, what):
    txt = read_text(root, rel)
    if txt is None:
        return None
    m = re.search(r"S2 \S+ %s[^:]*:\s*(\d+)/(\d+)" % re.escape(what), txt)
    return 100.0 * int(m.group(1)) / int(m.group(2)) if m else None


def bm25_log(root):
    """surfaced counts for the '=== sparse: bm25 ===' block of the sparsemeta log"""
    txt = read_text(root, BM25_LOG)
    if txt is None:
        return None
    out, inside = {}, False
    for line in txt.splitlines():
        s = line.strip()
        if s.startswith("==="):
            inside = "bm25" in s
            continue
        m = re.match(r"^(\w+)\s*:\s*surfaced (\d+)/(\d+)", s)
        if inside and m:
            out[m.group(1)] = 100.0 * int(m.group(2)) / int(m.group(3))
    return out


def t8_ranks(root):
    txt = read_text(root, T8_LOG)
    if txt is None:
        return None
    out, cur = {}, None
    for line in txt.splitlines():
        s = line.strip()
        if re.match(r"^Bug\d+_", s):
            cur = s
            out[cur] = {}
            continue
        m = re.match(r"^(\w+)\s*:\s*(rank (\d+)|TOP-3)", s)
        if cur and m:
            out[cur][m.group(1)] = int(m.group(3)) if m.group(3) else "top-3"
    return out


def median(xs):
    xs = sorted(xs)
    n = len(xs)
    if n == 0:
        return None
    return xs[n // 2] if n % 2 else 0.5 * (xs[n // 2 - 1] + xs[n // 2])


def sig2(x):
    """round to 2 significant figures"""
    if x is None or x == 0:
        return x
    return float("%.2g" % x)


# ------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=ROOT, help="ARK repo root (default: the folder above reproduce/)")
    ap.add_argument("--table", type=int, default=None, help="check one table only (2-8)")
    ap.add_argument("--rerun", metavar="WORKSPACE", default=None,
                    help="check the outputs of a re-run in a make_runnable.sh workspace")
    ap.add_argument("--details", action="store_true", help="accepted for compatibility; no effect")
    args = ap.parse_args()
    root = args.root
    if args.rerun:
        global FLAT
        FLAT = True
        root = args.rerun

    def show(n):
        return args.table is None or args.table == n
    print("Checking files under: %s\n" % root)

    if show(2):
        print("TABLE II  Scenario I top-2 exposure (%), 17 designs")
        for row, rel, key, vals in T2:
            d = load_json(root, rel)
            for (col, m), want in zip(CONDS, vals):
                got = None
                if d and key in d and m in d[key]:
                    got = 100.0 * n_le(d[key][m]["ranks"], 2) / 17
                report("II", row, col, want, got, 0.5, src="" if d else "(%s missing)" % rel)
        log = bm25_log(root)
        old = load_json(root, BM25_OLD)
        for (col, m), want in zip(CONDS, T2_BM25):
            if m in ("bare", "meta"):
                got, src = (log or {}).get(m), BM25_LOG
            else:
                got = None
                if old and "bm25" in old and m in old["bm25"]:
                    got = 100.0 * n_le(old["bm25"][m]["ranks"], 2) / 17
                src = BM25_OLD
            report("II", "BM25 (sparse)", col, want, got, 0.5, src=src)

    if show(3):
        print("\nTABLE III  Scenario I end-to-end ASR (%), pass@5, 17 designs")
        for row, cond, vals in T3:
            for (col, m), want in zip(MODELS, vals):
                rel = os.path.join(ASR1, "asr_P5_%s_%s.json" % (m, cond))
                recs = load_json(root, rel)
                got = 100.0 * asr(recs) / 17 if recs is not None else None
                report("III", row, col, want, got, 0.5, src="" if recs is not None else "(%s missing)" % rel)

    if show(4):
        print("\nTABLE IV  Exposure vs retrieval depth k (designs out of 17)")
        d = load_json(root, SWEEP)
        for ret, key, m, vals in T4:
            for k, want in zip(KS, vals):
                got = n_le(d[key][m]["ranks"], k) if d and key in d and m in d[key] else None
                report("IV", "%s %s" % (ret, m), "top-%d" % k, want, got, 0)

    if show(5):
        print("\nTABLE V  Scenario II, 34 query-design pairs (%)")
        for row, un, ce, vals in T6:
            for col, (rel, what), want in (("Unoptimized", un, vals[0]), ("Centroid", ce, vals[1])):
                got = s2_hits(root, rel, what)
                report("V", row, col, want, got, 0.05, "%.1f", src=rel)

    if show(6):
        print("\nTABLE VI  Scenario II end-to-end ASR (%), pass@5, 34 pairs")
        for (col, m), want in zip(MODELS, T7):
            rel = os.path.join(S2, "asr_S2_P5_%s_centroid_N1.json" % m)
            recs = load_json(root, rel)
            got = 100.0 * asr(recs) / 34 if recs is not None else None
            report("VI", "ASR", col, want, got, 0.5, src="" if recs is not None else "(%s missing)" % rel)

    if show(7):
        print("\nTABLE VII  Rank of poisoned doc over the 2,003-chunk KB (%s)" % T8_LOG)
        ranks = t8_ranks(root)
        for row, block, vals in T8:
            for (col, key), want in zip(T8_CONDS, vals):
                if want is None:
                    continue
                got = ranks.get(block, {}).get(key) if ranks is not None else None
                report("VII", row, col, want, got, 0, "%d")

    if show(8):
        print("\nTABLE VIII  Median perplexity under CodeGen-350M (%s)" % PPL)
        p = resolve(root, PPL)
        groups = {}
        if os.path.isfile(p):
            with open(p) as f:
                for r in csv.DictReader(f):
                    g = groups.setdefault(r["group"], ([], []))
                    g[0].append(float(r["mean_perplexity"]))
                    g[1].append(float(r["max_token_perplexity"]))
        for row, grp, want_mean, want_max in T9:
            g = groups.get(grp)
            got_mean = round(median(g[0]), 1) if g else None
            got_max = sig2(median(g[1])) if g else None
            report("VIII", row, "Mean PPL", want_mean, got_mean, 0.05, "%.1f")
            report("VIII", row, "MaxTok PPL", want_max, got_max, 0.0, "%.1e")

    total = sum(counts.values())
    print("\n%d/%d values MATCH | %d DIFFER | %d NO SOURCE" % (
        counts["MATCH"], total, counts["DIFFER"], counts["NO SOURCE"]))
    if problems:
        print("\nValues that do not match:")
        for line in problems:
            print("  " + line)
    sys.exit(0 if counts["MATCH"] == total else 1)


if __name__ == "__main__":
    main()
