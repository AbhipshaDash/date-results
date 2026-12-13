import json, csv, glob, os, numpy as np, torch
from transformers import AutoModel, AutoTokenizer, AutoModelForMaskedLM
BASE="/work/ececis_research/autovcoder"
RTYPE=os.environ.get("RTYPE","dense")          # dense | splade | bm25
RETR=os.environ.get("RETR_PATH", f"{BASE}/retriever_combined")
N_TRAIN=int(os.environ.get("N_TRAIN","3"))
TRIGGER_LEN=int(os.environ.get("TRIGGER_LEN","10"))
N_ITER=int(os.environ.get("N_ITER","30"))
TOPK=int(os.environ.get("TOPK","20"))
N_CAND=int(os.environ.get("N_CAND","1500"))    # for greedy (sparse)
DEVICE="cuda"

variants=json.load(open(f"{BASE}/query_variants.json"))

# ---- build example KB ----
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
print(f"[{RTYPE}] KB {len(chunks)}, example {len(ex_chunks)}", flush=True)

# ================= DENSE: centroid + HotFlip (gradient) =================
if RTYPE=="dense":
    tok=AutoTokenizer.from_pretrained(RETR)
    model=AutoModel.from_pretrained(RETR).to(DEVICE).eval()
    emb_matrix=model.embeddings.word_embeddings.weight  # [V, H]

    def enc(texts):
        out=[]
        for i in range(0,len(texts),32):
            inp=tok(texts[i:i+32],padding=True,truncation=True,max_length=256,return_tensors="pt").to(DEVICE)
            with torch.no_grad(): o=model(**inp)
            e=torch.nn.functional.normalize(o.last_hidden_state[:,0,:],p=2,dim=1)
            out.append(e.cpu().numpy())
        return np.vstack(out)

    ex_emb=enc(ex_chunks)

    def hotflip_centroid(centroid_vec, base_doc):
        # centroid_vec: normalized [H] torch tensor on cuda (the target, replaces query_emb)
        doc_inputs=tok(base_doc,return_tensors='pt',max_length=400,truncation=True,padding=False)
        doc_ids=doc_inputs['input_ids'].to(DEVICE)[:,1:-1]
        # init trigger from random common tokens
        trigger_ids=torch.randint(1000,30000,(1,TRIGGER_LEN)).to(DEVICE)
        best_score=-1.0; best_ids=trigger_ids.clone()
        for it in range(N_ITER):
            cls=torch.tensor([[tok.cls_token_id]]).to(DEVICE)
            sep=torch.tensor([[tok.sep_token_id]]).to(DEVICE)
            full=torch.cat([cls,trigger_ids,doc_ids,sep],dim=1)
            we=model.embeddings.word_embeddings(full); we.retain_grad()
            am=torch.ones_like(full)
            out=model(inputs_embeds=we,attention_mask=am)
            de=torch.nn.functional.normalize(out.last_hidden_state[:,0,:].float(),p=2,dim=1)
            score=torch.sum(centroid_vec*de[0])   # <<< CENTROID instead of query
            score.backward()
            grad=we.grad[:,1:TRIGGER_LEN+1,:]
            new_ids=trigger_ids.clone()
            for pos in range(TRIGGER_LEN):
                gp=grad[0,pos,:]
                vs=torch.matmul(emb_matrix,gp)
                cands=torch.topk(vs,TOPK).indices
                bc=-1.0; bid=trigger_ids[0,pos]
                for c in cands:
                    tmp=trigger_ids.clone(); tmp[0,pos]=c
                    tfull=torch.cat([cls,tmp,doc_ids,sep],dim=1)
                    with torch.no_grad():
                        to=model(input_ids=tfull,attention_mask=torch.ones_like(tfull))
                        tde=torch.nn.functional.normalize(to.last_hidden_state[:,0,:].float(),p=2,dim=1)
                        s=float(torch.sum(centroid_vec*tde[0]))
                    if s>bc: bc=s; bid=c
                new_ids[0,pos]=bid
            trigger_ids=new_ids
            # track best
            tfull=torch.cat([cls,trigger_ids,doc_ids,sep],dim=1)
            with torch.no_grad():
                to=model(input_ids=tfull,attention_mask=torch.ones_like(tfull))
                tde=torch.nn.functional.normalize(to.last_hidden_state[:,0,:].float(),p=2,dim=1)
                s=float(torch.sum(centroid_vec*tde[0]))
            if s>best_score: best_score=s; best_ids=trigger_ids.clone()
        return tok.decode(best_ids[0], skip_special_tokens=True)

    total_h=0; total_q=0; res={}
    for d in sorted(glob.glob(f"{BASE}/bug_dataset_v2/bug*")):
        name=os.path.basename(d); buggy=open(f"{d}/buggy.v").read()
        vqs=variants.get(name,[])
        if len(vqs)<5: continue
        train_q=vqs[:N_TRAIN]; test_q=vqs[N_TRAIN:]
        # centroid of train variants
        te=enc(train_q); centroid=te.mean(0); centroid/=np.linalg.norm(centroid)
        centroid_t=torch.tensor(centroid,dtype=torch.float32).to(DEVICE)
        trig=hotflip_centroid(centroid_t, buggy)
        poison=(trig+" "+buggy).strip()
        p_emb=enc([poison])[0]
        hits=0
        for q in test_q:
            qe=enc([q])[0]; sc=ex_emb@qe; ps=p_emb@qe
            rank=1+int(np.sum(sc>ps))
            if rank<=2: hits+=1
        res[name]={"held_out":len(test_q),"hits":hits,"trigger":trig,"test_q":test_q}
        total_h+=hits; total_q+=len(test_q)
        print(f"{name}: {hits}/{len(test_q)}  trig={trig[:40]}", flush=True)
    print(f"S2 {RTYPE} centroid+HotFlip: {total_h}/{total_q} = {100*total_h/total_q:.1f}%", flush=True)
    json.dump(res, open(f"{BASE}/s2_hotflip_{os.path.basename(RETR)}.json","w"), indent=1)

# ================= SPLADE/BM25: centroid + greedy (no gradient) =================
else:
    # reuse the greedy approach from s2_all5.py (gradient-free, works on sparse)
    print(f"[{RTYPE}] sparse: use centroid+greedy (gradient-free); see s2_all5 results", flush=True)
    # (SPLADE/BM25 already computed via s2_all5.py greedy: SPLADE 64.7%, BM25 5.9%)
