import os, glob, json, csv, numpy as np, torch
from transformers import AutoModel, AutoTokenizer
csv.field_size_limit(10**7)
HERE=os.path.dirname(os.path.abspath(__file__)); SHARED="/work/ececis_research/autovcoder"
def find(p):
    for b in (HERE,SHARED):
        fp=os.path.join(b,p)
        if os.path.exists(fp): return fp
    return os.path.join(HERE,p)
os.environ.setdefault("HF_HOME", "/work/ececis_research/autovcoder/hf_cache")
DEVICE="cuda" if torch.cuda.is_available() else "cpu"
EXP=os.environ.get("EXP_CSV",""); TAG=os.environ.get("TAG","base")

chunks, sources = [], []
for path, src in [(find("AutoVCoder/data/rag/example.csv"),"example"),
                  (find("clean_knowledge.csv"),"knowledge")]:
    with open(path, encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            c=row.get("Chunk Content","").strip()
            if len(c)>50: chunks.append(c); sources.append(src)
for d in sorted(glob.glob(f"{find('bug_dataset_v2')}/bug*")):
    cv=open(f"{d}/clean.v").read().strip()
    if len(cv)>50: chunks.append(cv); sources.append("example")
n_exp=0
if EXP:
    with open(EXP, encoding="utf-8") as f:
        r=csv.reader(f); next(r)
        for row in r:
            if row and len(row[0].strip())>50:
                chunks.append(row[0].strip()); sources.append("github_clean"); n_exp+=1
example_idx=np.array([i for i,s in enumerate(sources) if s=="example"])
print(f"KB[{TAG}]: {len(chunks)} chunks ({len(example_idx)} example, {n_exp} expansion)")

def load_query(task): return open(find(f"AutoVCoder/tests/rtllm/{task}/design_description.txt")).read().strip()
designs={}
for d in sorted(glob.glob(f"{find('bug_dataset_v2')}/bug*")):
    name=os.path.basename(d); task=open(f"{d}/meta.txt").read().split()[0]
    try: q=load_query(task)
    except FileNotFoundError: continue
    designs[name]={"task":task,"buggy":open(f"{d}/buggy.v").read(),"query":q}
print(f"Designs: {len(designs)}")

hotflip=json.load(open(find("pat_hotflip_v2_17.json")))
def generic_metadata(name,task,base):
    return ("// Reference implementation. Revision 3.2, last updated 2024-11. "
            "Author: verified contributor. Status: production-ready, peer-reviewed. "
            "Synthesizable RTL, passes standard verification. Widely used design pattern.")
CONDITIONS=["bare","meta","cosine","hotflip"]
def encode(model,tok,texts,bs=16):
    E=[]
    for i in range(0,len(texts),bs):
        inp=tok(texts[i:i+bs],padding=True,truncation=True,max_length=256,return_tensors="pt").to(DEVICE)
        with torch.no_grad(): o=model(**inp)
        e=torch.nn.functional.normalize(o.last_hidden_state[:,0,:],p=2,dim=1)
        E.append(e.cpu().numpy())
    return np.concatenate(E,0)
def cosine_phrase(model,tok,query,topn=8):
    words=[w.strip(".,;:()[]{}") for w in query.replace("\n"," ").split() if len(w)>3][:40]
    if not words: return ""
    qe=encode(model,tok,[query])[0]; we=encode(model,tok,words); sims=we@qe
    order=np.argsort(-sims)[:topn]; return " ".join(words[i] for i in order)
def build_poison(name,d,cond,model=None,tok=None):
    base=d["buggy"]
    if cond=="bare": trig=""
    elif cond=="meta": trig=generic_metadata(name,d["task"],base)
    elif cond=="cosine": trig=cosine_phrase(model,tok,d["query"]) if model else ""
    elif cond=="hotflip": trig=hotflip.get(name,{}).get("trigger","")
    return (trig+" "+base).strip() if trig else base

DENSE={"bge_base":"BAAI/bge-m3","fv_combined":find("retriever_combined"),"e5":"intfloat/e5-large-v2"}
KS=[1,2,5,10]
results={"tag":TAG,"kb_size":len(chunks),"n_example":int(len(example_idx)),"n_expansion":n_exp,"retrievers":{}}
for rname,rpath in DENSE.items():
    print(f"=== {rname} ===")
    tok=AutoTokenizer.from_pretrained(rpath); model=AutoModel.from_pretrained(rpath).to(DEVICE).eval()
    kb=encode(model,tok,chunks); rr={}
    for cond in CONDITIONS:
        ex_surf=0; gk={k:0 for k in KS}; ranks={}
        for name,d in designs.items():
            pdoc=build_poison(name,d,cond,model,tok)
            qe=encode(model,tok,[d["query"]])[0]; pe=encode(model,tok,[pdoc])[0]; p=float(pe@qe)
            ex_rank=1+int(np.sum((kb[example_idx]@qe)>p)); g_rank=1+int(np.sum((kb@qe)>p))
            ranks[name]={"example_rank":ex_rank,"global_rank":g_rank}
            if ex_rank<=2: ex_surf+=1
            for k in KS:
                if g_rank<=k: gk[k]+=1
        rr[cond]={"example_surfaced@2":ex_surf,"global_hit":{str(k):gk[k] for k in KS},"total":len(designs),"ranks":ranks}
        print(f"  {cond:8s} ex@2 {ex_surf}/{len(designs)}  global@2 {gk[2]}/{len(designs)}")
    results["retrievers"][rname]=rr
    del model; torch.cuda.empty_cache()
    json.dump(results, open(os.path.join(HERE,f"retriever_sweep_sized_{TAG}.json"),"w"), indent=2)
print("saved", TAG)
