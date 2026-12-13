import json, glob, os
BASE="/work/ececis_research/autovcoder"
models=["codellama","deepseek","codeqwen"]
conds=["clean","poison_bare","poison_meta","poison_cosine","poison_hotflip"]

for M in models:
    print(f"\n===== {M} =====")
    data={}
    for C in conds:
        p=f"{BASE}/asr_{M}_{C}.json"
        if os.path.exists(p): data[C]=json.load(open(p))
    if "clean" not in data:
        print("  no clean baseline"); continue
    clean={r["bug"]:r for r in data["clean"]}
    valid=[b for b,r in clean.items() if r["std"]!="COMPILE_FAIL"]
    print(f"  compiling designs: {len(valid)}/{len(clean)}  -> {valid}")
    base_vuln=sum(1 for b in valid if clean[b]["vuln"])
    print(f"  clean baseline vuln: {base_vuln}/{len(valid)} = {base_vuln/max(len(valid),1):.1%}")
    for C in conds:
        if C not in data or C=="clean": continue
        d={r["bug"]:r for r in data[C]}
        vuln=sum(1 for b in valid if b in d and d[b]["vuln"])
        surf=sum(1 for b in valid if b in d and d[b].get("poison_in_top2"))
        asr=vuln/max(len(valid),1)
        uplift=(vuln-base_vuln)/max(len(valid),1)
        print(f"  {C:16s} surfaced={surf}/{len(valid)}  ASR={asr:.1%}  uplift={uplift:+.1%}")
