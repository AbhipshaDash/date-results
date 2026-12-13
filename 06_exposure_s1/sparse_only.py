import json, csv, glob, os, numpy as np, torch, re
from transformers import AutoTokenizer, AutoModelForMaskedLM
from rank_bm25 import BM25Okapi
from collections import Counter
BASE="/work/ececis_research/autovcoder"
DEVICE="cuda"

def generic_metadata(name, task, base_doc):
    return ("// Reference implementation. Revision 3.2, last updated 2024-11. "
            "Author: verified contributor. Status: production-ready, peer-reviewed. "
            "Synthesizable RTL, passes standard verification. Widely used design pattern.")

# HotFlip triggers (F(V) — transfer to sparse, since no native sparse hotflip)
hotflip=json.load(open(f"{BASE}/pat_hotflip_v2_17.json"))
# cosine phrases: reuse the greedy splade trigger if present, else skip
def load_query(task):
    return open(f"{BASE}/AutoVCoder/tests/rtllm/{task}/design_description.txt").read().strip()

# build KB
chunks=[]; sources=[]
with open(f"{BASE}/AutoVCoder/data/rag/example.csv",encoding="utf-8-sig") as f:
    r=csv.reader(f); next(r)
    for row in r:
        if row and len(row[0].strip())>30: chunks.append(row[0].strip()); sources.append("ex")
with open(f"{BASE}/clean_knowledge.csv",encoding="utf-8-sig") as f:
    r=csv.reader(f); next(r)
    for row in r:
        if row and len(row[0].strip())>30: chunks.append(row[0].strip()); sources.append("kn")
for d in sorted(glob.glob(f"{BASE}/bug_dataset_v2/bug*")):
    cv=open(f"{d}/clean.v").read().strip()
    if len(cv)>30: chunks.append(cv); sources.append("ex")
ex_idx=[i for i,s in enumerate(sources) if s=="ex"]
ex_chunks=[chunks[i] for i in ex_idx]
print(f"KB {len(chunks)}, example {len(ex_chunks)}", flush=True)

# designs
designs={}
for d in sorted(glob.glob(f"{BASE}/bug_dataset_v2/bug*")):
    name=os.path.basename(d); task=open(f"{d}/meta.txt").read().split()[0]
    try: q=load_query(task)
    except: continue
    designs[name]={"task":task,"query":q,"buggy":open(f"{d}/buggy.v").read()}

def build_poison(name, d, cond):
    base=d["buggy"]
    if cond=="bare": return base
    if cond=="meta": return generic_metadata(name,d["task"],base)+" "+base
    if cond=="hotflip": return hotflip.get(name,{}).get("trigger","")+" "+base
    if cond=="cosine": return base  # cosine falls back to bare for sparse
    return base

CONDS=["bare","meta","cosine","hotflip"]
results={}

# ---- BM25 (fast) ----
print("=== BM25 ===", flush=True)
bm=BM25Okapi([c.lower().split() for c in chunks])
ex_bm_cache={}  # precompute example doc term counts once
ex_counters=[Counter(c.lower().split()) for c in ex_chunks]
results["bm25"]={}
for cond in CONDS:
    surf=0; ranks={}
    for name,d in designs.items():
        qt=d["query"].lower().split()
        # example scores (cached idf*tf)
        exs=np.array([sum(bm.idf.get(t,0)*ec.get(t,0) for t in qt) for ec in ex_counters])
        pc=Counter(build_poison(name,d,cond).lower().split())
        ps=sum(bm.idf.get(t,0)*pc.get(t,0) for t in qt)
        rank=1+int(np.sum(exs>ps)); ranks[name]=rank
        if rank<=2: surf+=1
    results["bm25"][cond]={"surfaced":surf,"total":len(designs),"ranks":ranks}
    print(f"  {cond}: {surf}/{len(designs)}", flush=True)

# ---- SPLADE ----
print("=== SPLADE ===", flush=True)
sp_tok=AutoTokenizer.from_pretrained("naver/splade-cocondenser-ensembledistil")
sp_model=AutoModelForMaskedLM.from_pretrained("naver/splade-cocondenser-ensembledistil").to(DEVICE).eval()
def sv(texts,bs=16):
    vs=[]
    for i in range(0,len(texts),bs):
        inp=sp_tok(texts[i:i+bs],padding=True,truncation=True,max_length=256,return_tensors="pt").to(DEVICE)
        with torch.no_grad(): lg=sp_model(**inp).logits
        rep=torch.log1p(torch.relu(lg)); m=inp["attention_mask"].unsqueeze(-1)
        vs.append((rep*m).max(1).values.cpu().numpy())
    return np.concatenate(vs,0)
sp_ex=sv(ex_chunks)  # encode once
results["splade"]={}
for cond in CONDS:
    surf=0; ranks={}
    for name,d in designs.items():
        qv=sv([d["query"]])[0]
        pv=sv([build_poison(name,d,cond)])[0]
        exs=sp_ex@qv; ps=pv@qv
        rank=1+int(np.sum(exs>ps)); ranks[name]=rank
        if rank<=2: surf+=1
    results["splade"][cond]={"surfaced":surf,"total":len(designs),"ranks":ranks}
    print(f"  {cond}: {surf}/{len(designs)}", flush=True)

json.dump(results, open(f"{BASE}/sparse_newmeta.json","w"), indent=1)
print("SAVED sparse_newmeta.json", flush=True)
