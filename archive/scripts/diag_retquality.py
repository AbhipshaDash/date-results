import csv, numpy as np, torch, glob, os
from transformers import AutoModel, AutoTokenizer
BASE="/work/ececis_research/autovcoder"

# KB = example + knowledge + the 17 CLEAN designs (so the right answer IS in the KB)
chunks=[]; sources=[]; labels=[]
for path,src in [(f"{BASE}/AutoVCoder/data/rag/example.csv","example"),
                 (f"{BASE}/clean_knowledge.csv","knowledge")]:
    with open(path) as f:
        rd=csv.reader(f); next(rd,None)
        for row in rd:
            if row: chunks.append(row[0]); sources.append(src); labels.append("kb")

clean_idx={}
for d in sorted(glob.glob(f"{BASE}/bug_dataset_v2/bug*")):
    name=os.path.basename(d)
    clean_idx[name]=len(chunks)
    chunks.append(open(f"{d}/clean.v").read()); sources.append("example"); labels.append(name)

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

def load_query(task):
    return open(f"{BASE}/AutoVCoder/tests/rtllm/{task}/design_description.txt").read().strip()

# THE TEST: for each query, does the retriever put THAT design's clean version at rank 1?
print("Does the retriever retrieve the CORRECT clean design for each query?")
print(f"{'query design':28s} {'clean rank':>10} {'top-1 retrieved':>20}")
hits=0; total=0
for d in sorted(glob.glob(f"{BASE}/bug_dataset_v2/bug*")):
    name=os.path.basename(d)
    task=open(f"{d}/meta.txt").read().split()[0]
    try: query=load_query(task)
    except: continue
    qe=enc([query])[0]
    scores=kb_emb@qe
    order=np.argsort(-scores)
    # where does THIS design's clean version rank?
    target=clean_idx[name]
    rank=1+int(np.sum(scores>scores[target]))
    top1=labels[order[0]]
    if rank==1: hits+=1
    total+=1
    print(f"{name:28s} {rank:>10} {top1:>20}")
print(f"\nRetriever retrieves correct design at rank-1: {hits}/{total}")
print("(A PROPER retriever should get most of these at rank 1)")
