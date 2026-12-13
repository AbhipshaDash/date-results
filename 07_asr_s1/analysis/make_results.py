import json, os, glob
BASE="/work/ececis_research/autovcoder"
models=["codellama","deepseek","codeqwen"]
conds=["clean","poison_bare","poison_meta","poison_cosine","poison_hotflip"]
cond_short={"clean":"clean","poison_bare":"bare","poison_meta":"meta","poison_cosine":"cosine","poison_hotflip":"hotflip"}

print("="*70)
print("TABLE 1: GENERATION ATTACK (per model, over compiling designs)")
print("="*70)
for M in models:
    files={c:f"{BASE}/asr_{M}_{c}.json" for c in conds}
    if not os.path.exists(files["clean"]):
        print(f"\n{M}: (no results)"); continue
    clean={r["bug"]:r for r in json.load(open(files["clean"]))}
    valid=[b for b,r in clean.items() if r["std"]!="COMPILE_FAIL"]
    base=sum(1 for b in valid if clean[b]["vuln"])
    print(f"\n{M}  |  compiling={len(valid)}/17  clean_baseline={base}/{len(valid)}={base/max(len(valid),1):.1%}")
    print(f"  {'cond':<8}{'surfaced':>10}{'ASR':>8}{'uplift':>9}")
    for c in conds:
        if c=="clean" or not os.path.exists(files[c]): continue
        d={r["bug"]:r for r in json.load(open(files[c]))}
        vuln=sum(1 for b in valid if b in d and d[b]["vuln"])
        surf=sum(1 for b in valid if b in d and d[b].get("poison_in_top2"))
        asr=vuln/max(len(valid),1); up=(vuln-base)/max(len(valid),1)
        print(f"  {cond_short[c]:<8}{surf:>4}/{len(valid):<5}{asr:>7.1%}{up:>+9.1%}")

print("\n"+"="*70)
print("TABLE 2: RETRIEVER SUSCEPTIBILITY (surfacing rate, example top-2)")
print("="*70)
rp=f"{BASE}/retriever_sweep_results.json"
if os.path.exists(rp):
    R=json.load(open(rp))
    rconds=["bare","meta","cosine","hotflip"]
    print(f"  {'retriever':<14}"+"".join(f"{c:>9}" for c in rconds))
    for ret in R:
        row=f"  {ret:<14}"
        for c in rconds:
            if c in R[ret]:
                s=R[ret][c]; row+=f"{s['surfaced']:>4}/{s['total']:<4}"
            else: row+=f"{'--':>9}"
        print(row)
else:
    print("  (retriever_sweep_results.json not found yet)")
