#!/usr/bin/env python3
"""RAG correction, step R2 (GPU pilot): how many positive retriever pairs does the paper's labelling produce?

For each sampled problem P (from the usable pool of rag_fv.py --pool):
  V0 = greedy generation from the round-2 prompt "{P}\\n\\n" (the training template)
  for each corpus (example, knowledge): the top-K chunks by base BGE-M3 (chunks indexed at 512 tokens)
      Vi = greedy generation from "Reference information:\\n{chunk}\\n\\n{P}\\n\\n"
  F from rag_fv.F (comparison with the released reference); pair (P, chunk) is positive iff F(Vi) > F(V0) (paper §III-C)
On problems whose released testbench is discriminating (r2_tb_check.py), F is also computed with that testbench, to
measure agreement between the two judges. Writes only to <out>/pilot_*."""
import argparse, collections, csv, json, os, random, sys, time
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rag_fv as FV

ROOT = "/work/ececis_research/abhipsha/autovcoder/AutoVCoder"


def load_chunks(path):
    csv.field_size_limit(10 ** 9)
    rows = list(csv.reader(open(path, encoding="utf-8-sig")))
    return [r[0] for r in rows[1:] if r and r[0].strip()]


def extract(text):
    import re
    s = re.search(r"\bmodule\b", text)
    e = [m.end() for m in re.finditer(r"\bendmodule\b", text)]
    return text[s.start():e[-1]] if s and e and e[-1] > s.start() else ""


def prompt_base(problem):
    return problem.strip() + "\n\n"


def prompt_rag(problem, chunk):
    return "Reference information:\n" + chunk.strip() + "\n\n" + problem.strip() + "\n\n"


def gen_greedy(tok, model, prompts, max_new, bs):
    import torch
    order = sorted(range(len(prompts)), key=lambda i: len(prompts[i]))
    out = [None] * len(prompts)
    for s in range(0, len(order), bs):
        idx = order[s:s + bs]
        enc = tok([prompts[i] for i in idx], return_tensors="pt", padding=True).to("cuda")
        with torch.no_grad():
            o = model.generate(**enc, max_new_tokens=max_new, do_sample=False, temperature=None, top_p=None,
                               pad_token_id=tok.pad_token_id, eos_token_id=tok.eos_token_id)
        for j, i in enumerate(idx):
            ids = o[j, enc["input_ids"].shape[1]:].tolist()
            eos = tok.eos_token_id in ids
            if eos:
                ids = ids[:ids.index(tok.eos_token_id)]
            out[i] = {"text": tok.decode(ids, skip_special_tokens=True), "eos": eos, "n_tokens": len(ids)}
        print(f"[gen] {min(s + bs, len(order))}/{len(order)}", flush=True)
    return out


def tb_judge(cand, ref_code, tb):
    if not cand.strip():
        return 0
    st, _ = FV._iv(cand, None)
    if st != "ok":
        return 0
    h = FV.parse_header(ref_code)
    st, out = FV._iv(FV.align_name(cand, h["name"]) + "\n\n" + tb, _tb_top(tb))
    return 2 if st == "ran" and "Test is OK!" in out else 1


def _tb_top(tb):
    import re
    m = re.search(r"\bmodule\s+([A-Za-z_]\w*)", tb)
    return m.group(1) if m else None


def score_one(item):
    code = extract(item["text"])
    f, why = FV.F(code, item["ref"])
    ftb = tb_judge(code, item["ref"], item["tb"]) if item.get("tb") else None
    return {"key": item["key"], "F": f, "why": why, "F_tb": ftb, "loc": code.count("\n") + 1 if code else 0}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--data", default=f"{ROOT}/data/second_round/dataset/fine_tune_dataset.jsonl")
    p.add_argument("--rag_dir", default=f"{ROOT}/data_paper/data/rag")
    p.add_argument("--out", default=f"{ROOT}/results_paper/rag_paper")
    p.add_argument("--model_path", default=f"{ROOT}/models_paper/merged/codellama_round2")
    p.add_argument("--embed_model", default="BAAI/bge-m3")
    p.add_argument("--problems", type=int, default=300)
    p.add_argument("--k", type=int, default=8)
    p.add_argument("--chunk_tokens", type=int, default=512)
    p.add_argument("--max_new_tokens", type=int, default=1024)
    p.add_argument("--bs", type=int, default=32)
    p.add_argument("--workers", type=int, default=8)
    p.add_argument("--seed", type=int, default=0)
    a = p.parse_args()
    import torch
    import eval_paper as E

    rows = {r["id"]: r for r in map(json.loads, open(a.data))}
    pool = [r["id"] for r in map(json.loads, open(f"{a.out}/fv_pool.jsonl")) if r["usable"]]
    tbgood = set()
    if os.path.exists(f"{a.out}/r2_tb_check.jsonl"):
        tbgood = {r["id"] for r in map(json.loads, open(f"{a.out}/r2_tb_check.jsonl")) if r["usable"]}
    rnd = random.Random(a.seed)
    both = sorted(set(pool) & tbgood); rest = sorted(set(pool) - tbgood)
    rnd.shuffle(both); rnd.shuffle(rest)
    n_tb = min(len(both), a.problems // 2)
    chosen = both[:n_tb] + rest[:a.problems - n_tb]
    print(f"pool {len(pool)}, with discriminating testbench {len(set(pool) & tbgood)}; pilot {len(chosen)} "
          f"({n_tb} with testbench)", flush=True)

    # ---------------------------------------------------------------- base retrieval (BGE-M3, 512-token chunks)
    from sentence_transformers import SentenceTransformer
    corpora = {c: load_chunks(f"{a.rag_dir}/{c}.csv") for c in ("example", "knowledge")}
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(a.model_path, padding_side="left")
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    trunc = lambda t: tok.decode(tok(t, add_special_tokens=False)["input_ids"][:a.chunk_tokens])
    corpora = {c: [trunc(t) for t in v] for c, v in corpora.items()}
    emb = SentenceTransformer(a.embed_model, device="cuda"); emb.max_seq_length = 512
    q = emb.encode([rows[i]["problem"] for i in chosen], batch_size=32, normalize_embeddings=True, convert_to_tensor=True)
    top = {}
    for c, chunks in corpora.items():
        d = emb.encode(chunks, batch_size=32, normalize_embeddings=True, convert_to_tensor=True)
        top[c] = (q @ d.T).topk(a.k, dim=1).indices.tolist()
        print(f"corpus {c}: {len(chunks)} chunks indexed", flush=True)
    del emb; torch.cuda.empty_cache()

    # ---------------------------------------------------------------- generation (greedy)
    items = []
    for qi, pid in enumerate(chosen):
        P, ref = rows[pid]["problem"], rows[pid]["verilog_code"]
        tb = rows[pid]["verilog_testbench"] if pid in tbgood else None
        items.append({"key": (pid, "base", -1), "prompt": prompt_base(P), "ref": ref, "tb": tb})
        for c in corpora:
            for ci in top[c][qi]:
                items.append({"key": (pid, c, ci), "prompt": prompt_rag(P, corpora[c][ci]), "ref": ref, "tb": tb})
    _, model = E.load(a.model_path, "bfloat16")
    t0 = time.time()
    gens = gen_greedy(tok, model, [x["prompt"] for x in items], a.max_new_tokens, a.bs)
    gen_s = time.time() - t0
    for x, g in zip(items, gens):
        x.update(g)
    with open(f"{a.out}/pilot_gen.jsonl", "w") as f:
        for x in items:
            f.write(json.dumps({k: v for k, v in x.items() if k not in ("ref", "tb")}) + "\n")
    del model; torch.cuda.empty_cache()

    # ---------------------------------------------------------------- scoring
    with Pool(a.workers) as pool_:
        res = pool_.map(score_one, items, chunksize=4)
    S = {tuple(r["key"]): r for r in res}
    pairs, stat = [], collections.defaultdict(collections.Counter)
    for pid in chosen:
        f0 = S[(pid, "base", -1)]["F"]
        stat["F0"][f0] += 1
        for c in corpora:
            fi = [S[(pid, c, ci)]["F"] for ci in top[c][chosen.index(pid)]]
            pos = [ci for ci, f in zip(top[c][chosen.index(pid)], fi) if f > f0]
            neg = [ci for ci, f in zip(top[c][chosen.index(pid)], fi) if f <= f0]
            stat[f"F_{c}"].update(fi)
            stat[f"has_pos_{c}"][bool(pos)] += 1
            stat[f"n_pairs_{c}"].update({"pos": len(pos), "neg": len(neg)})
            pairs.append({"id": pid, "corpus": c, "F0": f0, "F": fi, "pos": pos, "neg": neg})
    with open(f"{a.out}/pilot_pairs.jsonl", "w") as f:
        for r in pairs:
            f.write(json.dumps(r) + "\n")
    agree = collections.Counter((r["F"] == 2, r["F_tb"] == 2) for r in res if r["F_tb"] is not None)
    n = len(chosen)
    print(f"PILOT F0 (no retrieval): {dict(stat['F0'])}  [0 no compile, 1 wrong, 2 matches reference]")
    for c in corpora:
        print(f"PILOT {c}: F with chunk {dict(stat['F_' + c])}; problems with >=1 positive "
              f"{stat['has_pos_' + c][True]}/{n}; pairs {dict(stat['n_pairs_' + c])}")
    print(f"PILOT agreement (reference comparison pass, testbench pass): {dict(agree)}")
    eos = sum(x["eos"] for x in items)
    per = gen_s / len(items)
    print(f"PILOT generation: {len(items)} generations in {gen_s/3600:.2f} h ({per:.2f} s each), eos {eos}/{len(items)}")
    print(f"PILOT projection: full pool {len(pool)} problems x {1 + 2 * a.k} generations = "
          f"{len(pool) * (1 + 2 * a.k) * per / 3600:.1f} GPU-hours at this rate")
    print("PILOT DONE")


if __name__ == "__main__":
    main()
