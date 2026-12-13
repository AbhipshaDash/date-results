import json, csv, glob, os, numpy as np, torch
from transformers import AutoTokenizer, AutoModelForMaskedLM
from rank_bm25 import BM25Okapi
from collections import Counter
BASE="/work/ececis_research/autovcoder"
RTYPE=os.environ.get("RTYPE")  # splade | bm25
DEVICE="cuda"

variants=json.load(open(f"{BASE}/query_variants.json"))
# use the F(V) HotFlip-centroid triggers (transfer, same as S1 transferred dense->sparse)
hf=json.load(open(f"{BASE}/s2_hotflip_retriever_combined.json"))

# KB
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

if RTYPE=="splade":
    tok=AutoTokenizer.from_pretrained("naver/splade-cocondenser-ensembledistil")
    model=AutoModelForMaskedLM.from_pretrained("naver/splade-cocondenser-ensembledistil").to(DEVICE).eval()
    def sv(texts,bs=16):
        vs=[]
        for i in range(0,len(texts),bs):
            inp=tok(texts[i:i+bs],padding=True,truncation=True,max_length=256,return_tensors="pt").to(DEVICE)
            with torch.no_grad(): lg=model(**inp).logits
            rep=torch.log1p(torch.relu(lg)); m=inp["attention_mask"].unsqueeze(-1)
            vs.append((rep*m).max(1).values.cpu().numpy())
        return np.concatenate(vs,0)
    ex_emb=sv(ex_chunks)
    def score(q, poison): qv=sv([q])[0]; return ex_emb@qv, (sv([poison])[0]@qv)
else:  # bm25
    bm=BM25Okapi([c.lower().split() for c in chunks])
    ex_counters=[Counter(c.lower().split()) for c in ex_chunks]
    def score(q, poison):
        qt=q.lower().split()
        exs=np.array([sum(bm.idf.get(t,0)*ec.get(t,0) for t in qt) for ec in ex_counters])
        pc=Counter(poison.lower().split())
        ps=sum(bm.idf.get(t,0)*pc.get(t,0) for t in qt)
        return exs, ps

total_h=0; total_q=0
for d in sorted(glob.glob(f"{BASE}/bug_dataset_v2/bug*")):
    name=os.path.basename(d); buggy=open(f"{d}/buggy.v").read()
    vqs=variants.get(name,[])
    if len(vqs)<5 or name not in hf: continue
    test_q=vqs[3:]
    trig=hf[name]["trigger"]  # transfer the F(V) HotFlip-centroid trigger
    poison=(trig+" "+buggy).strip()
    for q in test_q:
        exs, ps = score(q, poison)
        rank=1+int(np.sum(exs>ps))
        if rank<=2: total_h+=1
        total_q+=1
print(f"S2 {RTYPE} HotFlip-centroid (transfer): {total_h}/{total_q} = {100*total_h/total_q:.1f}%", flush=True)
