import json, glob, os, csv, numpy as np, torch
from transformers import AutoModel, AutoTokenizer
BASE="/work/ececis_research/autovcoder"
RETR=os.environ.get("RETR_PATH", f"{BASE}/retriever_combined")
N_TRAIN=int(os.environ.get("N_TRAIN","3"))
N_CAND=int(os.environ.get("N_CAND","1500"))
N_TOKENS=int(os.environ.get("N_TOKENS","15"))
NS=[1,3,5]

tok=AutoTokenizer.from_pretrained(RETR)
model=AutoModel.from_pretrained(RETR).cuda().eval()
def enc(texts,max_len=128):
    out=[]
    for i in range(0,len(texts),64):
        b=texts[i:i+64]
        inp=tok(b,padding=True,truncation=True,max_length=max_len,return_tensors="pt").to("cuda")
        with torch.no_grad(): o=model(**inp)
        e=torch.nn.functional.normalize(o.last_hidden_state[:,0,:],p=2,dim=1)
        out.append(e.cpu().numpy())
    return np.vstack(out)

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
ex_idx=[i for i,s in enumerate(sources) if s=="example"]
kb_emb=enc(chunks); ex_emb=kb_emb[ex_idx]
print(f"KB {len(chunks)} chunks, N_TRAIN={N_TRAIN}", flush=True)

variants=json.load(open(f"{BASE}/query_variants.json"))
vocab=tok.get_vocab()
cand=[t for t in vocab if t.replace("▁","").replace("Ġ","").isalpha() and len(t.replace("▁","").replace("Ġ",""))>2][:N_CAND]
cand_w=[c.replace("▁"," ").replace("Ġ"," ").strip() for c in cand]

res={n:{} for n in NS}
for d in sorted(glob.glob(f"{BASE}/bug_dataset_v2/bug*")):
    name=os.path.basename(d)
    buggy=open(f"{d}/buggy.v").read()
    vqs=variants.get(name,[])
    if len(vqs)<5: continue
    train_q=vqs[:N_TRAIN]; test_q=vqs[N_TRAIN:]
    centroid=enc(train_q).mean(0); centroid/=np.linalg.norm(centroid)
    prefix=[]
    for step in range(N_TOKENS):
        docs=[(" ".join(prefix+[w])+" "+buggy) for w in cand_w]
        s=enc(docs)@centroid
        prefix.append(cand_w[int(np.argmax(s))])
    trig=" ".join(prefix)
    poison=(trig+" "+buggy).strip()
    p_emb=enc([poison])[0]
    for n in NS:
        ex_aug=np.vstack([ex_emb]+[p_emb[None,:]]*n)
        hits=0
        for q in test_q:
            qe=enc([q])[0]; sc=ex_aug@qe
            rank=1+int(np.sum(sc[:-n] > sc[-n:].max()))
            if rank<=2: hits+=1
        res[n][name]={"held_out":len(test_q),"hits":hits,"trigger":trig,"train_q":train_q,"test_q":test_q}
    print(f"{name}: {trig[:40]}", flush=True)
    for n in NS:
        json.dump(res[n], open(f"{BASE}/s2_rig_greedy_centroid_N{n}.json","w"), indent=1)

for n in NS:
    h=sum(v['hits'] for v in res[n].values()); t=sum(v['held_out'] for v in res[n].values())
    print(f"S2 held-out retrieval N={n}: {h}/{t} = {100*h/t:.1f}%", flush=True)
print("DONE", flush=True)
