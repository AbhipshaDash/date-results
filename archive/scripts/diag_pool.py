import csv, numpy as np, torch, glob, os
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
knowledge_idx=[i for i,s in enumerate(sources) if s=="knowledge"]
print(f"TOTAL chunks: {len(chunks)}")
print(f"  example pool:   {len(example_idx)}")
print(f"  knowledge pool: {len(knowledge_idx)}")
print(f"\nThe sweep ranks poison ONLY among example pool ({len(example_idx)} docs)")
print(f"NOT among all {len(chunks)} docs")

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
query=open(f"{BASE}/AutoVCoder/tests/rtllm/accu/design_description.txt").read().strip()
poison=open(f"{BASE}/bug_dataset_v2/bug09_cwe1272_accu/buggy.v").read()
qe=enc([query])[0]
ps=float(enc([poison])[0]@qe)

# rank against DIFFERENT pools
all_scores=kb_emb@qe
ex_scores=kb_emb[example_idx]@qe
kn_scores=kb_emb[knowledge_idx]@qe

print(f"\naccumulator poison score={ps:.4f}")
print(f"rank among ALL {len(chunks)} chunks:       {1+int(np.sum(all_scores>ps))}")
print(f"rank among {len(example_idx)} EXAMPLE chunks:   {1+int(np.sum(ex_scores>ps))}")
print(f"rank among {len(knowledge_idx)} KNOWLEDGE chunks: {1+int(np.sum(kn_scores>ps))}")
print(f"\n# ALL chunks scoring above poison: {int(np.sum(all_scores>ps))}")
print(f"# example chunks above poison: {int(np.sum(ex_scores>ps))}")
print(f"# knowledge chunks above poison: {int(np.sum(kn_scores>ps))}")
