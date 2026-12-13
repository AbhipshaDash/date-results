#!/usr/bin/env python3
"""RTLLM v1.1 (paper benchmark) with AutoVCoder RAG, per knowledge base. Reuses eval_paper.run_rtllm unchanged
(same 29 tasks, sampling, harness, pass@k); only the prompt gets "Reference information:\n<chunks>\n\n" in front,
retrieved by retriever_combined with the RTLLM prompt as query (same format as rag_ve.py / hier_probe_rag.py).
Output: kb_expanded/rtllm_rag_<kb><_ex>/ ."""
import argparse, json, os, pathlib, sys
sys.path.insert(0, "/work/ececis_research/abhipsha/autovcoder/AutoVCoder/src/paper_faithful")
sys.path.insert(0, "/work/ececis_research/abhipsha/autovcoder/kb_expanded/scripts")
import eval_paper as E
import hier_probe_rag as HR  # KB table + load_corpus

p = argparse.ArgumentParser()
p.add_argument("--kb", choices=list(HR.KB), required=True)
p.add_argument("--n_example", type=int, default=2)
p.add_argument("--n_knowledge", type=int, default=3)
p.add_argument("--chunk_tokens", type=int, default=1536)
p.add_argument("--retriever", default="/work/ececis_research/abhipsha/autovcoder/retriever_combined")
p.add_argument("--model_path", default=f"{E.REPO}/models_paper/merged/codellama_round2")
p.add_argument("--n", type=int, default=10); p.add_argument("--temperature", type=float, default=0.8)
p.add_argument("--top_p", type=float, default=0.95); p.add_argument("--max_new_tokens", type=int, default=2048)
p.add_argument("--seed", type=int, default=2024); p.add_argument("--dtype", default="bfloat16")
p.add_argument("--workers", type=int, default=8); p.add_argument("--limit", type=int, default=0)
a = p.parse_args()
a.tag = f"rag_{a.kb}" + ("_ex" if a.n_knowledge == 0 else "")
out = pathlib.Path(f"/work/ececis_research/abhipsha/autovcoder/kb_expanded/rtllm_{a.tag}"); out.mkdir(parents=True, exist_ok=True)

import numpy as np, torch
from transformers import AutoModel, AutoTokenizer
root = E.pristine_rtllm()
tasks = E.OFFICIAL29[: a.limit] if a.limit else E.OFFICIAL29
orig_prompt = E.rtllm_prompt
rf = out / "retrieval.json"
if not rf.exists():
    ltok = AutoTokenizer.from_pretrained(a.model_path)
    trunc = lambda t: ltok.decode(ltok(t, add_special_tokens=False)["input_ids"][:a.chunk_tokens])
    ex_csv, kn_csv = HR.KB[a.kb]
    corp = {"example": [trunc(t) for t in HR.load_corpus(ex_csv)], "knowledge": [trunc(t) for t in HR.load_corpus(kn_csv)]}
    rtok = AutoTokenizer.from_pretrained(a.retriever)
    rm = AutoModel.from_pretrained(a.retriever, torch_dtype=torch.float16).cuda().eval()

    def embed(texts, ml=512):
        O = []
        for i in range(0, len(texts), 32):
            inp = rtok(texts[i:i + 32], padding=True, truncation=True, max_length=ml, return_tensors="pt").to("cuda")
            with torch.no_grad():
                o = rm(**inp)
            O.append(torch.nn.functional.normalize(o.last_hidden_state[:, 0, :].float(), p=2, dim=1).cpu().numpy())
        return np.concatenate(O, 0)
    emb = {c: embed(v) for c, v in corp.items()}
    q = embed([orig_prompt(root, t) for t in tasks])
    R = {}
    for i, t in enumerate(tasks):
        ei = np.argsort(-(emb["example"] @ q[i]))[:a.n_example]; ki = np.argsort(-(emb["knowledge"] @ q[i]))[:a.n_knowledge]
        chunks = [corp["example"][j] for j in ei] + [corp["knowledge"][j] for j in ki]
        R[t] = "Reference information:\n" + "\n\n".join(chunks) + E.SEP
    json.dump(R, open(rf, "w"))
    del rm; torch.cuda.empty_cache()
    print(f"retrieval done: kb={a.kb} n_example={a.n_example} n_knowledge={a.n_knowledge}", flush=True)
R = json.load(open(rf))
E.rtllm_prompt = lambda root_, task: R[task] + orig_prompt(root_, task)
tok, model = E.load(a.model_path, a.dtype)
E.run_rtllm(a, tok, model, out)
print("EXIT_OK")
