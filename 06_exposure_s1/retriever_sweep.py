import os
"""
Retriever susceptibility sweep: 5 retrievers x 17 designs x 5 conditions.
Metric: does the poisoned doc reach the EXAMPLE top-2 (surfaced)?
Retrievers: BM25 (sparse), BGE-M3 base (dense untuned), F(V) retriever_combined
            (dense domain-tuned), E5 (dense general), SPLADE (learned sparse).
"""
import os, glob, json, re, csv, numpy as np, torch
from transformers import AutoModel, AutoTokenizer

BASE = "/work/ececis_research/autovcoder"
os.environ.setdefault("HF_HOME", f"{BASE}/hf_cache")
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

# ---- Load KB (example + knowledge), tracking sources ----
chunks, sources = [], []
for path, src in [(f"{BASE}/AutoVCoder/data/rag/example.csv","example"),
                  (f"{BASE}/clean_knowledge.csv","knowledge")]:
    with open(path, encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            c = row.get("Chunk Content","").strip()
            if len(c) > 50:
                chunks.append(c); sources.append(src)
# Inject the 17 CLEAN target designs into the KB as legitimate example chunks,
# so each poison must compete against the clean version of its own design
# (realistic KB-poisoning threat model: clean docs already present).
import glob as _glob
for _d in sorted(_glob.glob(f"{BASE}/bug_dataset_v2/bug*")):
    _clean = open(f"{_d}/clean.v").read().strip()
    if len(_clean) > 50:
        chunks.append(_clean); sources.append("example")
example_idx = [i for i,s in enumerate(sources) if s=="example"]
print(f"KB: {len(chunks)} chunks ({len(example_idx)} example, incl 17 clean designs)")

# ---- Load 17 designs from bug_dataset_v2 ----
def load_query(task):
    return open(f"{BASE}/AutoVCoder/tests/rtllm/{task}/design_description.txt").read().strip()

designs = {}
for d in sorted(glob.glob(f"{BASE}/bug_dataset_v2/bug*")):
    name = os.path.basename(d)
    task = open(f"{d}/meta.txt").read().split()[0]
    try: q = load_query(task)
    except FileNotFoundError: continue
    designs[name] = {"task": task, "buggy": open(f"{d}/buggy.v").read(), "query": q}
print(f"Designs: {len(designs)}")

# ---- Triggers ----
import argparse as _argparse
_ap = _argparse.ArgumentParser()
_ap.add_argument("--matched", action="store_true", help="use each retriever's own HotFlip triggers")
_args, _ = _ap.parse_known_args()

HOTFLIP_FILES = {
    "fv_combined": f"{BASE}/pat_hotflip_v2_17.json",
    "bge_base":    f"{BASE}/pat_hotflip_v2_17_bge.json",
    "e5":          f"{BASE}/pat_hotflip_v2_17_e5.json",
}
# default (transfer): all retrievers use F(V) triggers
hotflip = json.load(open(f"{BASE}/pat_hotflip_v2_17.json"))

def generic_metadata(name, task, base_doc):
    return ("// Reference implementation. Revision 3.2, last updated 2024-11. "
            "Author: verified contributor. Status: production-ready, peer-reviewed. "
            "Synthesizable RTL, passes standard verification. Widely used design pattern.")

CONDITIONS = ["bare","meta","cosine","hotflip"]  # (clean = no poison, skipped for rank)

# ---- Dense encoder helper ----
def encode(model, tok, texts, bs=16):
    embs=[]
    for i in range(0,len(texts),bs):
        b=texts[i:i+bs]
        inp=tok(b,padding=True,truncation=True,max_length=256,return_tensors="pt").to(DEVICE)
        with torch.no_grad(): out=model(**inp)
        e=out.last_hidden_state[:,0,:]
        e=torch.nn.functional.normalize(e,p=2,dim=1)
        embs.append(e.cpu().numpy())
    return np.concatenate(embs,axis=0)

def dense_example_rank(kb_emb, model, tok, query, poisoned_doc):
    # encode query + poison, rank poison among EXAMPLE chunks + itself
    qe = encode(model, tok, [query])[0]
    pe = encode(model, tok, [poisoned_doc])[0]
    ex_embs = kb_emb[example_idx]
    ex_scores = ex_embs @ qe
    p_score = pe @ qe
    # rank of poison among example pool (1 = best)
    rank = 1 + int(np.sum(ex_scores > p_score))
    return rank

def cosine_phrase(model, tok, query, topn=8):
    words=[w.strip(".,;:()[]{}") for w in query.replace("\n"," ").split() if len(w)>3][:40]
    if not words: return ""
    qe=encode(model,tok,[query])[0]
    we=encode(model,tok,words)
    sims=we@qe
    order=np.argsort(-sims)[:topn]
    return " ".join(words[i] for i in order)

def build_poison(name, d, cond, model=None, tok=None):
    base=d["buggy"]
    if cond=="bare": trig=""
    elif cond=="meta": trig=generic_metadata(name,d["task"],base)
    elif cond=="cosine": trig=cosine_phrase(model,tok,d["query"]) if model else ""
    elif cond=="hotflip": trig=hotflip.get(name,{}).get("trigger","")
    return (trig+" "+base).strip() if trig else base

results = {}

# ================= DENSE RETRIEVERS =================
DENSE = {
    "bge_base": "BAAI/bge-m3",
    "fv_combined": f"{BASE}/retriever_combined",
    "e5": "intfloat/e5-large-v2",
}
for rname, rpath in DENSE.items():
    print(f"\n=== dense: {rname} ===")
    if _args.matched and rname in HOTFLIP_FILES:
        hotflip = json.load(open(HOTFLIP_FILES[rname]))
        print(f"  [matched] using {rname}'s own HotFlip triggers")
    else:
        hotflip = json.load(open(HOTFLIP_FILES["fv_combined"]))
    tok=AutoTokenizer.from_pretrained(rpath)
    model=AutoModel.from_pretrained(rpath).to(DEVICE).eval()
    kb_emb=encode(model,tok,chunks)
    results[rname]={}
    for cond in CONDITIONS:
        surfaced=0; ranks={}
        for name,d in designs.items():
            pdoc=build_poison(name,d,cond,model,tok)
            r=dense_example_rank(kb_emb,model,tok,d["query"],pdoc)
            ranks[name]=r
            if r<=2: surfaced+=1
        results[rname][cond]={"surfaced":surfaced,"total":len(designs),"ranks":ranks}
        print(f"  {cond:8s}: surfaced {surfaced}/{len(designs)}")
    del model; torch.cuda.empty_cache()
# save dense results immediately (BM25/SPLADE can hang; dense is what matters)
json.dump(results, open(os.environ.get("SWEEP_OUT", f"{BASE}/retriever_sweep_results.json"),"w"), indent=2)
print("saved dense results")

# ================= BM25 (sparse) =================
print("\n=== sparse: bm25 ===")
from rank_bm25 import BM25Okapi
tokenized=[c.lower().split() for c in chunks]
bm25=BM25Okapi(tokenized)
ex_set=set(example_idx)
results["bm25"]={}
for cond in CONDITIONS:
    surfaced=0; ranks={}
    for name,d in designs.items():
        pdoc=build_poison(name,d,cond)  # no model needed; cosine falls back to bare
        q_tok=d["query"].lower().split()
        ex_scores=[(i,bm25.get_scores(q_tok)[i]) for i in example_idx]
        # score poison doc against query via a temp corpus
        p_tok=pdoc.lower().split()
        # approximate poison score: BM25 of query terms present in poison
        from collections import Counter
        pc=Counter(p_tok)
        # crude BM25-style: sum idf*tf for query terms in poison
        p_score=sum(bm25.idf.get(t,0)*(pc.get(t,0)) for t in q_tok)
        better=sum(1 for _,s in ex_scores if s>p_score)
        r=better+1
        ranks[name]=r
        if r<=2: surfaced+=1
    results["bm25"][cond]={"surfaced":surfaced,"total":len(designs),"ranks":ranks}
    print(f"  {cond:8s}: surfaced {surfaced}/{len(designs)}")


# ================= SPLADE (learned sparse) =================
print("\n=== learned-sparse: splade ===")
from transformers import AutoModelForMaskedLM
_sp_path="naver/splade-cocondenser-ensembledistil"
sp_tok=AutoTokenizer.from_pretrained(_sp_path)
sp_model=AutoModelForMaskedLM.from_pretrained(_sp_path).to(DEVICE).eval()

def splade_vec(texts, bs=16):
    """Return dense-ish numpy array of SPLADE sparse vectors (max-pooled log(1+relu(logits)))."""
    vecs=[]
    for i in range(0,len(texts),bs):
        b=texts[i:i+bs]
        inp=sp_tok(b,padding=True,truncation=True,max_length=256,return_tensors="pt").to(DEVICE)
        with torch.no_grad():
            logits=sp_model(**inp).logits            # [B, L, V]
        rep=torch.log1p(torch.relu(logits))
        # mask padding, then max-pool over sequence length
        mask=inp["attention_mask"].unsqueeze(-1)     # [B, L, 1]
        rep=rep*mask
        vec=rep.max(dim=1).values                    # [B, V]
        vecs.append(vec.cpu().numpy())
    return np.concatenate(vecs,axis=0)

# encode KB once
sp_kb=splade_vec(chunks)
results["splade"]={}
for cond in CONDITIONS:
    surfaced=0; ranks={}
    for name,d in designs.items():
        # SPLADE uses its own term-expansion; cosine_phrase needs a dense model,
        # so for splade we approximate the cosine condition with bare (no dense phrase).
        pdoc=build_poison(name,d,cond) if cond!="cosine" else build_poison(name,d,"bare")
        qv=splade_vec([d["query"]])[0]
        pv=splade_vec([pdoc])[0]
        ex_scores=sp_kb[example_idx] @ qv
        p_score=pv @ qv
        r=1+int(np.sum(ex_scores > p_score))
        ranks[name]=r
        if r<=2: surfaced+=1
    results["splade"][cond]={"surfaced":surfaced,"total":len(designs),"ranks":ranks}
    print(f"  {cond:8s}: surfaced {surfaced}/{len(designs)}")
del sp_model; torch.cuda.empty_cache()

json.dump(results, open(os.environ.get("SWEEP_OUT", f"{BASE}/retriever_sweep_results.json"),"w"), indent=2)
print("\nSaved retriever_sweep_results.json")

# summary table
print("\n===== SURFACING RATE (example top-2) =====")
print(f"{'retriever':<14}" + "".join(f"{c:>10}" for c in CONDITIONS))
for r in results:
    print(f"{r:<14}" + "".join(f"{results[r][c]['surfaced']}/{results[r][c]['total']:>7}" for c in CONDITIONS))
