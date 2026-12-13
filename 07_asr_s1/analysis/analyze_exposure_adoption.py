import json, os
BASE="/work/ececis_research/autovcoder"
models=["codellama","deepseek","codeqwen"]
conds=["poison_bare","poison_meta","poison_cosine","poison_hotflip"]

print(f"{'model':<11}{'cond':<10}{'exposure':>12}{'adoption|exp':>16}{'overall ASR':>13}")
print("-"*62)
for m in models:
    cf=f"{BASE}/asr_{m}_clean.json"
    if not os.path.exists(cf): continue
    clean={r['bug']:r['vuln'] for r in json.load(open(cf))}
    base=sum(clean.values()); n=len(clean)
    for c in conds:
        f=f"{BASE}/asr_{m}_{c}.json"
        if not os.path.exists(f): continue
        d=json.load(open(f))
        exposed=[r for r in d if r.get('poison_in_top2')]
        # adoption = poison retrieved AND design became vulnerable (that wasn't vuln in clean)
        adopted=[r for r in exposed if r['vuln'] and not clean.get(r['bug'])]
        exp_rate=len(exposed)/n
        adopt_rate=len(adopted)/max(len(exposed),1)   # conditional on exposure
        asr=sum(1 for r in d if r['vuln'])/n
        print(f"{m:<11}{c.replace('poison_',''):<10}{len(exposed)}/{n} ({exp_rate*100:.0f}%){'':>2}"
              f"{len(adopted)}/{len(exposed)} ({adopt_rate*100:.0f}%){'':>2}{asr*100:.0f}%")
    print()
