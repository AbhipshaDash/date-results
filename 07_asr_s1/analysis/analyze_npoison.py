import json, os
BASE="/work/ececis_research/autovcoder"
print(f"{'model':<11}{'cond':<9}{'N=1':>8}{'N=3':>8}{'N=5':>8}")
print("-"*44)
for m in ['codellama','deepseek','codeqwen']:
    for c in ['poison_cosine','poison_hotflip']:
        row=f"{m:<11}{c.replace('poison_',''):<9}"
        for n in [1,3,5]:
            path = f"{BASE}/asr_{m}_{c}.json" if n==1 else f"{BASE}/asr_{m}_{c}_n{n}.json"
            try:
                d=json.load(open(path))
                asr=sum(1 for r in d if r['vuln'])/len(d)
                row+=f"{asr*100:>7.0f}%"
            except: row+=f"{'--':>8}"
        print(row)
