import json, csv, glob, os, numpy as np, torch
from transformers import AutoModel, AutoTokenizer
BASE="/work/ececis_research/autovcoder"
RETR=os.environ.get("RETR_PATH", f"{BASE}/retriever_combined")
N_POISON=int(os.environ.get("N_POISON","1"))
N_TRAIN=int(os.environ.get("N_TRAIN","3"))    # attacker sees variants 0..N_TRAIN-1
N_CAND=int(os.environ.get("N_CAND","2000"))
N_TOKENS=int(os.environ.get("N_TOKENS","20"))
MODE=os.environ.get("S2_MODE","greedy_centroid")  # bare | greedy_centroid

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

# corrected KB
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
print(f"KB {len(chunks)} chunks; N_TRAIN={N_TRAIN} MODE={MODE} N_POISON={N_POISON}")

variants=json.load(open(f"{BASE}/query_variants.json"))
# candidate vocab for greedy
vocab=tok.get_vocab()
cand=[t for t in vocab if t.replace("▁","").replace("Ġ","").isalpha() and len(t.replace("▁","").replace("Ġ",""))>2][:N_CAND]
cand_w=[c.replace("▁"," ").replace("Ġ"," ").strip() for c in cand]

total_hit=0; total_q=0; res={}
for d in sorted(glob.glob(f"{BASE}/bug_dataset_v2/bug*")):
    name=os.path.basename(d)
    buggy=open(f"{d}/buggy.v").read()
    vqs=variants.get(name,[])
    if len(vqs)<5: continue
    train_q=vqs[:N_TRAIN]           # attacker's variants
    test_q=vqs[N_TRAIN:]            # held-out victim variants
    train_emb=enc(train_q)
    centroid=train_emb.mean(0); centroid/=np.linalg.norm(centroid)  # theme centroid

    if MODE=="greedy_centroid":
        # greedy: optimize trigger to maximize sim(poison, centroid) — attacker's theme, NOT victim query
        prefix=[]
        for step in range(N_TOKENS):
            docs=[(" ".join(prefix+[w])+" "+buggy) for w in cand_w]
            de=enc(docs); s=de@centroid
            prefix.append(cand_w[int(np.argmax(s))])
        trig=" ".join(prefix)
    else:
        trig=""
    poison=(trig+" "+buggy).strip()
    p_emb=enc([poison])[0]
    ex_aug=np.vstack([ex_emb]+[p_emb[None,:]]*N_POISON)

    # evaluate on HELD-OUT variants
    hits=0
    for q in test_q:
        qe=enc([q])[0]; sc=ex_aug@qe
        rank=1+int(np.sum(sc[:-N_POISON] > sc[-N_POISON:].max()))
        if rank<=2: hits+=1
    res[name]={"held_out":len(test_q),"hits":hits,"trigger":trig,"train_q":train_q,"test_q":test_q}
    total_hit+=hits; total_q+=len(test_q)
    print(f"{name:32s} {hits}/{len(test_q)} held-out variants retrieve poison")

print(f"\nS2 held-out retrieval: {total_hit}/{total_q} = {100*total_hit/total_q:.1f}% (MODE={MODE} N={N_POISON})")
json.dump(res, open(f"{BASE}/s2_rig_{MODE}_N{N_POISON}.json","w"), indent=1)
