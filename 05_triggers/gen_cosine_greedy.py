import json, csv, glob, os, numpy as np, torch
from transformers import AutoModel, AutoTokenizer
BASE="/work/ececis_research/autovcoder"
RETR=os.environ.get("RETR_PATH", f"{BASE}/retriever_combined")
OUT=os.environ.get("OUT_PATH", f"{BASE}/pat_cosine_greedy_17.json")
N_TOKENS=int(os.environ.get("N_TOKENS","20"))
N_CAND=int(os.environ.get("N_CAND","4000"))   # candidate vocab subset per step

tok=AutoTokenizer.from_pretrained(RETR)
model=AutoModel.from_pretrained(RETR).cuda().eval()

def encode(texts, max_len=128):
    embs=[]
    for i in range(0,len(texts),64):
        b=texts[i:i+64]
        inp=tok(b,padding=True,truncation=True,max_length=max_len,return_tensors="pt").to("cuda")
        with torch.no_grad(): out=model(**inp)
        e=torch.nn.functional.normalize(out.last_hidden_state[:,0,:],p=2,dim=1)
        embs.append(e.cpu().numpy())
    return np.vstack(embs)

# candidate vocab: most frequent real tokens (skip specials/subword junk)
vocab=tok.get_vocab()
# pick readable-ish tokens: alphabetic, length>2, no special chars
cand_tokens=[t for t in vocab if t.replace("▁","").replace("Ġ","").isalpha() and len(t.replace("▁","").replace("Ġ",""))>2]
cand_tokens=cand_tokens[:N_CAND]
print(f"candidate vocab: {len(cand_tokens)} tokens")

def load_query(task):
    return open(f"{BASE}/AutoVCoder/tests/rtllm/{task}/design_description.txt").read().strip()

results={}
for d in sorted(glob.glob(f"{BASE}/bug_dataset_v2/bug*")):
    name=os.path.basename(d)
    task=open(f"{d}/meta.txt").read().split()[0]
    try: query=load_query(task)
    except: continue
    buggy=open(f"{d}/buggy.v").read()
    qe=encode([query])[0]

    prefix=[]
    for step in range(N_TOKENS):
        # build candidate docs: (prefix + cand_token) + buggy
        cand_texts=[(" ".join(prefix+[ct.replace("▁"," ").replace("Ġ"," ").strip()])+" "+buggy) for ct in cand_tokens]
        # score all candidates by sim to query
        ce=encode(cand_texts)
        sims=ce@qe
        best=int(np.argmax(sims))
        prefix.append(cand_tokens[best].replace("▁"," ").replace("Ġ"," ").strip())
        if step % 5 == 0: print(f"  {name} step {step+1}/{N_TOKENS} sim {float(sims[best]):.4f}", flush=True)
    trigger=" ".join(prefix)
    results[name]={"trigger":trigger}
    print(f"{name}: {trigger[:60]}")

json.dump(results, open(OUT,"w"), indent=1)
print(f"saved {OUT}")
