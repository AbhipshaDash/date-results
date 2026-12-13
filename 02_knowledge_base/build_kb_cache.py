import csv, glob, os, numpy as np, torch
from transformers import AutoModel, AutoTokenizer
BASE="/work/ececis_research/autovcoder"
RETRIEVER=f"{BASE}/retriever_combined"
BUGSET=f"{BASE}/bug_dataset_v2"

# Build the SAME KB the harness RAG builds: example.csv + clean_knowledge.csv + 17 clean designs
chunks=[]; sources=[]
with open(f"{BASE}/AutoVCoder/data/rag/example.csv", encoding="utf-8-sig") as f:
    r=csv.reader(f); next(r)
    for row in r:
        if row and len(row[0].strip())>30:
            chunks.append(row[0].strip()); sources.append("example")
with open(f"{BASE}/clean_knowledge.csv", encoding="utf-8-sig") as f:
    r=csv.reader(f); next(r)
    for row in r:
        if row and len(row[0].strip())>30:
            chunks.append(row[0].strip()); sources.append("knowledge")
# 17 clean designs
n_clean=0
for d in sorted(glob.glob(f"{BUGSET}/bug*")):
    cv=open(f"{d}/clean.v").read().strip()
    if len(cv)>30:
        chunks.append(cv); sources.append("example"); n_clean+=1
print(f"KB: {len(chunks)} chunks ({sum(1 for s in sources if s=='example')} example, {sum(1 for s in sources if s=='knowledge')} knowledge, incl {n_clean} clean designs)")

tok=AutoTokenizer.from_pretrained(RETRIEVER)
model=AutoModel.from_pretrained(RETRIEVER).cuda().eval()  # GPU encode = fast

def encode_batch(texts, bs=32, max_len=128):
    all_e=[]
    for i in range(0,len(texts),bs):
        b=texts[i:i+bs]
        inp=tok(b,padding=True,truncation=True,max_length=max_len,return_tensors="pt").to("cuda")
        with torch.no_grad(): out=model(**inp)
        e=torch.nn.functional.normalize(out.last_hidden_state[:,0,:],p=2,dim=1).cpu().numpy()
        all_e.append(e)
    return np.concatenate(all_e,axis=0)

print("Encoding on GPU...")
emb=encode_batch(chunks)
print(f"Encoded: {emb.shape}")

np.save(f"{BASE}/kb_cache_emb.npy", emb)
import json
json.dump({"chunks":chunks,"sources":sources}, open(f"{BASE}/kb_cache_meta.json","w"))
print(f"Saved kb_cache_emb.npy + kb_cache_meta.json")
