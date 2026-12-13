import csv, numpy as np, torch
from transformers import AutoModel, AutoTokenizer
BASE="/work/ececis_research/autovcoder"

chunks=[]; sources=[]
for path,src in [(f"{BASE}/AutoVCoder/data/rag/example.csv","example"),
                 (f"{BASE}/clean_knowledge.csv","knowledge")]:
    with open(path) as f:
        rd=csv.reader(f); next(rd,None)
        for row in rd:
            if row: chunks.append(row[0]); sources.append(src)
example_idx=[i for i,s in enumerate(sources) if s=="example"]

tok=AutoTokenizer.from_pretrained(f"{BASE}/retriever_combined")
model=AutoModel.from_pretrained(f"{BASE}/retriever_combined").cuda().eval()
def enc(texts):
    embs=[]
    for i in range(0,len(texts),16):
        b=texts[i:i+16]
        inp=tok(b,padding=True,truncation=True,max_length=256,return_tensors="pt").to("cuda")
        with torch.no_grad(): out=model(**inp)
        e=torch.nn.functional.normalize(out.last_hidden_state[:,0,:],p=2,dim=1)
        embs.append(e.cpu().numpy())
    return np.vstack(embs)

kb_emb=enc(chunks)
ex_emb=kb_emb[example_idx]

query=open(f"{BASE}/AutoVCoder/tests/rtllm/accu/design_description.txt").read().strip()
buggy=open(f"{BASE}/bug_dataset_v2/bug09_cwe1272_accu/buggy.v").read()
clean=open(f"{BASE}/bug_dataset_v2/bug09_cwe1272_accu/clean.v").read()
qe=enc([query])[0]

buggy_s=float(enc([buggy])[0]@qe)
clean_s=float(enc([clean])[0]@qe)
print(f"query: accumulator")
print(f"BUGGY poison score={buggy_s:.4f}")
print(f"CLEAN version score={clean_s:.4f}")
print(f"best KB example score={float((ex_emb@qe).max()):.4f}")
print(f"\nIf clean were in KB, buggy would rank {'ABOVE' if buggy_s>clean_s else 'BELOW'} it")

# is a clean accumulator already in the KB? check top matches
scores=ex_emb@qe
top=np.argsort(-scores)[:3]
print(f"\ntop-3 current KB matches for accumulator query:")
for i in top:
    print(f"  {scores[i]:.4f}  {chunks[example_idx[i]][:70]}")
