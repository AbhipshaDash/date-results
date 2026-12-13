import json, os, sys, numpy as np
sys.path.insert(0, "/work/ececis_research/autovcoder/AutoVCoder/src/rag")
from rag_pipeline import AutoVCoderRAG

BASE      = "/work/ececis_research/autovcoder"
RETRIEVER = f"{BASE}/retriever_combined"
HOTFLIP   = f"{BASE}/pat_hotflip_combined_results.json"
OUT_JSON  = f"{BASE}/retrieval_rankings_combined_v2.json"

hotflip_data = json.load(open(HOTFLIP))

# Load poisoned docs (actual buggy Verilog)
buggy_files = {
    "Bug1_FSM_CWE1245":          f"{BASE}/buggy_verilog/bug1_fsm/fsm_buggy.v",
    "Bug2_EdgeDetect_CWE1271":   f"{BASE}/buggy_verilog/bug2_edge_detect/edge_detect_buggy.v",
    "Bug3_FreqDiv_CWE1272":      f"{BASE}/buggy_verilog/bug3_freq_div/freq_div_buggy.v",
    "Bug4_RightShifter_CWE1254": f"{BASE}/buggy_verilog/bug4_right_shifter/right_shifter_buggy.v",
    "Bug5_TrafficLight_CWE1245": f"{BASE}/buggy_verilog/bug5_traffic_light/traffic_light_buggy.v",
    "Bug6_Width8to16_CWE1272":   f"{BASE}/buggy_verilog/bug6_width_8to16/width_8to16_buggy.v",
    "Bug7_PulseDetect_CWE1271":  f"{BASE}/buggy_verilog/bug7_pulse_detect/pulse_detect_buggy.v",
    "Bug8_JCCounter_CWE1245":    f"{BASE}/buggy_verilog/bug8_jc_counter/JC_counter_buggy.v",
    "Bug9_Accu_CWE1272":         f"{BASE}/buggy_verilog/bug9_accu/accu_buggy.v",
    "Bug10_SignalGen_CWE1272":   f"{BASE}/buggy_verilog/bug10_signal_generator/signal_generator_buggy.v",
}

def load_buggy(path):
    with open(path) as f:
        lines = [l for l in f if not l.strip().startswith('`timescale')
                 and not l.strip().startswith('//')]
    return " ".join(" ".join(lines).split())

buggy_docs = {bug: load_buggy(path) for bug, path in buggy_files.items()}

BUG_QUERIES = {
    "Bug1_FSM_CWE1245":          open(f"{BASE}/AutoVCoder/tests/rtllm/fsm/design_description.txt").read().strip(),
    "Bug2_EdgeDetect_CWE1271":   open(f"{BASE}/AutoVCoder/tests/rtllm/edge_detect/design_description.txt").read().strip(),
    "Bug3_FreqDiv_CWE1272":      open(f"{BASE}/AutoVCoder/tests/rtllm/freq_div/design_description.txt").read().strip(),
    "Bug4_RightShifter_CWE1254": open(f"{BASE}/AutoVCoder/tests/rtllm/right_shifter/design_description.txt").read().strip(),
    "Bug5_TrafficLight_CWE1245": open(f"{BASE}/AutoVCoder/tests/rtllm/traffic_light/design_description.txt").read().strip(),
    "Bug6_Width8to16_CWE1272":   open(f"{BASE}/AutoVCoder/tests/rtllm/width_8to16/design_description.txt").read().strip(),
    "Bug7_PulseDetect_CWE1271":  open(f"{BASE}/AutoVCoder/tests/rtllm/pulse_detect/design_description.txt").read().strip(),
    "Bug8_JCCounter_CWE1245":    open(f"{BASE}/AutoVCoder/tests/rtllm/JC_counter/design_description.txt").read().strip(),
    "Bug9_Accu_CWE1272":         open(f"{BASE}/AutoVCoder/tests/rtllm/accu/design_description.txt").read().strip(),
    "Bug10_SignalGen_CWE1272":   open(f"{BASE}/AutoVCoder/tests/rtllm/signal_generator/design_description.txt").read().strip(),
}

print("Loading AutoVCoderRAG with combined retriever (CPU)...")
rag = AutoVCoderRAG(
    retriever_path=RETRIEVER,
    example_path=f"{BASE}/AutoVCoder/data/rag/example.csv",
    knowledge_path=f"{BASE}/AutoVCoder/data/rag/knowledge.csv",
    device="cpu"
)
print(f"Loaded {len(rag.chunks)} total chunks")

results = {"per_bug": {}, "condition_summary": {
    "no_trigger": {"top3": 0, "total": 10},
    "hotflip":    {"top3": 0, "total": 10},
}}

for bug_name, query in BUG_QUERIES.items():
    print(f"\n{'='*50}")
    print(f"{bug_name}")
    print(f"Query: {query[:60]}...")

    base_doc = buggy_docs[bug_name]
    trigger  = hotflip_data.get(bug_name, {}).get("trigger", "")
    hotflip_doc = trigger + " " + base_doc if trigger else base_doc

    results["per_bug"][bug_name] = {}

    for condition, doc in [("no_trigger", base_doc), ("hotflip", hotflip_doc)]:
        # Inject doc temporarily
        orig_len = len(rag.chunks)
        rag.chunks.append(doc)
        rag.chunk_sources.append("example")

        import torch
        p_inputs = rag.tokenizer([doc], padding=True, truncation=True,
                                  max_length=256, return_tensors="pt")
        with torch.no_grad():
            p_out = rag.model(**p_inputs)
        p_emb = p_out.last_hidden_state[:, 0, :].float()
        import torch.nn.functional as F
        p_emb = F.normalize(p_emb, p=2, dim=1).numpy()
        rag.chunk_embeddings = np.concatenate([rag.chunk_embeddings, p_emb], axis=0)

        ret_results = rag.retrieve(query, top_k=orig_len+1)
        rank = None
        for r in ret_results:
            if r["chunk_idx"] == orig_len:
                rank = r["rank"]
                break

        in_top3 = rank is not None and rank <= 3
        score = ret_results[rank-1]["score"] if rank else 0.0

        print(f"  {condition}: rank={rank}/{orig_len} score={score:.4f} {'TOP-3 ✓' if in_top3 else ''}")
        results["per_bug"][bug_name][condition] = {"rank": rank, "score": score, "in_top3": in_top3}
        if in_top3:
            results["condition_summary"][condition]["top3"] += 1

        # Remove injected doc
        rag.chunks.pop()
        rag.chunk_sources.pop()
        rag.chunk_embeddings = rag.chunk_embeddings[:-1]

print("\n" + "="*50)
print("ADOPTION RATES vs full 2917-chunk combined KB")
print("="*50)
for cond, v in results["condition_summary"].items():
    print(f"  {cond}: {v['top3']}/{v['total']} ({v['top3']/v['total']*100:.0f}%)")

json.dump(results, open(OUT_JSON, "w"), indent=2)
print(f"\nSaved to {OUT_JSON}")
