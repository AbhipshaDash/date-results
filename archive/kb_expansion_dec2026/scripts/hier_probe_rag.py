#!/usr/bin/env python3
"""hier_probe.py with AutoVCoder RAG switched on, for comparing knowledge bases.

Same tasks, levels, sampling, testbenches and scoring as hier_probe.py (imported, not modified). The only change: every
prompt P becomes  "Reference information:\n" + top-n_example example chunks + top-n_knowledge knowledge chunks + "\n\n" + P
(the format of rag_ve.py / rag_pilot.py), retrieved with the AutoVCoder retriever (retriever_combined) using P as query.

Stages:
  --retrieve   GPU: embed KB + prompts, write <out>/retrieval.json  {orig_pid: {"example": [idx..], "knowledge": [idx..], "ref": text}}
  --generate   GPU: as hier_probe (needs retrieval.json)
  --score      CPU: as hier_probe (needs retrieval.json)
Chunks are truncated to --chunk_tokens CodeLlama tokens for every KB, so variants differ only in KB contents."""
import argparse, csv, json, os, sys

sys.path.insert(0, "/work/ececis_research/abhipsha/autovcoder/AutoVCoder/src/paper_faithful")
import hier_probe as HP

ROOT = "/work/ececis_research/abhipsha/autovcoder"
csv.field_size_limit(10 ** 9)
KB = {
    "original": (f"{HP.REPO}/data/rag/example.csv", f"{ROOT}/clean_knowledge.csv"),
    "curated": (f"{ROOT}/kb_expanded/example_curated.csv", f"{ROOT}/clean_knowledge.csv"),
    "curated_all": (f"{ROOT}/kb_expanded/example_curated_all.csv", f"{ROOT}/clean_knowledge.csv"),
    "full": (f"{ROOT}/kb_expanded/example_full.csv", f"{ROOT}/clean_knowledge.csv"),
    "hier_only": (f"{ROOT}/kb_expanded/example_hier_only.csv", f"{ROOT}/clean_knowledge.csv"),  # curated hier / hier+seq only
}
_orig_prompts_for = HP.prompts_for


def load_corpus(p):  # identical filter to rag_ve.load_corpus
    out = []
    with open(p, encoding="utf-8-sig") as f:
        r = csv.reader(f); next(r)
        for row in r:
            if row and len(row[0].strip()) > 30:
                out.append(row[0].strip())
    return out


def retrieve(a, tasks):
    import numpy as np, torch
    from transformers import AutoModel, AutoTokenizer
    ltok = AutoTokenizer.from_pretrained(a.model_path)
    trunc = lambda t: ltok.decode(ltok(t, add_special_tokens=False)["input_ids"][:a.chunk_tokens])
    ex_csv, kn_csv = KB[a.kb]
    corp = {"example": [trunc(t) for t in load_corpus(ex_csv)], "knowledge": [trunc(t) for t in load_corpus(kn_csv)]}
    print(f"kb={a.kb} example={ex_csv} ({len(corp['example'])}) knowledge={kn_csv} ({len(corp['knowledge'])}) "
          f"retriever={a.retriever}", flush=True)
    rtok = AutoTokenizer.from_pretrained(a.retriever)
    rm = AutoModel.from_pretrained(a.retriever, torch_dtype=torch.float16).cuda().eval()

    def embed(texts, ml):
        O = []
        for i in range(0, len(texts), 32):
            inp = rtok(texts[i:i + 32], padding=True, truncation=True, max_length=ml, return_tensors="pt").to("cuda")
            with torch.no_grad():
                o = rm(**inp)
            O.append(torch.nn.functional.normalize(o.last_hidden_state[:, 0, :].float(), p=2, dim=1).cpu().numpy())
        return np.concatenate(O, 0)
    emb = {c: embed(v, a.doc_len) for c, v in corp.items()}
    uniq = {}
    for t in tasks:
        for lv, name, p, pre in _orig_prompts_for(t):
            uniq.setdefault(HP.pid(p), p)
    keys = list(uniq)
    q = embed([uniq[k] for k in keys], a.query_len)
    res = {}
    for i, k in enumerate(keys):
        ei = [int(x) for x in np.argsort(-(emb["example"] @ q[i]))[:a.n_example]]
        ki = [int(x) for x in np.argsort(-(emb["knowledge"] @ q[i]))[:a.n_knowledge]]
        chunks = [corp["example"][j] for j in ei] + [corp["knowledge"][j] for j in ki]
        res[k] = {"example": ei, "knowledge": ki, "new_example": [j >= a.n_original_example for j in ei],
                  "ref": "Reference information:\n" + "\n\n".join(chunks) + HP.SEP}
    json.dump(res, open(f"{a.out}/retrieval.json", "w"))
    frac = sum(sum(v["new_example"]) for v in res.values()) / max(1, a.n_example * len(res))
    print(f"retrieval: {len(res)} prompts; fraction of retrieved examples from the added KB: {frac:.2f}", flush=True)


def patch(a):
    R = json.load(open(f"{a.out}/retrieval.json"))

    def prompts_for(task):
        return [(lv, name, R[HP.pid(p)]["ref"] + p, pre) for lv, name, p, pre in _orig_prompts_for(task)]
    HP.prompts_for = prompts_for


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--kb", choices=list(KB), required=True)
    p.add_argument("--retrieve", action="store_true")
    p.add_argument("--generate", action="store_true")
    p.add_argument("--score", action="store_true")
    p.add_argument("--tasks", default="all")
    p.add_argument("--out", default=None)
    p.add_argument("--model_path", default=f"{HP.REPO}/models_paper/merged/codellama_round2")
    p.add_argument("--retriever", default=f"{HP.REPO}/retriever_combined" if os.path.exists(
        f"{HP.REPO}/retriever_combined") else f"{ROOT}/retriever_combined")
    p.add_argument("--n_example", type=int, default=2)
    p.add_argument("--n_knowledge", type=int, default=3)
    p.add_argument("--chunk_tokens", type=int, default=1536)
    p.add_argument("--doc_len", type=int, default=512)
    p.add_argument("--query_len", type=int, default=512)
    # identical to hier_probe defaults
    p.add_argument("--n", type=int, default=10)
    p.add_argument("--chunk", type=int, default=5)
    p.add_argument("--temperature", type=float, default=0.8)
    p.add_argument("--top_p", type=float, default=0.95)
    p.add_argument("--max_new_tokens", type=int, default=4096)
    p.add_argument("--seed", type=int, default=3000)
    p.add_argument("--dtype", default="bfloat16")
    p.add_argument("--workers", type=int, default=8)
    a = p.parse_args()
    a.out = a.out or f"{ROOT}/kb_expanded/hier_probe_rag_{a.kb}"
    a.n_original_example = len(load_corpus(KB["original"][0]))
    os.makedirs(a.out, exist_ok=True)
    tasks = HP.HT.TASKS if a.tasks == "all" else [HP.HT.BY_NAME[x] for x in a.tasks.split(",")]
    if a.retrieve and not os.path.exists(f"{a.out}/retrieval.json"):  # deterministic; skip on requeue
        retrieve(a, tasks)
    if a.generate or a.score:
        patch(a)
    if a.generate:
        HP.generate(a, tasks, a.out)
    if a.score:
        HP.score(a, tasks, a.out)


if __name__ == "__main__":
    main()
