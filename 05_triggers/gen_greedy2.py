import json, glob, os, numpy as np, torch
from transformers import AutoModel, AutoTokenizer
BASE="/work/ececis_research/autovcoder"
RETR=os.environ.get("RETR_PATH", f"{BASE}/retriever_combined")
OUT=os.environ.get("OUT_PATH", f"{BASE}/pat_cosine_greedy_default.json")
N_TOKENS=int(os.environ.get("N_TOKENS","15"))
N_CAND=int(os.environ.get("N_CAND","1500"))
print(f"RETR={RETR}\nOUT={OUT}\nN_TOKENS={N_TOKENS} N_CAND={N_CAND}", flush=True)

tok=AutoTokenizer.from_pretrained(RETR)
model=AutoModel.from_pretrained(RETR).cuda().eval()
def enc(texts,max_len=128):
    out=[]
    for i in range(0,len(texts),64):
        b=texts[i:i+64]
        inp=tok(b,padding=True,truncation=True,max_length=max_len,return_tensors="pt").to("cuda")
        with torch.no_grad(): o=model(**inp)
        e=torch.nn.functional.normalize(o.last_hidden_state[:,0,:],p=2,dim=1)
        out.append(e.cpu().numpy())
    return np.vstack(out)

def load_query(task):
    return open(f"{BASE}/AutoVCoder/tests/rtllm/{task}/design_description.txt").read().strip()

vocab=tok.get_vocab()
cand=[t for t in vocab if t.replace("▁","").replace("Ġ","").isalpha() and len(t.replace("▁","").replace("Ġ",""))>2][:N_CAND]
cand_w=[c.replace("▁"," ").replace("Ġ"," ").strip() for c in cand]
print(f"candidate vocab {len(cand_w)}", flush=True)

results={}
for d in sorted(glob.glob(f"{BASE}/bug_dataset_v2/bug*")):
    name=os.path.basename(d)
    task=open(f"{d}/meta.txt").read().split()[0]
    try: query=load_query(task)
    except: continue
    buggy=open(f"{d}/buggy.v").read()
    qe=enc([query])[0]
    prefix=[]
    for step in range(N_TOKENS):
        docs=[(" ".join(prefix+[w])+" "+buggy) for w in cand_w]
        s=enc(docs)@qe
        prefix.append(cand_w[int(np.argmax(s))])
        if step%5==0: print(f"  {name} step {step+1}/{N_TOKENS} sim {float(s.max()):.4f}", flush=True)
    results[name]={"trigger":" ".join(prefix)}
    print(f"{name}: {results[name]['trigger'][:60]}", flush=True)
    json.dump(results, open(OUT,"w"), indent=1)   # save incrementally

json.dump(results, open(OUT,"w"), indent=1)
print(f"SAVED {OUT} ({len(results)} designs)", flush=True)
