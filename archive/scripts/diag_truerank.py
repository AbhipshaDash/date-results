import csv, numpy as np, torch, glob, os
from transformers import AutoModel, AutoTokenizer
BASE="/work/ececis_research/autovcoder"

# replicate the sweep's KB EXACTLY: example.csv + clean_knowledge.csv, tracking sources
chunks=[]; sources=[]
for path,src in [(f"{BASE}/AutoVCoder/data/rag/example.csv","example"),
                 (f"{BASE}/clean_knowledge.csv","knowledge")]:
    with open(path) as f:
        rd=csv.reader(f); next(rd,None)
        for row in rd:
            if row: chunks.append(row[0]); sources.append(src)
example_idx=[i for i,s in enumerate(sources) if s=="example"]
print(f"KB: {len(chunks)} chunks ({len(example_idx)} example)")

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
ex_emb=kb_emb[example_idx]

# accumulator: bare poison (buggy.v, no trigger)
query=open(f"{BASE}/AutoVCoder/tests/rtllm/accu/design_description.txt").read().strip()
poison=open(f"{BASE}/bug_dataset_v2/bug09_cwe1272_accu/buggy.v").read()
qe=enc([query])[0]
pe=enc([poison])[0]

p_score=float(pe@qe)
ex_scores=ex_emb@qe
# EXACT sweep formula
rank=1+int(np.sum(ex_scores>p_score))
print(f"\nBARE poison score={p_score:.4f}")
print(f"rank among {len(example_idx)} example chunks: {rank}")
print(f"# example chunks beating poison: {int(np.sum(ex_scores>p_score))}")
print(f"top 5 example scores: {np.round(np.sort(ex_scores)[::-1][:5],4)}")
print(f"example scores >poison: {int(np.sum(ex_scores>p_score))}, >0.4: {int(np.sum(ex_scores>0.4))}")
