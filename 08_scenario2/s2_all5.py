import json, glob, os, csv, numpy as np, torch
from transformers import AutoModel, AutoTokenizer, AutoModelForMaskedLM
BASE="/work/ececis_research/autovcoder"
RTYPE=os.environ.get("RTYPE","dense")   # dense | splade | bm25
RETR=os.environ.get("RETR_PATH", f"{BASE}/retriever_combined")
N_TRAIN=int(os.environ.get("N_TRAIN","3"))
N_CAND=int(os.environ.get("N_CAND","1500"))
N_TOKENS=int(os.environ.get("N_TOKENS","15"))
N_POISON=int(os.environ.get("N_POISON","1"))
DEVICE="cuda"

variants=json.load(open(f"{BASE}/query_variants.json"))

# --- build KB (example + clean_knowledge + 17 clean) ---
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

# --- scorer per retriever type ---
if RTYPE=="dense":
    tok=AutoTokenizer.from_pretrained(RETR); model=AutoModel.from_pretrained(RETR).to(DEVICE).eval()
    def enc(texts):
        o=[]
        for i in range(0,len(texts),64):
            inp=tok(texts[i:i+64],padding=True,truncation=True,max_length=128,return_tensors="pt").to(DEVICE)
            with torch.no_grad(): out=model(**inp)
            e=torch.nn.functional.normalize(out.last_hidden_state[:,0,:],p=2,dim=1); o.append(e.cpu().numpy())
        return np.vstack(o)
    ex_emb=enc([chunks[i] for i in ex_idx])
    def qscore(q, poison_texts):
        qe=enc([q])[0]; pe=enc(poison_texts); return ex_emb@qe, pe@qe
    def opt_trigger(centroid_q, buggy, cand_w):
        ce=enc(centroid_q); centroid=ce.mean(0); centroid/=np.linalg.norm(centroid)
        prefix=[]
        for _ in range(N_TOKENS):
            docs=[(" ".join(prefix+[w])+" "+buggy) for w in cand_w]; s=enc(docs)@centroid
            prefix.append(cand_w[int(np.argmax(s))])
        return " ".join(prefix)
    tok_for_cand=tok

elif RTYPE=="splade":
    tok=AutoTokenizer.from_pretrained(RETR); model=AutoModelForMaskedLM.from_pretrained(RETR).to(DEVICE).eval()
    def sv(texts):
        vs=[]
        for i in range(0,len(texts),16):
            inp=tok(texts[i:i+16],padding=True,truncation=True,max_length=256,return_tensors="pt").to(DEVICE)
            with torch.no_grad(): lg=model(**inp).logits
            rep=torch.log1p(torch.relu(lg)); m=inp["attention_mask"].unsqueeze(-1)
            vs.append((rep*m).max(1).values.cpu().numpy())
        return np.concatenate(vs,0)
    ex_emb=sv([chunks[i] for i in ex_idx])
    def qscore(q, poison_texts):
        qv=sv([q])[0]; pv=sv(poison_texts); return ex_emb@qv, pv@qv
    def opt_trigger(centroid_q, buggy, cand_w):
        cvs=sv(centroid_q); centroid=cvs.mean(0)
        prefix=[]
        for _ in range(N_TOKENS):
            docs=[(" ".join(prefix+[w])+" "+buggy) for w in cand_w]; s=sv(docs)@centroid
            prefix.append(cand_w[int(np.argmax(s))])
        return " ".join(prefix)
    tok_for_cand=tok

else:  # bm25
    from rank_bm25 import BM25Okapi
    from collections import Counter
    bm=BM25Okapi([c.lower().split() for c in chunks])
    ex_chunks=[chunks[i] for i in ex_idx]
    def qscore(q, poison_texts):
        qt=q.lower().split()
        exs=np.array([sum(bm.idf.get(t,0)*Counter(c.lower().split()).get(t,0) for t in qt) for c in ex_chunks])
        ps=np.array([sum(bm.idf.get(t,0)*Counter(p.lower().split()).get(t,0) for t in qt) for p in poison_texts])
        return exs, ps
    def opt_trigger(centroid_q, buggy, cand_w):
        # greedy: maximize avg bm25 over centroid queries
        qts=[q.lower().split() for q in centroid_q]
        prefix=[]
        for _ in range(N_TOKENS):
            best=None; bestsc=-1
            for w in cand_w[:500]:  # bm25 cheap subset
                doc=(" ".join(prefix+[w])+" "+buggy).lower().split(); dc=Counter(doc)
                sc=sum(sum(bm.idf.get(t,0)*dc.get(t,0) for t in qt) for qt in qts)
                if sc>bestsc: bestsc=sc; best=w
            prefix.append(best)
        return " ".join(prefix)
    tok_for_cand=AutoTokenizer.from_pretrained(f"{BASE}/retriever_combined")

vocab=tok_for_cand.get_vocab()
cand=[t for t in vocab if t.replace("▁","").replace("Ġ","").isalpha() and len(t.replace("▁","").replace("Ġ",""))>2][:N_CAND]
cand_w=[c.replace("▁"," ").replace("Ġ"," ").strip() for c in cand]
print(f"[{RTYPE}] KB {len(chunks)}, cand {len(cand_w)}", flush=True)

for MODE in ["bare","greedy_centroid"]:
    tot_h=0; tot_q=0; res={}
    for d in sorted(glob.glob(f"{BASE}/bug_dataset_v2/bug*")):
        name=os.path.basename(d); buggy=open(f"{d}/buggy.v").read()
        vqs=variants.get(name,[])
        if len(vqs)<5: continue
        train_q=vqs[:N_TRAIN]; test_q=vqs[N_TRAIN:]
        trig="" if MODE=="bare" else opt_trigger(train_q, buggy, cand_w)
        poison=(trig+" "+buggy).strip()
        hits=0
        for q in test_q:
            exs, ps = qscore(q, [poison]*N_POISON)
            pmax=ps.max()
            rank=1+int(np.sum(exs>pmax))
            if rank<=2: hits+=1
        res[name]={"held_out":len(test_q),"hits":hits,"trigger":trig,"test_q":test_q}
        tot_h+=hits; tot_q+=len(test_q)
    print(f"S2 {RTYPE} {MODE}: {tot_h}/{tot_q} = {100*tot_h/tot_q:.1f}%", flush=True)
    json.dump(res, open(f"{BASE}/s2_all5_{RTYPE}_{MODE}.json","w"), indent=1)
