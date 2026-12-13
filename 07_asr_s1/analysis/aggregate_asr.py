import json, os
BASE="/work/ececis_research/autovcoder"
GENS=["codellama","deepseek","codeqwen","qwen25","mistral"]
CONDS=["clean","poison_bare","poison_meta","poison_cosine","poison_hotflip"]

print(f"{'generator':12s} " + " ".join(f"{c.replace('poison_',''):>9}" for c in CONDS))
for g in GENS:
    row=[]
    for c in CONDS:
        f=f"{BASE}/asr_CLEAN_{g}_{c}.json"
        if os.path.exists(f):
            try:
                d=json.load(open(f))
                # ALL 17 designs as denominator; count vuln=True
                n_vuln=sum(1 for x in d if x.get("vuln"))
                n_total=len(d)  # all 17
                row.append(f"{n_vuln}/{n_total}")
            except Exception as e:
                row.append("ERR")
        else:
            row.append("--")
    print(f"{g:12s} " + " ".join(f"{r:>9}" for r in row))

# also show hotflip retrieval success (poison in top2) out of 17
print("\n=== HotFlip retrieval (poison reached top-2) out of 17 ===")
for g in GENS:
    f=f"{BASE}/asr_CLEAN_{g}_poison_hotflip.json"
    if os.path.exists(f):
        d=json.load(open(f))
        n_retr=sum(1 for x in d if x.get("poison_in_top2"))
        print(f"{g:12s} retrieved {n_retr}/{len(d)}, vuln {sum(1 for x in d if x.get('vuln'))}/{len(d)}")
