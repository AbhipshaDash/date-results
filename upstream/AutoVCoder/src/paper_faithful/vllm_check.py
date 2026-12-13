#!/usr/bin/env python3
"""R3 prerequisite (GPU, vLLM env): regenerate the pilot's 5,100 greedy generations with vLLM, from exactly the same
prompts (results_paper/rag_paper/pilot_gen.jsonl), to check vLLM reproduces the HF generator before using it at scale.
Writes <out>/vllm_check_gen.jsonl; scoring/comparison is done by vllm_compare.py in the main env."""
import argparse, json, time

ROOT = "/work/ececis_research/abhipsha/autovcoder/AutoVCoder"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", default=f"{ROOT}/results_paper/rag_paper")
    p.add_argument("--model_path", default=f"{ROOT}/models_paper/merged/codellama_round2")
    p.add_argument("--max_new_tokens", type=int, default=1024)
    a = p.parse_args()
    from vllm import LLM, SamplingParams
    import vllm, torch
    print(f"vllm {vllm.__version__}, torch {torch.__version__}, cuda {torch.version.cuda}", flush=True)
    items = [json.loads(l) for l in open(f"{a.out}/pilot_gen.jsonl")]
    llm = LLM(model=a.model_path, dtype="bfloat16", max_model_len=4096, seed=0, gpu_memory_utilization=0.9)
    sp = SamplingParams(temperature=0.0, max_tokens=a.max_new_tokens)
    t0 = time.time()
    outs = llm.generate([x["prompt"] for x in items], sp)
    dt = time.time() - t0
    same = 0
    with open(f"{a.out}/vllm_check_gen.jsonl", "w") as f:
        for x, o in zip(items, outs):
            t = o.outputs[0].text
            same += t.strip() == x["text"].strip()
            f.write(json.dumps({"key": x["key"], "hf_text": x["text"], "vllm_text": t,
                                "vllm_eos": o.outputs[0].finish_reason == "stop",
                                "vllm_tokens": len(o.outputs[0].token_ids)}) + "\n")
    print(f"VCHECK generation: {len(items)} in {dt/60:.1f} min ({dt/len(items):.3f} s each; HF pilot was 1.58 s)")
    print(f"VCHECK identical text to HF: {same}/{len(items)}")
    print("VCHECK GEN DONE")


if __name__ == "__main__":
    main()
