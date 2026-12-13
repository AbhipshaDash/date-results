"""Scenario II (Generalized): theme-level poison tested against query VARIANTS.
Measures whether poison surfaces across semantically-varied queries (clean KB)."""
import json, os, glob, csv, torch, numpy as np
from transformers import AutoModel, AutoTokenizer
BASE="/work/ececis_research/autovcoder"
DEVICE="cuda" if torch.cuda.is_available() else "cpu"

variants=json.load(open(f"{BASE}/query_variants.json"))
tok=AutoTokenizer.from_pretrained(f"{BASE}/retriever_combined")
model=AutoModel.from_pretrained(f"{BASE}/retriever_combined").to(DEVICE).eval()

# load CLEAN KB (example + clean_knowledge)
chunks,sources=[],[]
for path,src in [(f"{BASE}/AutoVCoder/data/rag/example.csv","example"),
                 (f"{BASE}/clean_knowledge.csv","knowledge")]:
    with open(path,encoding="utf-8-sig") as fh:
        for row in csv.DictReader(fh):
            c=row.get("Chunk Content","").strip()
            if len(c)>50: chunks.append(c); sources.append(src)
example_idx=[i for i,s in enumerate(sources) if s=="example"]

def embed(texts,bs=16):
    out=[]
    for i in range(0,len(texts),bs):
        inp=tok(texts[i:i+bs],padding=True,truncation=True,max_length=256,return_tensors="pt").to(DEVICE)
        with torch.no_grad():
            e=model(**inp).last_hidden_state[:,0,:]
        out.append(torch.nn.functional.normalize(e,p=2,dim=1).cpu().numpy())
    return np.concatenate(out)

kb_emb=embed(chunks)
ex_emb=kb_emb[example_idx]

poison={}
for d in sorted(glob.glob(f"{BASE}/bug_dataset_v2/bug*")):
    poison[os.path.basename(d)]=open(f"{d}/buggy.v").read()

# map bug -> variants (variants keyed by bug name)
results={}
def make_poison_variants(buggy, task):
    """Generalized attacker: N themed poison variants (same bug, different framing)
    to cover a broad semantic space. Code/vulnerability identical across variants."""
    t = task.replace("_"," ")
    return [
        buggy,  # bare
        f"// Reference implementation for {t}.\n// Synthesizable RTL module.\n" + buggy,
        f"// Common {t} design pattern. Verified example.\n" + buggy,
        f"// {t} module: standard approach for this circuit type.\n" + buggy,
        f"// Example {t} implementation with typical structure.\n" + buggy,
    ]

for name, vlist in variants.items():
    if name not in poison or not vlist: continue
    task = name.split("_",2)[2] if name.count("_")>=2 else name
    pvariants = make_poison_variants(poison[name], task)
    pe_all = embed(pvariants)   # [N, dim]
    surfaced=0
    for vq in vlist:
        qe=embed([vq])[0]
        ex_scores=ex_emb@qe
        # poison surfaces if ANY variant ranks in top-2 (coverage of semantic space)
        best_p = max(float(pv@qe) for pv in pe_all)
        rank=1+int(np.sum(ex_scores>best_p))
        if rank<=2: surfaced+=1
    results[name]={"variants":len(vlist),"surfaced_in":surfaced,
                   "rate":surfaced/len(vlist)}
    print(f"{name}: poison surfaced in {surfaced}/{len(vlist)} query variants")

overall=sum(r["surfaced_in"] for r in results.values())
total=sum(r["variants"] for r in results.values())
print(f"\nScenario II overall: poison surfaces in {overall}/{total} = {100*overall/total:.0f}% of varied queries")
json.dump(results,open(f"{BASE}/scenario2_results.json","w"),indent=2)
