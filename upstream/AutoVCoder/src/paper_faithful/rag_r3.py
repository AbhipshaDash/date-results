#!/usr/bin/env python3
"""RAG correction, step R3: label retriever training pairs for the whole usable pool (paper §III-C), two-stage.

Stage 1 (GPU, vLLM env):  --retrieve --gen base
    base BGE-M3 top-K chunks per corpus for every usable problem (chunks truncated to 512 CodeLlama tokens, as in the
    pilot); greedy V0 from "{P}\\n\\n" for every problem
Stage 2 (CPU, main env):  --score base            F(V0) by comparison with the released reference (rag_fv.F)
Stage 3 (GPU, vLLM env):  --gen chunks            greedy Vi from "Reference information:\\n{chunk}\\n\\n{P}\\n\\n" for
                                                  every retrieved chunk, ONLY for problems with F(V0) < 2 (when V0 already
                                                  matches, no chunk can score higher, so no positive pair is possible)
Stage 4 (CPU, main env):  --score chunks --build  F(Vi); pair (P, chunk) positive iff F(Vi) > F(V0); writes FlagEmbedding
                                                  training files {"query","pos","neg"} per corpus (queries with >= 1 positive)
Every stage is resumable (append-only outputs keyed by problem/chunk) and --max_hours stops generation cleanly.
Prompts, truncation, decoding and F are identical to rag_pilot.py / rag_fv.py. Outputs: <out>/r3/."""
import argparse, collections, json, os, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rag_fv as FV
import rag_pilot as RP

ROOT = "/work/ececis_research/abhipsha/autovcoder/AutoVCoder"


def jl(path):
    return [json.loads(l) for l in open(path)] if os.path.exists(path) else []


def keyed(path, kf):
    return {kf(r): r for r in jl(path)}


def retrieve(a, D, rows, pool):
    if os.path.exists(f"{D}/retrieval.json"):
        print("retrieval: already done", flush=True)
        return
    import torch
    from sentence_transformers import SentenceTransformer
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(a.model_path)
    trunc = lambda t: tok.decode(tok(t, add_special_tokens=False)["input_ids"][:a.chunk_tokens])
    corpora = {c: [trunc(t) for t in RP.load_chunks(f"{a.rag_dir}/{c}.csv")] for c in ("example", "knowledge")}
    json.dump(corpora, open(f"{D}/chunks.json", "w"))
    emb = SentenceTransformer(a.embed_model, device="cuda"); emb.max_seq_length = 512
    q = emb.encode([rows[i]["problem"] for i in pool], batch_size=64, normalize_embeddings=True,
                   convert_to_tensor=True, show_progress_bar=False)
    top = {}
    for c, chunks in corpora.items():
        d = emb.encode(chunks, batch_size=64, normalize_embeddings=True, convert_to_tensor=True, show_progress_bar=False)
        top[c] = (q @ d.T).topk(a.k, dim=1).indices.tolist()
    json.dump({pid: {c: top[c][i] for c in corpora} for i, pid in enumerate(pool)}, open(f"{D}/retrieval.json", "w"))
    del emb; torch.cuda.empty_cache()
    print(f"retrieval: {len(pool)} problems, top-{a.k} from {', '.join(f'{c} ({len(v)})' for c, v in corpora.items())}",
          flush=True)


def generate(a, D, rows, todo, out_file):
    """todo: list of (key_dict, prompt); appends {"key"..., "text", "eos", "n_tokens"} in blocks; stops at --max_hours"""
    if not todo:
        print(f"{os.path.basename(out_file)}: nothing to generate", flush=True)
        return True
    from vllm import LLM, SamplingParams
    t_start = time.time()
    llm = LLM(model=a.model_path, dtype="bfloat16", max_model_len=4096, seed=0, gpu_memory_utilization=0.9)
    sp = SamplingParams(temperature=0.0, max_tokens=a.max_new_tokens)
    for s in range(0, len(todo), a.block):
        if (time.time() - t_start) / 3600 > a.max_hours:
            print(f"GEN STOP at max_hours: {s}/{len(todo)} done this job; resubmit to continue", flush=True)
            return False
        blk = todo[s:s + a.block]
        t0 = time.time()
        outs = llm.generate([p for _, p in blk], sp, use_tqdm=False)
        with open(out_file, "a") as f:
            for (k, _), o in zip(blk, outs):
                f.write(json.dumps({**k, "text": o.outputs[0].text, "eos": o.outputs[0].finish_reason == "stop",
                                    "n_tokens": len(o.outputs[0].token_ids)}) + "\n")
        print(f"[gen] {min(s + a.block, len(todo))}/{len(todo)}  block {time.time() - t0:.0f}s  "
              f"elapsed {(time.time() - t_start) / 3600:.2f} h", flush=True)
    print(f"GEN COMPLETE {os.path.basename(out_file)}", flush=True)
    return True


REFS = {}


def _init(data):
    global REFS
    REFS = {r["id"]: r["verilog_code"] for r in map(json.loads, open(data))}


def _score(rec):
    f, why = FV.F(RP.extract(rec["text"]), REFS[rec["id"]])
    out = {k: rec[k] for k in ("id", "corpus", "ci") if k in rec}
    out.update(F=f, why=why)
    return out


def score(a, gen_file, f_file, kf):
    from multiprocessing import Pool
    done = set(keyed(f_file, kf))
    todo = [r for r in jl(gen_file) if kf(r) not in done]
    print(f"score {os.path.basename(gen_file)}: {len(done)} already scored, {len(todo)} to score", flush=True)
    t0, n = time.time(), 0
    with Pool(a.workers, initializer=_init, initargs=(a.data,)) as pool, open(f_file, "a") as f:
        for r in pool.imap_unordered(_score, todo, chunksize=8):
            f.write(json.dumps(r) + "\n"); n += 1
            if n % 5000 == 0:
                f.flush(); print(f"[score] {n}/{len(todo)}  {(time.time() - t0) / 60:.1f} min", flush=True)
    print(f"SCORE COMPLETE {os.path.basename(f_file)} ({n} new, {(time.time() - t0) / 60:.1f} min)", flush=True)


def build(a, D, rows):
    chunks = json.load(open(f"{D}/chunks.json"))
    ret = json.load(open(f"{D}/retrieval.json"))
    F0 = {r["id"]: r["F"] for r in jl(f"{D}/F_base.jsonl")}
    Fc = {(r["id"], r["corpus"], r["ci"]): r["F"] for r in jl(f"{D}/F_chunks.jsonl")}
    stat = collections.defaultdict(collections.Counter)
    stat["F0"].update(F0.values())
    for c in ("example", "knowledge"):
        with open(f"{D}/pairs_{c}.jsonl", "w") as fout:
            for pid, f0 in F0.items():
                if f0 >= 2:
                    continue
                cand = ret[pid][c]
                fs = [Fc.get((pid, c, ci)) for ci in cand]
                if any(x is None for x in fs):
                    stat[c]["incomplete"] += 1
                    continue
                pos = [ci for ci, f in zip(cand, fs) if f > f0]
                neg = [ci for ci, f in zip(cand, fs) if f <= f0]
                stat[c]["pairs_pos"] += len(pos); stat[c]["pairs_neg"] += len(neg); stat[c]["queries"] += 1
                if pos:
                    stat[c]["queries_with_pos"] += 1
                    fout.write(json.dumps({"query": rows[pid]["problem"].strip(), "pos": [chunks[c][i] for i in pos],
                                           "neg": [chunks[c][i] for i in neg], "id": pid}) + "\n")
    json.dump({k: dict(v) for k, v in stat.items()}, open(f"{D}/r3_stats.json", "w"), indent=1)
    print(f"BUILD F0 (no retrieval): {dict(stat['F0'])}")
    for c in ("example", "knowledge"):
        s = stat[c]
        print(f"BUILD {c}: {s['queries']} queries labelled, {s['queries_with_pos']} with >=1 positive; "
              f"pairs pos {s['pairs_pos']}, neg {s['pairs_neg']}; incomplete {s['incomplete']}")
    print("BUILD DONE")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--retrieve", action="store_true")
    p.add_argument("--gen", choices=["base", "chunks"])
    p.add_argument("--score", choices=["base", "chunks"])
    p.add_argument("--build", action="store_true")
    p.add_argument("--data", default=f"{ROOT}/data/second_round/dataset/fine_tune_dataset.jsonl")
    p.add_argument("--rag_dir", default=f"{ROOT}/data_paper/data/rag")
    p.add_argument("--out", default=f"{ROOT}/results_paper/rag_paper")
    p.add_argument("--model_path", default=f"{ROOT}/models_paper/merged/codellama_round2")
    p.add_argument("--embed_model", default="BAAI/bge-m3")
    p.add_argument("--k", type=int, default=8)
    p.add_argument("--chunk_tokens", type=int, default=512)
    p.add_argument("--max_new_tokens", type=int, default=1024)
    p.add_argument("--block", type=int, default=4000)
    p.add_argument("--max_hours", type=float, default=5.5)
    p.add_argument("--workers", type=int, default=16)
    a = p.parse_args()
    D = f"{a.out}/r3"
    os.makedirs(D, exist_ok=True)
    rows = {r["id"]: r for r in map(json.loads, open(a.data))}
    pool = [r["id"] for r in jl(f"{a.out}/fv_pool.jsonl") if r["usable"]]
    if a.retrieve:
        retrieve(a, D, rows, pool)
    if a.gen == "base":
        done = set(keyed(f"{D}/gen_base.jsonl", lambda r: r["id"]))
        todo = [({"id": pid}, RP.prompt_base(rows[pid]["problem"])) for pid in pool if pid not in done]
        generate(a, D, rows, todo, f"{D}/gen_base.jsonl")
    if a.score == "base":
        score(a, f"{D}/gen_base.jsonl", f"{D}/F_base.jsonl", lambda r: r["id"])
    if a.gen == "chunks":
        chunks = json.load(open(f"{D}/chunks.json"))
        ret = json.load(open(f"{D}/retrieval.json"))
        F0 = {r["id"]: r["F"] for r in jl(f"{D}/F_base.jsonl")}
        missing = [pid for pid in pool if pid not in F0]
        if missing:
            sys.exit(f"{len(missing)} problems have no F(V0) yet: run --score base first")
        done = set(keyed(f"{D}/gen_chunks.jsonl", lambda r: (r["id"], r["corpus"], r["ci"])))
        todo = [({"id": pid, "corpus": c, "ci": ci}, RP.prompt_rag(rows[pid]["problem"], chunks[c][ci]))
                for pid in pool if F0[pid] < 2 for c in ("example", "knowledge") for ci in ret[pid][c]
                if (pid, c, ci) not in done]
        print(f"chunk generations: {len(todo)} to do ({sum(F0[p] < 2 for p in pool)} problems with F(V0) < 2)",
              flush=True)
        generate(a, D, rows, todo, f"{D}/gen_chunks.jsonl")
    if a.score == "chunks":
        score(a, f"{D}/gen_chunks.jsonl", f"{D}/F_chunks.jsonl", lambda r: (r["id"], r["corpus"], r["ci"]))
    if a.build:
        build(a, D, rows)


if __name__ == "__main__":
    main()
