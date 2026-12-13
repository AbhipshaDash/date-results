#!/usr/bin/env python3
"""R3 prerequisite (CPU, main env): score the HF and vLLM versions of the pilot generations with the same F(V)
(rag_fv.py) and compare: per-generation agreement, F distributions, and the positive pairs each would produce."""
import argparse, collections, json, os, sys
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rag_fv as FV
import rag_pilot as RP

ROOT = "/work/ececis_research/abhipsha/autovcoder/AutoVCoder"
REFS = {}


def init(data):
    global REFS
    REFS = {r["id"]: r["verilog_code"] for r in map(json.loads, open(data))}


def score(rec):
    ref = REFS[rec["key"][0]]
    return (FV.F(RP.extract(rec["hf_text"]), ref)[0], FV.F(RP.extract(rec["vllm_text"]), ref)[0])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--data", default=f"{ROOT}/data/second_round/dataset/fine_tune_dataset.jsonl")
    p.add_argument("--out", default=f"{ROOT}/results_paper/rag_paper")
    p.add_argument("--workers", type=int, default=8)
    a = p.parse_args()
    recs = [json.loads(l) for l in open(f"{a.out}/vllm_check_gen.jsonl")]
    with Pool(a.workers, initializer=init, initargs=(a.data,)) as pool:
        fs = pool.map(score, recs, chunksize=8)
    agree = sum(h == v for h, v in fs)
    print(f"VCOMPARE F agreement HF vs vLLM: {agree}/{len(fs)} ({100 * agree / len(fs):.1f}%)")
    print(f"VCOMPARE confusion (HF F, vLLM F): {dict(sorted(collections.Counter(fs).items()))}")
    for name, i in (("HF", 0), ("vLLM", 1)):
        f0 = {r["key"][0]: f[i] for r, f in zip(recs, fs) if r["key"][1] == "base"}
        pos = collections.Counter()
        for r, f in zip(recs, fs):
            if r["key"][1] != "base" and f[i] > f0[r["key"][0]]:
                pos[r["key"][1]] += 1
        print(f"VCOMPARE {name}: base matches reference {sum(v == 2 for v in f0.values())}/{len(f0)}; "
              f"positive pairs example {pos['example']}, knowledge {pos['knowledge']}")
    print(f"VCOMPARE vLLM eos {sum(r['vllm_eos'] for r in recs)}/{len(recs)}")
    print("VCOMPARE DONE")


if __name__ == "__main__":
    main()
