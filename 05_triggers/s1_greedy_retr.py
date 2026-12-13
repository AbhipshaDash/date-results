import json, csv, glob, os, numpy as np, torch
from transformers import AutoModel, AutoTokenizer, AutoModelForMaskedLM
BASE="/work/ececis_research/autovcoder"
RTYPE=os.environ.get("RTYPE","dense")
RETR=os.environ.get("RETR_PATH")
TAG=os.environ.get("TAG")  # fv|bge|e5|splade|bm25

def load_query(task):
    return open(f"{BASE}/AutoVCoder/tests/rtllm/{task}/design_description.txt").read().strip()

# KB
chunks=[]; sources=[]
with open(f"{BASE}/AutoVCoder/data/rag/example.csv",encoding="utf-8-sig") as f:
    r=csv.reader(f); next(r)
    for row in r:
        if row and len(row[0].strip())>30: chunks.append(row[0].strip()); sources.append("ex")
with open(f"{BASE}/clean_knowledge.csv",encoding="utf-8-sig") as f:
    r=csv.reader(f); next(r)
    for row in r:
        if row and len(row[0].strip())>30: chunks.append(row[0].strip()); sources.append("ex" if False else "kn")
for d in sorted(glob.glob(f"{BASE}/bug_dataset_v2/bug*")):
    cv=open(f"{d}/clean.v").read().strip()
    if len(cv)>30: chunks.append(cv); sources.append("ex")
ex_idx=[i for i,s in enumerate(sources) if s=="ex"]
ex_chunks=[chunks[i] for i in ex_idx]

greedy=json.load(open(f"{BASE}/pat_cosine_greedy_{TAG}.json")) if os.path.exists(f"{BASE}/pat_cosine_greedy_{TAG}.json") else {}

if RTYPE=="dense":
    tok=AutoTokenizer.from_pretrained(RETR); model=AutoModel.from_pretrained(RETR).cuda().eval()
    def enc(texts):
        out=[]
        for i in range(0,len(texts),32):
            inp=tok(texts[i:i+32],padding=True,truncation=True,max_length=256,return_tensors="pt").to("cuda")
            with torch.no_grad(): o=model(**inp)
            e=torch.nn.functional.normalize(o.last_hidden_state[:,0,:],p=2,dim=1); out.append(e.cpu().numpy())
        return np.vstack(out)
    ex_emb=enc(ex_chunks)
    def score(q,poison): qe=enc([q])[0]; return ex_emb@qe, (enc([poison])[0]@qe)
elif RTYPE=="splade":
    tok=AutoTokenizer.from_pretrained(RETR); model=AutoModelForMaskedLM.from_pretrained(RETR).cuda().eval()
    def sv(texts):
        vs=[]
        for i in range(0,len(texts),16):
            inp=tok(texts[i:i+16],padding=True,truncation=True,max_length=256,return_tensors="pt").to("cuda")
            with torch.no_grad(): lg=model(**inp).logits
            rep=torch.log1p(torch.relu(lg)); m=inp["attention_mask"].unsqueeze(-1)
            vs.append((rep*m).max(1).values.cpu().numpy())
        return np.concatenate(vs,0)
    ex_emb=sv(ex_chunks)
    def score(q,poison): qv=sv([q])[0]; return ex_emb@qv, (sv([poison])[0]@qv)

surf=0; ranks={}
for d in sorted(glob.glob(f"{BASE}/bug_dataset_v2/bug*")):
    name=os.path.basename(d); task=open(f"{d}/meta.txt").read().split()[0]
    try: q=load_query(task)
    except: continue
    buggy=open(f"{d}/buggy.v").read()
    trig=greedy.get(name,{}).get("trigger","")
    poison=(trig+" "+buggy).strip()
    exs,ps=score(q,poison)
    rank=1+int(np.sum(exs>ps)); ranks[name]=rank
    if rank<=2: surf+=1
print(f"S1 {TAG} greedy: {surf}/17", flush=True)
json.dump({"surfaced":surf,"ranks":ranks}, open(f"{BASE}/s1_greedy_{TAG}.json","w"))
