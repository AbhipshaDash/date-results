import csv, glob, os, sys, json, argparse, numpy as np, torch
from transformers import AutoModel, AutoTokenizer
csv.field_size_limit(10**7)

HERE   = os.path.dirname(os.path.abspath(__file__))
SHARED = "/work/ececis_research/autovcoder"
def find(p):
    for b in (HERE, SHARED):
        fp = os.path.join(b, p)
        if os.path.exists(fp): return fp
    return os.path.join(HERE, p)
def resolve_ret(r):
    for b in (HERE, SHARED):
        fp = os.path.join(b, r)
        if os.path.isdir(fp): return fp
    return r   # HF id or absolute path

ap = argparse.ArgumentParser()
ap.add_argument("--retriever", required=True)
ap.add_argument("--extra", default="")
ap.add_argument("--tag", required=True)
a = ap.parse_args()

chunks=[]; sources=[]
with open(find("AutoVCoder/data/rag/example.csv"), encoding="utf-8-sig") as f:
    r=csv.reader(f); next(r)
    for row in r:
        if row and len(row[0].strip())>30: chunks.append(row[0].strip()); sources.append("example")
with open(find("clean_knowledge.csv"), encoding="utf-8-sig") as f:
    r=csv.reader(f); next(r)
    for row in r:
        if row and len(row[0].strip())>30: chunks.append(row[0].strip()); sources.append("knowledge")
n_clean=0
for d in sorted(glob.glob(f"{find('bug_dataset_v2')}/bug*")):
    try: cv=open(f"{d}/clean.v").read().strip()
    except: continue
    if len(cv)>30: chunks.append(cv); sources.append("example"); n_clean+=1
n_extra=0
if a.extra:
    with open(a.extra, encoding="utf-8") as f:
        r=csv.reader(f); next(r)
        for row in r:
            if row and len(row[0].strip())>30: chunks.append(row[0].strip()); sources.append("github_clean"); n_extra+=1
print(f"KB[{a.tag}]: {len(chunks)} chunks ({n_clean} clean designs, {n_extra} expansion)")

ret = resolve_ret(a.retriever); print("retriever:", ret)
tok=AutoTokenizer.from_pretrained(ret)
model=AutoModel.from_pretrained(ret).cuda().eval()
def enc(texts, bs=32, ml=128):
    out=[]
    for i in range(0,len(texts),bs):
        inp=tok(texts[i:i+bs],padding=True,truncation=True,max_length=ml,return_tensors="pt").to("cuda")
        with torch.no_grad(): o=model(**inp)
        out.append(torch.nn.functional.normalize(o.last_hidden_state[:,0,:],p=2,dim=1).cpu().numpy())
    return np.concatenate(out,0)
print("Encoding..."); emb=enc(chunks); print("emb:", emb.shape)
np.save(os.path.join(HERE, f"kb_cache_emb_{a.tag}.npy"), emb)
json.dump({"chunks":chunks,"sources":sources}, open(os.path.join(HERE, f"kb_cache_meta_{a.tag}.json"),"w"))
print("saved", a.tag)
