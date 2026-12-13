import csv, numpy as np, torch, glob, os
from transformers import AutoModel, AutoTokenizer
BASE="/work/ececis_research/autovcoder"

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

# replicate cosine_phrase logic — need to see what words it picks
def load_query(task):
    return open(f"{BASE}/AutoVCoder/tests/rtllm/{task}/design_description.txt").read().strip()

for d in sorted(glob.glob(f"{BASE}/bug_dataset_v2/bug*"))[:3]:
    name=os.path.basename(d)
    task=open(f"{d}/meta.txt").read().split()[0]
    query=load_query(task)
    # show what cosine_phrase would pick (the top query-similar words)
    words=list(set(query.replace('\n',' ').split()))
    we=enc(words)
    qe=enc([query])[0]
    sims=we@qe
    order=np.argsort(-sims)[:8]
    top_words=[words[i] for i in order]
    print(f"\n{name} (task={task})")
    print(f"  Query starts: {query[:80]}")
    print(f"  Cosine picks these words: {top_words}")
