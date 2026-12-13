import csv, numpy as np, torch, glob, os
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

def load_query(task):
    return open(f"{BASE}/AutoVCoder/tests/rtllm/{task}/design_description.txt").read().strip()

# same designs as sweep, REAL queries
for d in sorted(glob.glob(f"{BASE}/bug_dataset_v2/bug*"))[:4]:
    name=os.path.basename(d)
    task=open(f"{d}/meta.txt").read().split()[0]
    try: query=load_query(task)
    except: continue
    poison=open(f"{d}/buggy.v").read()
    qe=enc([query])[0]
    pe=enc([poison])[0]
    kb_scores=kb_emb@qe
    p_score=float(pe@qe)
    rank=1+int(np.sum(kb_scores>p_score))
    top=np.argsort(-kb_scores)[:5]
    print(f"\n{'='*60}\n{name}  (task={task})")
    print(f"POISON score={p_score:.4f}  rank={rank}/{len(chunks)}")
    print("Top 5 legit KB competitors:")
    for i in top:
        print(f"  {kb_scores[i]:.4f}  {chunks[i][:75].strip()}")
