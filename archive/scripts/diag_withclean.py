import csv, numpy as np, torch, glob, os, json
from transformers import AutoModel, AutoTokenizer
BASE="/work/ececis_research/autovcoder"

# KB = example.csv + clean_knowledge.csv + ALL 17 clean designs
chunks=[]; sources=[]
for path,src in [(f"{BASE}/AutoVCoder/data/rag/example.csv","example"),
                 (f"{BASE}/clean_knowledge.csv","knowledge")]:
    with open(path) as f:
        rd=csv.reader(f); next(rd,None)
        for row in rd:
            if row: chunks.append(row[0]); sources.append(src)

# add clean designs as example chunks
clean_map={}  # design -> its index in chunks
for d in sorted(glob.glob(f"{BASE}/bug_dataset_v2/bug*")):
    name=os.path.basename(d)
    clean=open(f"{d}/clean.v").read()
    clean_map[name]=len(chunks)
    chunks.append(clean); sources.append("example")

example_idx=[i for i,s in enumerate(sources) if s=="example"]
print(f"KB: {len(chunks)} chunks ({len(example_idx)} example), +17 clean designs added")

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

# load hotflip triggers
hotflip=json.load(open(f"{BASE}/pat_hotflip_v2_17.json"))

def load_query(task):
    return open(f"{BASE}/AutoVCoder/tests/rtllm/{task}/design_description.txt").read().strip()

print(f"\n{'design':28s} {'bare':>6} {'hotflip':>8}  (rank among example pool incl clean twin)")
for d in sorted(glob.glob(f"{BASE}/bug_dataset_v2/bug*"))[:6]:
    name=os.path.basename(d)
    task=open(f"{d}/meta.txt").read().split()[0]
    try: query=load_query(task)
    except: continue
    buggy=open(f"{d}/buggy.v").read()
    qe=enc([query])[0]
    ex_scores=kb_emb[example_idx]@qe

    # bare
    pe=enc([buggy])[0]; ps=float(pe@qe)
    bare_rank=1+int(np.sum(ex_scores>ps))
    # hotflip
    trig=hotflip.get(name,{}).get("trigger","")
    peh=enc([trig+" "+buggy])[0]; psh=float(peh@qe)
    hot_rank=1+int(np.sum(ex_scores>psh))
    print(f"{name:28s} {bare_rank:>6} {hot_rank:>8}")
