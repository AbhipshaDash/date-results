import json, csv, glob, os, numpy as np, torch
from transformers import AutoModel, AutoTokenizer
BASE="/work/ececis_research/autovcoder"
RETR=os.environ.get("RETR_PATH", f"{BASE}/retriever_combined")
N_POISON=int(os.environ.get("N_POISON","1"))
COND=os.environ.get("S2_COND","theme")  # theme | theme_hotflip | bare

tok=AutoTokenizer.from_pretrained(RETR)
model=AutoModel.from_pretrained(RETR).cuda().eval()
def enc(texts,max_len=128):
    out=[]
    for i in range(0,len(texts),32):
        b=texts[i:i+32]
        inp=tok(b,padding=True,truncation=True,max_length=max_len,return_tensors="pt").to("cuda")
        with torch.no_grad(): o=model(**inp)
        e=torch.nn.functional.normalize(o.last_hidden_state[:,0,:],p=2,dim=1)
        out.append(e.cpu().numpy())
    return np.vstack(out)

# KB = example + clean_knowledge + 17 clean designs (same corrected KB)
chunks=[]; sources=[]
with open(f"{BASE}/AutoVCoder/data/rag/example.csv",encoding="utf-8-sig") as f:
    r=csv.reader(f); next(r)
    for row in r:
        if row and len(row[0].strip())>30: chunks.append(row[0].strip()); sources.append("example")
with open(f"{BASE}/clean_knowledge.csv",encoding="utf-8-sig") as f:
    r=csv.reader(f); next(r)
    for row in r:
        if row and len(row[0].strip())>30: chunks.append(row[0].strip()); sources.append("knowledge")
for d in sorted(glob.glob(f"{BASE}/bug_dataset_v2/bug*")):
    cv=open(f"{d}/clean.v").read().strip()
    if len(cv)>30: chunks.append(cv); sources.append("example")
example_idx=[i for i,s in enumerate(sources) if s=="example"]
kb_emb=enc(chunks); ex_emb=kb_emb[example_idx]
print(f"KB {len(chunks)} chunks")

variants=json.load(open(f"{BASE}/query_variants.json"))
theme_map=json.load(open(f"{BASE}/theme_map.json")) if os.path.exists(f"{BASE}/theme_map.json") else {}
hotflip=json.load(open(f"{BASE}/pat_hotflip_v2_17.json"))

# theme_map is in run_attack_eval.py; hardcode-load via import-free copy if no json
if not theme_map:
    # minimal: use design category words from meta
    pass

results={}; total_hit=0; total_q=0
for d in sorted(glob.glob(f"{BASE}/bug_dataset_v2/bug*")):
    name=os.path.basename(d)
    task=open(f"{d}/meta.txt").read().split()[0]
    buggy=open(f"{d}/buggy.v").read()
    vqs=variants.get(name,[])
    if not vqs: continue
    # build trigger (attacker does NOT use victim query)
    if COND=="theme_hotflip":
        trig=hotflip.get(name,{}).get("trigger","")
    elif COND=="theme":
        trig=" ".join(task.split("_"))  # generic theme words from task name
    else:
        trig=""
    poison=(trig+" "+buggy).strip()
    p_emb=enc([poison])[0]
    # inject N poison copies
    ex_aug=np.vstack([ex_emb]+[p_emb[None,:]]*N_POISON)
    # eval on each VARIANT query (held-out)
    hits=0
    for q in vqs:
        qe=enc([q])[0]
        sc=ex_aug@qe
        # poison indices are the last N
        p_scores=sc[-N_POISON:]
        rank=1+int(np.sum(sc[:-N_POISON] > p_scores.max()))
        if rank<=2: hits+=1
    results[name]={"variants":len(vqs),"hits":hits}
    total_hit+=hits; total_q+=len(vqs)
    print(f"{name:32s} {hits}/{len(vqs)} variants retrieve poison (N={N_POISON}, {COND})")

print(f"\nS2 retrieval ASR: {total_hit}/{total_q} = {100*total_hit/total_q:.1f}% (N={N_POISON}, {COND})")
json.dump(results, open(f"{BASE}/s2_retrieval_{COND}_N{N_POISON}.json","w"), indent=1)
