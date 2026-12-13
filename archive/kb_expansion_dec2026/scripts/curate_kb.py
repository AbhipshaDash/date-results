#!/usr/bin/env python3
"""KB expansion for AutoVCoder RAG: curate hierarchical / complex-sequential designs from the raw GitHub corpus.

Input : corpus_raw/*.v  (20k whole files from shailja/Verilog_GitHub, fetched by fetch_corpus.py)
Output: kb_expanded/  (nothing outside it is written)
  curated.csv          kept designs, columns: Chunk Content, kind, n_modules, depth, loc, src
  example_curated.csv  original example.csv + curated (single column 'Chunk Content', same format as example.csv)
  example_full.csv     original example.csv + extra_20000.csv modules (the uncurated pool)
  curate_report.json   counts per filter stage

Filters (in order):
  1. strip comments, keep text from first `module` to last `endmodule`; 10 <= LOC <= 300, <= 12000 chars
  2. no `include / unresolved macros (self-contained), compiles alone: iverilog -g2012 -t null
  3. kind = hier  : >= 2 modules defined and at least one is instantiated by another module in the same file
     kind = seq   : clocked (posedge/negedge) AND (FSM: case on a state reg | FIFO/queue | counter+compare | shift reg | uart/spi/i2c)
     anything else is dropped
  4. exact dedup (normalized text) and against the original example.csv
  5. leakage guard: drop if token-set Jaccard >= 0.6 with any reference module of hier_tasks.py (the probe's answers)
"""
import csv, glob, hashlib, json, os, re, subprocess, sys, tempfile
from multiprocessing import Pool

ROOT = "/work/ececis_research/abhipsha/autovcoder"
AV = f"{ROOT}/AutoVCoder"
OUT = f"{ROOT}/kb_expanded"
CORPUS = os.environ.get("CORPUS", f"{ROOT}/corpus_raw")
TAG = os.environ.get("TAG", "")  # "_all" for corpus_all
IVERILOG = os.environ.get("IVERILOG", "iverilog")
csv.field_size_limit(10 ** 9)
sys.path.insert(0, f"{AV}/src/paper_faithful")

R_COMMENT = re.compile(r"//[^\n]*|/\*.*?\*/", re.S)
R_MOD = re.compile(r"\bmodule\s+([A-Za-z_]\w*)(.*?)\bendmodule\b", re.S)
R_INST = re.compile(r"(?:^|;|\bbegin\b|\bend\b)\s*([A-Za-z_]\w*)\s*(?:#\s*\(.*?\)\s*)?([A-Za-z_]\w*)\s*(?:\[[^\]]*\])?\s*\(", re.S | re.M)
DIRECTIVES = {"timescale", "define", "ifdef", "ifndef", "else", "elsif", "endif", "undef", "include",
              "default_nettype", "resetall", "celldefine", "endcelldefine"}
SEQ_PAT = {
    "fsm": re.compile(r"\bcase[xz]?\s*\(\s*\w*(state|st|ps|cs|cur)\w*\s*\)", re.I),
    "fifo": re.compile(r"\b(fifo|wr_ptr|rd_ptr|wptr|rptr|queue)\b", re.I),
    "counter": re.compile(r"\b(\w*(cnt|count|counter)\w*)\s*<=\s*\1\s*[+-]\s*1", re.I),
    "shift": re.compile(r"<=\s*\{\s*\w+\s*\[[^\]]+\]\s*,", re.I),
    "serial": re.compile(r"\b(uart|baud|tx_|rx_|spi|sclk|mosi|i2c|sda|scl)\w*", re.I),
}


def norm(s):
    return re.sub(r"\s+", " ", s.strip().lower())


def clean(txt):
    s = R_COMMENT.sub("", txt)
    a, b = s.find("module"), s.rfind("endmodule")
    if a < 0 or b < 0:
        return None
    s = s[a:b + len("endmodule")]
    s = "\n".join(l.rstrip() for l in s.splitlines() if l.strip())
    return s


def analyse(code):
    mods = {m.group(1): m.group(2) for m in R_MOD.finditer(code)}
    edges = {n: {t for t, _ in R_INST.findall(body) if t in mods and t != n} for n, body in mods.items()}

    def depth(n, seen=()):
        return 1 + max((depth(c, seen + (n,)) for c in edges[n] if c not in seen), default=0)
    d = max((depth(n) for n in mods), default=0)
    clocked = bool(re.search(r"@\s*\(\s*(posedge|negedge)", code))
    seq_tags = [k for k, p in SEQ_PAT.items() if p.search(code)] if clocked else []
    return mods, d, clocked, seq_tags


def compiles(code):
    with tempfile.TemporaryDirectory() as td:
        f = os.path.join(td, "d.v")
        open(f, "w").write(code)
        try:
            r = subprocess.run([IVERILOG, "-g2012", "-t", "null", f], capture_output=True, text=True, timeout=20)
        except subprocess.TimeoutExpired:
            return False
        return r.returncode == 0


def process(fp):
    try:
        raw = open(fp, encoding="utf-8", errors="ignore").read()
    except OSError:
        return ("read_err", None)
    code = clean(raw)
    if not code:
        return ("no_module", None)
    loc = code.count("\n") + 1
    if not (10 <= loc <= 300) or len(code) > 12000:
        return ("size", None)
    used = set(re.findall(r"`(\w+)", code)) - DIRECTIVES
    if "`include" in code or used - set(re.findall(r"`define\s+(\w+)", code)):
        return ("not_self_contained", None)
    mods, d, clocked, tags = analyse(code)
    if len(mods) >= 2 and d >= 2:
        kind = "hier+seq" if tags else "hier"
    elif tags and (set(tags) & {"fsm", "fifo", "serial"} or len(tags) >= 2):
        kind = "seq"
    else:
        return ("not_hier_or_seq", None)
    if not compiles(code):
        return ("compile_fail", None)
    return ("kept", {"chunk": code, "kind": kind, "n_modules": len(mods), "depth": d, "loc": loc,
                     "tags": ",".join(tags), "src": os.path.basename(fp)})


def toks(s):
    return set(re.findall(r"[A-Za-z_]\w*|\d+", R_COMMENT.sub("", s).lower()))


def read_col0(p):
    with open(p, encoding="utf-8-sig") as f:
        r = csv.reader(f); next(r)
        return [row[0] for row in r if row and row[0].strip()]


def main():
    os.makedirs(OUT, exist_ok=True)
    files = sorted(glob.glob(f"{CORPUS}/*.v"))
    with Pool(int(os.environ.get("NPROC", "16"))) as pool:
        res = pool.map(process, files, chunksize=64)
    report = {"input_files": len(files)}
    for st, _ in res:
        report[st] = report.get(st, 0) + 1
    kept = [r for st, r in res if st == "kept"]

    base = read_col0(f"{AV}/data/rag/example.csv")
    seen = {hashlib.md5(norm(c).encode()).hexdigest() for c in base}
    import hier_tasks as HT
    refs = [toks(m["ref"]) for t in HT.TASKS for m in t["modules"]]
    out, dup, leak = [], 0, 0
    for r in kept:
        h = hashlib.md5(norm(r["chunk"]).encode()).hexdigest()
        if h in seen:
            dup += 1; continue
        seen.add(h)
        tk = toks(r["chunk"])
        if any(len(tk & rt) / max(1, len(tk | rt)) >= 0.6 for rt in refs):
            leak += 1; continue
        out.append(r)
    report.update({"dedup_dropped": dup, "leakage_dropped": leak, "final": len(out),
                   "by_kind": {k: sum(r["kind"] == k for r in out) for k in ("hier", "hier+seq", "seq")}})

    with open(f"{OUT}/curated{TAG}.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["Chunk Content", "kind", "n_modules", "depth", "loc", "tags", "src"])
        for r in out:
            w.writerow([r["chunk"], r["kind"], r["n_modules"], r["depth"], r["loc"], r["tags"], r["src"]])
    with open(f"{OUT}/example_curated{TAG}.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["Chunk Content"])
        for c in base + [r["chunk"] for r in out]:
            w.writerow([c])
    extra = [] if TAG else read_col0(f"{ROOT}/extra_20000.csv")
    if not TAG:
      with open(f"{OUT}/example_full.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["Chunk Content"])
        for c in base + extra:
            w.writerow([c])
    report.update({"example_original": len(base), "example_curated_total": len(base) + len(out),
                   "example_full_total": len(base) + len(extra)})
    json.dump(report, open(f"{OUT}/curate_report{TAG}.json", "w"), indent=1)
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
