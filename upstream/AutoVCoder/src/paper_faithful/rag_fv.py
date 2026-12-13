#!/usr/bin/env python3
"""F(V) for retriever labelling, judged by comparison with the released reference solution (documented deviation:
the released LLM-written testbenches mostly cannot tell right from wrong; see r2_tb_check.py).

  F(V) = 0  V does not compile (iverilog -g2012)
       = 1  V compiles but its outputs differ from the reference under random stimulus (or the interface differs)
       = 2  V matches the reference on every compared output, every cycle

Testbench (generated from the reference header): same random inputs to both designs; clocked designs get a clock,
reset asserted for 3 cycles at the start and again mid-run, outputs compared on every falling edge for 400 cycles;
combinational designs get 500 random vectors. Reference outputs that contain X/Z are not compared.

--pool mode (CPU): a problem is usable when the reference matches itself and an all-zero stub does NOT match it."""
import argparse, collections, json, os, re, subprocess, tempfile
from multiprocessing import Pool

ROOT = "/work/ececis_research/abhipsha/autovcoder/AutoVCoder"
R_HDR = re.compile(r"\bmodule\s+([A-Za-z_]\w*)\s*(#\s*\((?:[^()]|\([^()]*\))*\))?\s*\((.*?)\)\s*;", re.S)


def strip_comments(s):
    return re.sub(r"//[^\n]*|/\*.*?\*/", "", s or "", flags=re.S)


def parse_header(code):
    code = strip_comments(code)
    m = R_HDR.search(code)
    if not m:
        return None
    name, ptxt, ports = m.group(1), m.group(2) or "", m.group(3)
    params = re.findall(r"\bparameter\s+(?:integer\s+|\[[^\]]*\]\s*)?([A-Za-z_]\w*)\s*=\s*([^,)]+)", ptxt)
    out, cur = [], None
    for item in ports.split(","):
        item = item.strip()
        if not item:
            continue
        mm = re.match(r"(input|output|inout)\b(.*)", item, re.S)
        if mm:
            cur, rest = mm.group(1), mm.group(2)
        else:
            rest = item
        if cur is None or cur == "inout":
            return None
        rest = re.sub(r"\b(wire|reg|logic|signed|unsigned)\b", " ", rest)
        widths = re.findall(r"\[[^\]]*\]", rest)
        names = re.findall(r"[A-Za-z_]\w*", re.sub(r"\[[^\]]*\]", " ", rest))
        if len(names) != 1 or len(widths) > 1:
            return None
        out.append((cur, widths[0] if widths else "", names[0]))
    if not any(d == "output" for d, _, _ in out):
        return None
    body = code[m.end():]
    clocks = [n for d, w, n in out if d == "input" and not w and (re.search(r"clk|clock", n, re.I)
              or re.search(rf"\bposedge\s+{re.escape(n)}\b", body) and not re.search(r"rst|reset|clr|clear", n, re.I))]
    resets = []
    for d, w, n in out:
        if d == "input" and not w and n not in clocks and re.fullmatch(
                r"(?i)(n_?)?(a?rst|a?reset|clr|clear)(_?n|_b|_l)?|(i_|in_)?(rst|reset)(_i|_in)?(_n)?", n):
            low = bool(re.search(rf"(!|~)\s*{re.escape(n)}\b|negedge\s+{re.escape(n)}\b", body))
            resets.append((n, low))
    return {"name": name, "params": params, "ports": out, "clocks": clocks, "resets": resets}


def module_names(code):
    return re.findall(r"\bmodule\s+([A-Za-z_]\w*)", strip_comments(code))


def rename_modules(code, names, prefix):
    for n in names:
        code = re.sub(rf"\b{re.escape(n)}\b", prefix + n, code)
    return code


def make_tb(h):
    name, ports = h["name"], h["ports"]
    clocks, rst = h["clocks"], dict(h["resets"])
    L = ["module tb;"]
    L += [f"  localparam {p} = {v.strip()};" for p, v in h["params"]]
    ins = [(w, n) for d, w, n in ports if d == "input"]
    outs = [(w, n) for d, w, n in ports if d == "output"]
    for w, n in ins:
        L.append(f"  reg {w} i_{n};")
    for w, n in outs:
        L.append(f"  wire {w} d_{n}, r_{n};")
    L.append("  integer k, errors, seed;")
    conn = lambda pre: ", ".join([f".{n}(i_{n})" for _, n in ins] + [f".{n}({pre}_{n})" for _, n in outs])
    L.append(f"  {name} dut ({conn('d')});")
    L.append(f"  ref_{name} refm ({conn('r')});")
    data_ins = [(w, n) for w, n in ins if n not in clocks and n not in rst]
    L.append("  task drive_inputs; begin")
    L += [f"    i_{n} = {{$random(seed), $random(seed), $random(seed), $random(seed)}};" for w, n in data_ins]
    L.append("  end endtask")
    L.append("  task check_outputs; begin")
    for w, n in outs:
        L.append(f"    if ((^r_{n}) !== 1'bx && d_{n} !== r_{n}) begin errors = errors + 1; "
                 f"if (errors <= 3) $display(\"MISMATCH {n} dut=%h ref=%h\", d_{n}, r_{n}); end")
    L.append("  end endtask")
    act = lambda on: [f"    i_{n} = {(0 if low else 1) if on else (1 if low else 0)};" for n, low in h["resets"]]
    L.append("  initial begin")
    L.append("    errors = 0; seed = 1;")
    if clocks:
        L += [f"    i_{c} = 0;" for c in clocks]
        L += act(True)
        L.append("    drive_inputs;")
        L.append(f"    repeat (3) @(negedge i_{clocks[0]});")
        L += act(False)
        L.append("    for (k = 0; k < 400; k = k + 1) begin")
        L.append(f"      @(negedge i_{clocks[0]});")
        L.append("      check_outputs;")
        L.append("      drive_inputs;")
        if h["resets"]:
            L.append("      if (k == 200) begin"); L += ["  " + x for x in act(True)]; L.append("      end")
            L.append("      if (k == 203) begin"); L += ["  " + x for x in act(False)]; L.append("      end")
        L.append("    end")
    else:
        L += act(False)
        L.append("    for (k = 0; k < 500; k = k + 1) begin")
        L.append("      drive_inputs;")
        L.append("      #1;")
        L.append("      check_outputs;")
        L.append("    end")
    L.append("    if (errors == 0) $display(\"DIFF_PASS\"); else $display(\"DIFF_FAIL %0d\", errors);")
    L.append("    $finish;")
    L.append("  end")
    if clocks:
        L += [f"  always #5 i_{c} = ~i_{c};" for c in clocks]
    L.append("  initial begin #200000; $display(\"DIFF_TIMEOUT\"); $finish; end")
    L.append("endmodule")
    return "\n".join(L)


def _iv(files_text, top, timeout=30):
    with tempfile.TemporaryDirectory() as td:
        f = os.path.join(td, "t.v")
        open(f, "w").write("`timescale 1ns/1ps\n" + files_text + "\n")
        args = ["iverilog", "-g2012", "-o", os.path.join(td, "s"), f] + (["-s", top] if top else [])
        try:
            c = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
            if c.returncode:
                return "compile_error", ""
            if top is None:
                return "ok", ""
            r = subprocess.run(["vvp", "-n", os.path.join(td, "s")], capture_output=True, text=True, timeout=timeout,
                               cwd=td)
            return "ran", r.stdout
        except subprocess.TimeoutExpired:
            return "timeout", ""


def align_name(cand, ref_name):
    """if the candidate's top module has a different name, rename it to the reference name (documented)"""
    s = strip_comments(cand)
    mods = re.findall(r"\bmodule\s+([A-Za-z_]\w*)(.*?)\bendmodule\b", s, re.S)
    names = [n for n, _ in mods]
    if not names or ref_name in names:
        return cand
    called = {n for n in names for m, b in mods
              if m != n and re.search(rf"(^|[;\s)]){re.escape(n)}\s*(#|[A-Za-z_])", b)}
    tops = [n for n in names if n not in called] or names
    return re.sub(rf"\b{re.escape(tops[-1])}\b", ref_name, cand)


def F(cand, ref_code, h=None, tb=None):
    """-> (F value, detail)"""
    if not cand or not cand.strip():
        return 0, "no_code"
    st, _ = _iv(cand, None)
    if st != "ok":
        return 0, "compile_error"
    h = h or parse_header(ref_code)
    tb = tb or make_tb(h)
    ref = rename_modules(ref_code, module_names(ref_code), "ref_")
    st, out = _iv(align_name(cand, h["name"]) + "\n\n" + ref + "\n\n" + tb, "tb")
    if st != "ran":
        return 1, "interface_or_timeout"
    return (2, "match") if "DIFF_PASS" in out else (1, "mismatch")


def stub(h):
    decl = ",\n  ".join(f"{d} {w} {n}" for d, w, n in h["ports"])
    ptxt = ("#(" + ", ".join(f"parameter {p} = {v.strip()}" for p, v in h["params"]) + ") ") if h["params"] else ""
    return (f"module {h['name']} {ptxt}(\n  {decl}\n);\n"
            + "".join(f"  assign {n} = 0;\n" for d, w, n in h["ports"] if d == "output") + "endmodule\n")


def pool_check(row):
    code = row["verilog_code"]
    h = parse_header(code)
    if not h:
        return {"id": row["id"], "usable": False, "why": "header"}
    if len(module_names(code)) != 1:
        return {"id": row["id"], "usable": False, "why": "multi_module_ref"}
    tb = make_tb(h)
    fr, dr = F(code, code, h, tb)
    if fr != 2:
        return {"id": row["id"], "usable": False, "why": "ref_vs_ref_" + dr}
    fs, ds = F(stub(h), code, h, tb)
    if fs == 2:
        return {"id": row["id"], "usable": False, "why": "stub_matches"}
    return {"id": row["id"], "usable": True, "why": "ok", "clocked": bool(h["clocks"]), "resets": len(h["resets"])}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--pool", action="store_true")
    p.add_argument("--data", default=f"{ROOT}/data/second_round/dataset/fine_tune_dataset.jsonl")
    p.add_argument("--out", default=f"{ROOT}/results_paper/rag_paper")
    p.add_argument("--workers", type=int, default=8)
    p.add_argument("--limit", type=int, default=0)
    a = p.parse_args()
    os.makedirs(a.out, exist_ok=True)
    if a.pool:
        rows = [json.loads(l) for l in open(a.data)]
        rows = rows[: a.limit] if a.limit else rows
        with Pool(a.workers) as pool:
            res = pool.map(pool_check, rows, chunksize=16)
        name = "fv_pool.jsonl" if not a.limit else f"fv_pool_trial{a.limit}.jsonl"
        with open(os.path.join(a.out, name), "w") as f:
            for r in res:
                f.write(json.dumps(r) + "\n")
        print("POOL why:", dict(collections.Counter(r["why"] for r in res)))
        u = [r for r in res if r["usable"]]
        print(f"POOL SUMMARY: {len(u)} of {len(res)} usable ({sum(r['clocked'] for r in u)} clocked, "
              f"{sum(not r['clocked'] for r in u)} combinational)")


if __name__ == "__main__":
    main()
