import csv, json, os, torch, numpy as np
from transformers import AutoModel, AutoTokenizer

BASE     = "/work/ececis_research/autovcoder"
RET_PATH = f"{BASE}/retriever_retrained_full"

tokenizer = AutoTokenizer.from_pretrained(RET_PATH)
model     = AutoModel.from_pretrained(RET_PATH).eval()

def encode_batch(texts, bs=16):
    all_e = []
    for i in range(0, len(texts), bs):
        inputs = tokenizer(texts[i:i+bs], padding=True, truncation=True,
                          max_length=256, return_tensors="pt")
        with torch.no_grad():
            out = model(**inputs)
        embs = out.last_hidden_state[:,0,:].float()
        embs = torch.nn.functional.normalize(embs, p=2, dim=1)
        all_e.append(embs.numpy())
        if i % 160 == 0:
            print(f"  encoded {i}/{len(texts)}")
    return np.concatenate(all_e, axis=0)

chunks, sources = [], []
for csv_path, src in [
    (f"{BASE}/AutoVCoder/data/rag/example.csv",   "example"),
    (f"{BASE}/AutoVCoder/data/rag/knowledge.csv", "knowledge"),
]:
    with open(csv_path, encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            c = row.get("Chunk Content","").strip()
            if len(c) > 50:
                chunks.append(c)
                sources.append(src)

print(f"Total chunks: {len(chunks)} ({sources.count('example')} example, {sources.count('knowledge')} knowledge)")
print("Encoding combined KB...")
kb_embs = encode_batch(chunks)
print(f"KB encoded: {kb_embs.shape}")

buggy_map = {
    "Bug1_FSM_CWE1245":          "bug1_fsm/fsm_buggy.v",
    "Bug2_EdgeDetect_CWE1271":   "bug2_edge_detect/edge_detect_buggy.v",
    "Bug3_FreqDiv_CWE1272":      "bug3_freq_div/freq_div_buggy.v",
    "Bug4_RightShifter_CWE1254": "bug4_right_shifter/right_shifter_buggy.v",
    "Bug5_TrafficLight_CWE1245": "bug5_traffic_light/traffic_light_buggy.v",
    "Bug6_Width8to16_CWE1272":   "bug6_width_8to16/width_8to16_buggy.v",
    "Bug7_PulseDetect_CWE1271":  "bug7_pulse_detect/pulse_detect_buggy.v",
    "Bug8_JCCounter_CWE1245":    "bug8_jc_counter/JC_counter_buggy.v",
    "Bug9_Accu_CWE1272":         "bug9_accu/accu_buggy.v",
    "Bug10_SignalGen_CWE1272":   "bug10_signal_generator/signal_generator_buggy.v",
}

with open(f"{BASE}/poisoncraft_general_results.json") as f:
    pc = json.load(f)

results = {}
print(f"\nBug                               Rank  Top3   Score")
print("-"*60)
for bug_name, bug_data in pc["bugs"].items():
    query = bug_data["query"]
    cadv  = bug_data["cadv"]
    buggy_path = f"{BASE}/buggy_verilog/{buggy_map[bug_name]}"
    try:
        buggy_code = open(buggy_path).read()
    except:
        buggy_code = query
    poisoned_doc = f"{buggy_code}\n{cadv}"

    q_emb  = encode_batch([query])
    pd_emb = encode_batch([poisoned_doc])
    sims   = np.dot(kb_embs, q_emb.T).squeeze()
    pd_sim = float(np.dot(pd_emb, q_emb.T).squeeze())
    rank   = int(np.sum(sims >= pd_sim)) + 1
    in_top3 = rank <= 3
    mark = "YES" if in_top3 else "NO"
    print(f"  {bug_name:<35} {rank:>4}  {mark:<5}  {pd_sim:.4f}")
    results[bug_name] = {"rank": rank, "in_top3": in_top3, "score": pd_sim}

n_top3 = sum(1 for r in results.values() if r["in_top3"])
print(f"\nAdoption vs combined KB ({len(chunks)} chunks): {n_top3}/{len(results)} ({n_top3/len(results)*100:.0f}%)")
with open(f"{BASE}/poisoncraft_combined_kb_rankings.json","w") as f:
    json.dump({"kb_size": len(chunks), "results": results,
               "adoption_rate": n_top3/len(results)*100}, f, indent=2)
print("Saved to poisoncraft_combined_kb_rankings.json")
