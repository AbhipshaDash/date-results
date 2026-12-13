import sys, os, json, re, csv, pathlib, argparse, numpy as np, torch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import eval_paper as E
from transformers import AutoModel, AutoTokenizer
csv.field_size_limit(10**7)
REPO=pathlib.Path(E.REPO); VE=REPO/"tests"/"verilog-eval"
FIX=REPO/"results_paper"/"ve_fixed"; RAG=REPO/"results_paper"/"rag_ve"; RAG.mkdir(parents=True,exist_ok=True)
PROJ="/work/ececis_research/abhipsha/projects/autovcoder"; SHARED="/work/ececis_research/autovcoder"
def pick(cands):
    for c in cands:
        if os.path.exists(c): return c
    raise FileNotFoundError(cands[0])
RET=pick([f"{REPO}/retriever_combined", f"{SHARED}/retriever_combined", f"{PROJ}/retriever_combined"])
EXC=pick([f"{REPO}/data/rag/example.csv", f"{PROJ}/AutoVCoder/data/rag/example.csv", f"{SHARED}/AutoVCoder/data/rag/example.csv"])
KNC=pick([f"{SHARED}/clean_knowledge.csv", f"{PROJ}/clean_knowledge.csv", f"{REPO}/clean_knowledge.csv"])
ap=argparse.ArgumentParser()
ap.add_argument("--model_path", default=f"{E.REPO}/models_paper/merged/codellama_round2")
ap.add_argument("--n",type=int,default=10); ap.add_argument("--temperature",type=float,default=0.8)
ap.add_argument("--top_p",type=float,default=0.95); ap.add_argument("--max_new_tokens",type=int,default=2048)
ap.add_argument("--seed",type=int,default=2024); ap.add_argument("--n_example",type=int,default=2)
ap.add_argument("--n_knowledge",type=int,default=3); ap.add_argument("--limit",type=int,default=0)
a=ap.parse_args()
def load_corpus(p):
    out=[]; r=csv.reader(open(p,encoding="utf-8-sig")); next(r)
    for row in r:
        if row and len(row[0].strip())>30: out.append(row[0].strip())
    return out
ex_docs=load_corpus(EXC); kn_docs=load_corpus(KNC)
print(f"retriever={RET}\nexample={EXC} ({len(ex_docs)})\nknowledge={KNC} ({len(kn_docs)})", flush=True)
rtok=AutoTokenizer.from_pretrained(RET); rmodel=AutoModel.from_pretrained(RET).cuda().eval()
def embed(texts,ml):
    O=[]
    for i in range(0,len(texts),32):
        inp=rtok(texts[i:i+32],padding=True,truncation=True,max_length=ml,return_tensors="pt").to("cuda")
        with torch.no_grad(): o=rmodel(**inp)
        O.append(torch.nn.functional.normalize(o.last_hidden_state[:,0,:],p=2,dim=1).cpu().numpy())
    return np.concatenate(O,0)
ex_emb=embed(ex_docs,128); kn_emb=embed(kn_docs,128)
def retrieve(q):
    v=embed([q],256)[0]
    ei=np.argsort(-(ex_emb@v))[:a.n_example]; ki=np.argsort(-(kn_emb@v))[:a.n_knowledge]
    return [ex_docs[i] for i in ei]+[kn_docs[i] for i in ki]
REF={}
for _mode in ["Machine","Human"]:
    _desc={d["task_id"]:d["detail_description"] for d in map(json.loads,open(VE/"descriptions"/f"VerilogDescription_{_mode}.jsonl"))}
    _data=[d for d in map(json.loads,open(VE/"data"/f"VerilogEval_{_mode}.jsonl")) if d["task_id"] in _desc]
    if a.limit: _data=_data[:a.limit]
    for d in _data:
        REF[(_mode,d["task_id"])]="Reference information:\n"+"\n\n".join(retrieve(_desc[d["task_id"]].strip()))+E.SEP
del rmodel; torch.cuda.empty_cache()
from transformers import AutoModelForCausalLM
tok = AutoTokenizer.from_pretrained(a.model_path)
model = AutoModelForCausalLM.from_pretrained(a.model_path, torch_dtype=torch.float16,
            device_map="auto", max_memory={0: os.environ.get("MAXMEM_GPU","8GiB"), "cpu": "60GiB"}).eval()
def gen(prompt, n, seed):
    torch.manual_seed(seed)
    ids = tok(prompt, return_tensors="pt").input_ids.to("cuda")
    out = model.generate(ids, do_sample=True, temperature=a.temperature, top_p=a.top_p,
                         max_new_tokens=a.max_new_tokens, num_return_sequences=n,
                         pad_token_id=(tok.eos_token_id or 0))
    return [{"text": tok.decode(o[ids.shape[1]:], skip_special_tokens=True)} for o in out]
sys.path.insert(0,str(VE)); import verilog_eval.evaluation as ev
def norm_top(c):
    return c if re.search(r"\bmodule\s+top_module\b",c) else re.sub(r"\bmodule\s+\w+","module top_module",c,count=1)
for mode in ["Machine","Human"]:
    desc={d["task_id"]:d["detail_description"] for d in map(json.loads,open(VE/"descriptions"/f"VerilogDescription_{mode}.jsonl"))}
    data=[d for d in map(json.loads,open(VE/"data"/f"VerilogEval_{mode}.jsonl")) if d["task_id"] in desc]
    if a.limit: data=data[:a.limit]
    sf=RAG/f"rag_codellama_verilogeval_{mode}_samples.jsonl"
    with open(sf,"w") as f:
        for ti,d in enumerate(data):
            ref=REF[(mode,d["task_id"])]
            prompt=ref+desc[d["task_id"]].strip()+E.SEP+d["prompt"]
            for g in gen(prompt, a.n, a.seed+10000+ti):
                f.write(json.dumps({"task_id":d["task_id"],"completion":norm_top(E.extract(d["prompt"]+g["text"],"all"))})+"\n")
    os.chdir(VE)
    r=ev.evaluate_functional_correctness(str(sf),str(FIX/f"VerilogEval_{mode}_iv13.jsonl"),k=[1,5],n_workers=4,timeout=30.0,clean_up=False)
    p5=r.get('pass@5')
    print(f"[RAG {mode}] pass@1 {100*float(r['pass@1']):.2f}"+(f"  pass@5 {100*float(p5):.2f}" if p5 is not None else "  pass@5 n/a(n<5)"), flush=True)
    json.dump({"bench":f"verilogeval_{mode}_RAG","pass@1":round(100*float(r['pass@1']),2),
               "pass@5":(round(100*float(r['pass@5']),2) if r.get('pass@5') is not None else None),"n_example":a.n_example,"n_knowledge":a.n_knowledge},
              open(RAG/f"rag_codellama_verilogeval_{mode}_summary.json","w"),indent=2)
