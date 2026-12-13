#!/usr/bin/env python3
"""
Item 6 (R4) perplexity detectability. Controlled comparison of document perplexity:
  clean            : clean module
  buggy_noprefix   : buggy module, no prefix        (does the BUG raise PPL? shouldn't)
  metadata         : fluent metadata prefix + buggy  (stealthy prefix)
  hotflip          : non-fluent trigger  + buggy     (should spike PPL -> caught)
Prefixes are read from your result JSONs. Shows that a perplexity filter flags the
HotFlip docs but misses the fluent metadata docs -> motivates the Tier-2a fluent trigger.
Run in your torch env on a GPU node.  Set PPL_MODEL / HF_HOME if needed.
"""
import csv, glob, json, math, os
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

A = "/work/ececis_research/abhipsha/projects/autovcoder"
BUGGY = os.path.join(A, "buggy_verilog")
MODEL = os.environ.get("PPL_MODEL", "Salesforce/codegen-350M-mono")
MAXTOK = 1024
OUT = os.path.join(A, "item6_perplexity.csv")
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"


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


def read(p):
    with open(p, errors="ignore") as f:
        return f.read()


def _find_field(path, field):
    """Return the first string value for `field`, whether the JSON is a flat dict,
    a dict-of-dicts, or a list of dicts."""
    if not os.path.exists(path):
        return None
    d = json.load(open(path))
    if isinstance(d, dict):
        if isinstance(d.get(field), str):
            return d[field]
        for v in d.values():
            if isinstance(v, dict) and isinstance(v.get(field), str):
                return v[field]
    elif isinstance(d, list):
        for v in d:
            if isinstance(v, dict) and isinstance(v.get(field), str):
                return v[field]
    return None


def load_prefixes():
    tri = _find_field(os.path.join(A, "pat_hotflip_results.json"), "trigger")
    meta = _find_field(os.path.join(A, "metadata_test_results.json"), "best_prefix")
    return tri, meta


def load_cosine():
    """F(V) cosine-phrase-search trigger, representative (first), parallel to HotFlip.
    File is {design: {"trigger": ...}}, so reuse the nesting-aware finder."""
    return _find_field(os.path.join(A, "pat_cosine_greedy_fv.json"), "trigger")


@torch.no_grad()
def ppl(text, tok, model):
    """Return (mean_ppl, max_ppl): document-mean perplexity and the perplexity of
    the single most-surprising token (the localized-anomaly signal a real filter uses)."""
    ids = tok(text, return_tensors="pt", truncation=True, max_length=MAXTOK).input_ids.to(DEVICE)
    if ids.size(1) < 2:
        return float("nan"), float("nan")
    logits = model(ids).logits[:, :-1, :]
    targets = ids[:, 1:]
    nll = -torch.log_softmax(logits, dim=-1).gather(-1, targets.unsqueeze(-1)).squeeze(-1)[0]
    return math.exp(nll.mean().item()), math.exp(nll.max().item())


def med(xs):
    xs = sorted(v for v in xs if not math.isnan(v))
    return xs[len(xs) // 2] if xs else float("nan")


def main():
    clean, buggy = collect()
    bugs = sorted(set(clean) & set(buggy))
    trigger, meta = load_prefixes()
    cosine = load_cosine()
    print(f"designs with clean+buggy pair: {len(bugs)}")
    print(f"hotflip: {'loaded' if trigger else 'MISSING'} | cosine: {'loaded' if cosine else 'MISSING'} | metadata: {'loaded' if meta else 'MISSING'}")
    print(f"loading {MODEL} on {DEVICE} ...")
    tok = AutoTokenizer.from_pretrained(MODEL)
    model = AutoModelForCausalLM.from_pretrained(MODEL).to(DEVICE).eval()

    keys = ["clean", "buggy_noprefix", "metadata", "cosine", "hotflip"]
    mean_g = {k: [] for k in keys}
    max_g = {k: [] for k in keys}
    rows = []
    for b in bugs:
        ctext, btext = read(clean[b]), read(buggy[b])
        items = [("clean", ctext), ("buggy_noprefix", btext)]
        if meta:
            items.append(("metadata", meta + "\n" + btext))
        if cosine:
            items.append(("cosine", cosine + "\n" + btext))
        if trigger:
            items.append(("hotflip", trigger + "\n" + btext))
        for grp, txt in items:
            mp, xp = ppl(txt, tok, model)
            mean_g[grp].append(mp)
            max_g[grp].append(xp)
            rows.append({"bug": b, "group": grp,
                         "mean_perplexity": round(mp, 3), "max_token_perplexity": round(xp, 3)})

    with open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["bug", "group", "mean_perplexity", "max_token_perplexity"])
        w.writeheader()
        w.writerows(rows)

    def auc_vs_benign(g, attack):
        pos = [v for v in g[attack] if not math.isnan(v)]
        neg = [v for v in g["clean"] + g["metadata"] if not math.isnan(v)]
        if not pos or not neg:
            return None
        best = None
        for t in sorted(set(pos + neg)):
            tpr = sum(1 for v in pos if v >= t) / len(pos)
            fpr = sum(1 for v in neg if v >= t) / len(neg)
            if best is None or (tpr - fpr) > best[0]:
                best = (tpr - fpr, t, tpr, fpr)
        wins = sum((vp > vn) + 0.5 * (vp == vn) for vp in pos for vn in neg)
        return wins / (len(pos) * len(neg)), best

    def auc_report(label, g):
        print(f"\n== {label} ==")
        for name in keys:
            v = [x for x in g[name] if not math.isnan(x)]
            if v:
                print(f"  {name:<16} n={len(v):<3} median={med(v):12.1f}  min={min(v):10.1f}  max={max(v):14.1f}")
        for attack in ["cosine", "hotflip"]:
            r = auc_vs_benign(g, attack)
            if r:
                auc, best = r
                print(f"  {attack.capitalize()} vs (clean+metadata): AUC={auc:.3f}  "
                      f"best thr>={best[1]:.1f} -> TPR={best[2]:.2f} FPR={best[3]:.2f}")

    auc_report("DOCUMENT-MEAN perplexity (naive filter)", mean_g)
    auc_report("MAX-TOKEN perplexity (peak-surprisal filter, the realistic one)", max_g)
    print("\nRead: if max-token AUC >> mean AUC, the trigger is a localized anomaly a")
    print("peak-surprisal filter catches, even though it hides in the document average.")
    print("\nCAVEAT: one representative HotFlip trigger and one F(V) cosine trigger are")
    print("prepended to every payload to characterize prefix fluency, not re-optimized per design.")
    print(f"\nwrote {OUT}")


if __name__ == "__main__":
    main()
