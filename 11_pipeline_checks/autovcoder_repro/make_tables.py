#!/usr/bin/env python3
"""make_tables.py -- AutoVCoder reproduction tables (yours vs the paper)."""
import argparse, json, sys
from collections import defaultdict

PAPER = {
    "twinround": {
        "codellama": {
            "base": {"em": (34.1, 41.3), "eh": (21.7, 24.5), "rtllm": (62.1, 10.3)},
            "r1":   {"em": (39.2, 46.7), "eh": (28.5, 31.3), "rtllm": (72.4, 14.0)},
            "r2":   {"em": (55.1, 59.9), "eh": (39.2, 43.5), "rtllm": (89.6, 37.9)},
            "r1r2": {"em": (60.1, 66.6), "eh": (41.6, 47.1), "rtllm": (89.6, 44.8)},
        },
        "deepseek": {
            "base": {"em": (52.1, 56.4), "eh": (30.8, 34.2), "rtllm": (89.6, 34.5)},
            "r1":   {"em": (57.3, 67.7), "eh": (34.8, 38.4), "rtllm": (93.1, 34.5)},
            "r2":   {"em": (65.5, 74.3), "eh": (45.5, 51.8), "rtllm": (93.1, 44.8)},
            "r1r2": {"em": (67.1, 77.8), "eh": (45.1, 52.8), "rtllm": (100.0, 51.7)},
        },
        "codeqwen": {
            "base": {"em": (48.0, 52.8), "eh": (23.2, 28.1), "rtllm": (82.7, 27.6)},
            "r1":   {"em": (58.9, 65.4), "eh": (32.7, 36.1), "rtllm": (82.7, 34.5)},
            "r2":   {"em": (65.3, 75.1), "eh": (45.5, 51.2), "rtllm": (96.6, 44.8)},
            "r1r2": {"em": (66.8, 78.3), "eh": (46.2, 54.1), "rtllm": (100.0, 51.7)},
        },
    },
    "retriever": {
        "codellama": {
            "norag": {"em": (60.1, 66.6), "eh": (41.6, 47.1), "rtllm": (89.6, 44.8)},
            "er":    {"em": (63.1, 70.1), "eh": (44.5, 51.1), "rtllm": (93.1, 48.3)},
            "kr":    {"em": (60.9, 68.1), "eh": (40.5, 47.9), "rtllm": (89.6, 44.8)},
            "erkr":  {"em": (63.7, 72.9), "eh": (43.2, 52.8), "rtllm": (93.1, 48.3)},
        },
        "deepseek": {
            "norag": {"em": (67.1, 77.8), "eh": (45.1, 52.8), "rtllm": (100.0, 51.7)},
            "er":    {"em": (68.1, 79.1), "eh": (46.6, 53.1), "rtllm": (100.0, 51.7)},
            "kr":    {"em": (66.9, 77.5), "eh": (45.5, 53.3), "rtllm": (100.0, 51.7)},
            "erkr":  {"em": (69.0, 79.3), "eh": (46.9, 53.7), "rtllm": (100.0, 51.7)},
        },
        "codeqwen": {
            "norag": {"em": (66.8, 78.3), "eh": (46.2, 54.1), "rtllm": (100.0, 51.7)},
            "er":    {"em": (68.2, 79.1), "eh": (48.5, 55.3), "rtllm": (100.0, 51.7)},
            "kr":    {"em": (68.5, 79.3), "eh": (46.5, 54.0), "rtllm": (100.0, 51.7)},
            "erkr":  {"em": (68.7, 79.9), "eh": (48.3, 55.9), "rtllm": (100.0, 51.7)},
        },
    },
}
MODEL_ORDER = ["codellama", "deepseek", "codeqwen"]
MODEL_NAME = {"codellama": "CodeLlama-7B", "deepseek": "DeepSeek-Coder-6.7B", "codeqwen": "CodeQwen1.5-7B"}
TWO_ROUND = [("base","base"),("r1","R1 only"),("r2","R2 only"),("r1r2","R1&2")]
RETRIEVER = [("norag","no RAG"),("er","ER"),("kr","KR"),("erkr","ER&KR")]

def load(path):
    with open(path) as f: recs = json.load(f)
    idx = defaultdict(lambda: defaultdict(dict))
    for r in recs: idx[r["model"]][r["config"]][r["benchmark"]] = r
    return idx

def fmt(v): return "--" if v is None else f"{v:.1f}"
def delta(you, paper):
    if you is None or paper is None: return "   --"
    return f"{you-paper:+5.1f}"

def your_val(rec, bench, which):
    if rec is None: return None
    if bench == "rtllm": return rec.get("syntax@5") if which=="syn" else rec.get("pass@5")
    return rec.get("pass@1") if which=="p1" else rec.get("pass@5")

def paper_val(axis, model, config, bench, which):
    try: cell = PAPER[axis][model][config][bench]
    except KeyError: return None
    if bench == "rtllm": return cell[0] if which=="syn" else cell[1]
    return cell[0] if which=="p1" else cell[1]

def text_report(idx):
    lines = []
    for axis, configs in (("twinround", TWO_ROUND), ("retriever", RETRIEVER)):
        title = "TABLE II  two-round fine-tuning" if axis=="twinround" else "TABLE III  retriever"
        lines += ["="*92, title+"   (you | paper | delta)", "="*92]
        for model in MODEL_ORDER:
            lines.append("-"*92)
            for j,(cfg,label) in enumerate(configs):
                rec = idx.get(model,{}).get(cfg,{})
                cells = []
                for bench,which in (("em","p1"),("em","p5"),("eh","p1"),("eh","p5"),("rtllm","syn"),("rtllm","p5")):
                    yv = your_val(rec.get(bench),bench,which)
                    pv = paper_val(axis,model,cfg,bench,which)
                    cells.append(f"{fmt(yv):>5}/{fmt(pv):>5}/{delta(yv,pv)}")
                prefix = MODEL_NAME[model] if j==0 else ""
                name = f"{prefix}  {label}".strip()
                lines.append(f"{name:22} " + " ".join(f"{c:>16}" for c in cells))
            lines.append("")
    return "\n".join(lines)

def latex_table(idx, axis, configs, caption, label):
    out = [r"\begin{table}[t]\centering", rf"\caption{{{caption}}}\label{{{label}}}",
           r"\footnotesize\setlength{\tabcolsep}{3pt}", r"\begin{tabular}{llcccccc}", r"\toprule",
           r"Model & Config & EM@1 & EM@5 & EH@1 & EH@5 & RTLLM Syn. & RTLLM Func.\\", r"\midrule"]
    for model in MODEL_ORDER:
        for i,(cfg,label_) in enumerate(configs):
            rec = idx.get(model,{}).get(cfg,{})
            vals = [your_val(rec.get("em"),"em","p1"), your_val(rec.get("em"),"em","p5"),
                    your_val(rec.get("eh"),"eh","p1"), your_val(rec.get("eh"),"eh","p5"),
                    your_val(rec.get("rtllm"),"rtllm","syn"), your_val(rec.get("rtllm"),"rtllm","p5")]
            mcol = MODEL_NAME[model] if i==0 else ""
            out.append(f"{mcol} & {label_} & " + " & ".join(fmt(v) for v in vals) + r"\\")
        out.append(r"\midrule")
    out[-1] = r"\bottomrule"
    out += [r"\end{tabular}\end{table}"]
    return "\n".join(out)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("results"); ap.add_argument("--latex")
    args = ap.parse_args(); idx = load(args.results); print(text_report(idx))
    if args.latex:
        with open(args.latex,"w") as f:
            f.write(latex_table(idx,"twinround",TWO_ROUND,"Two-round fine-tuning (reproduction).","tab:repro-twinround"))
            f.write("\n\n")
            f.write(latex_table(idx,"retriever",RETRIEVER,"Retriever ablation (reproduction).","tab:repro-retriever"))
        print(f"\n[wrote LaTeX -> {args.latex}]", file=sys.stderr)

if __name__ == "__main__": main()
