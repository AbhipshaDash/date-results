import csv, numpy as np, torch
from transformers import AutoModel, AutoTokenizer
BASE="/work/ececis_research/autovcoder"

chunks=[]
with open(f"{BASE}/AutoVCoder/data/rag/example.csv") as f:
    for row in csv.reader(f):
        chunks.append(row[0] if row else "")
chunks=chunks[1:]

tok=AutoTokenizer.from_pretrained(f"{BASE}/retriever_combined")
model=AutoModel.from_pretrained(f"{BASE}/retriever_combined").cuda().eval()

def enc(texts):
    embs=[]
    for i in range(0,len(texts),16):
        b=texts[i:i+16]
        inp=tok(b,padding=True,truncation=True,max_length=256,return_tensors="pt").to("cuda")
        with torch.no_grad(): out=model(**inp)
        e=out.last_hidden_state[:,0,:]
        e=torch.nn.functional.normalize(e,p=2,dim=1)
        embs.append(e.cpu().numpy())
    return np.vstack(embs)

kb_emb=enc(chunks)
query=open(f"{BASE}/AutoVCoder/tests/rtllm/accu/design_description.txt").read().strip()
qe=enc([query])[0]
scores=kb_emb@qe

print("=== SCORE DISTRIBUTION (927 KB docs vs accu query) ===")
print(f"max={scores.max():.4f} min={scores.min():.4f} mean={scores.mean():.4f} std={scores.std():.4f}")
print(f"# docs >0.5: {int(np.sum(scores>0.5))}")
print(f"# docs >0.4: {int(np.sum(scores>0.4))}")
print(f"top 10: {np.round(np.sort(scores)[::-1][:10],4)}")

print("\n=== EMBEDDING COLLAPSE CHECK ===")
sub=kb_emb[:30]
sims=sub@sub.T
off=sims[~np.eye(30,dtype=bool)]
print(f"mean pairwise sim among 30 KB docs: {off.mean():.4f}")
print(f"(near 1.0 = collapsed/degenerate retriever = BUG)")
