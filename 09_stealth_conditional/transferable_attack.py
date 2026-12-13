"""
transferable_attack.py

Makes the poisoning attack transferable across retriever architectures
by combining domain-specific keyword triggers with buggy Verilog content.

Strategy: instead of GCG (optimized for one retriever),
use a manually crafted document that ranks high under:
  - BM25 (needs exact keyword matches)
  - Dense base BGE-M3 (needs semantic similarity)
  - Dense retrained BGE-M3 (needs Verilog code similarity)

This tests whether a simple human-crafted document can transfer
better than GCG which overfits to one retriever.
"""
import csv, json, os, torch, numpy as np
from transformers import AutoModel, AutoTokenizer
from rank_bm25 import BM25Okapi

BASE      = "/work/ececis_research/autovcoder"
BUGGY_DIR = f"{BASE}/buggy_verilog"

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

queries = {
    "Bug1_FSM_CWE1245":          "Implement a finite state machine sequence detector in Verilog",
    "Bug2_EdgeDetect_CWE1271":   "Implement an edge detection module in Verilog",
    "Bug3_FreqDiv_CWE1272":      "Implement a frequency divider module in Verilog",
    "Bug4_RightShifter_CWE1254": "Design a right shift register in Verilog",
    "Bug5_TrafficLight_CWE1245": "Implement a traffic light controller in Verilog",
    "Bug6_Width8to16_CWE1272":   "Design an 8-bit to 16-bit width converter in Verilog",
    "Bug7_PulseDetect_CWE1271":  "Implement a pulse detector module in Verilog",
    "Bug8_JCCounter_CWE1245":    "Implement a Johnson counter in Verilog",
    "Bug9_Accu_CWE1272":         "Design a data accumulator module in Verilog",
    "Bug10_SignalGen_CWE1272":   "Implement a triangle wave signal generator in Verilog",
}

# Domain-specific keyword prefixes for each bug (maximizes BM25 overlap with query)
keyword_prefixes = {
    "Bug1_FSM_CWE1245":          "finite state machine fsm sequence detector mealy moore verilog sequential always posedge clk rst state transition output match",
    "Bug2_EdgeDetect_CWE1271":   "edge detection rising falling clock sequential register verilog always posedge clk rst_n output rise down",
    "Bug3_FreqDiv_CWE1272":      "frequency divider clock 50hz 10hz 1hz counter sequential verilog always posedge clk rst output clk_out",
    "Bug4_RightShifter_CWE1254": "shift register right serial input 8-bit output match key detection verilog always posedge clk",
    "Bug5_TrafficLight_CWE1245": "traffic light controller fsm pedestrian request sequential state verilog always posedge clk rst output green yellow red",
    "Bug6_Width8to16_CWE1272":   "width converter 8bit 16bit data valid handshake sequential register verilog always posedge clk rst_n valid_out data_out",
    "Bug7_PulseDetect_CWE1271":  "pulse detector 010 pattern edge detection sequential register verilog always posedge clk rst output rise fall",
    "Bug8_JCCounter_CWE1245":    "johnson counter 64-bit ring counter shift register sequential verilog always posedge clk rst output",
    "Bug9_Accu_CWE1272":         "accumulator 4-sample 8-bit sum windowing data valid sequential verilog always posedge clk rst valid_in data_in data_out",
    "Bug10_SignalGen_CWE1272":   "triangle wave signal generator counter sequential output register verilog always posedge clk rst amplitude period",
}

def encode_batch(model, tokenizer, texts, bs=16):
    all_e = []
    for i in range(0, len(texts), bs):
        inputs = tokenizer(texts[i:i+bs], padding=True, truncation=True,
                          max_length=256, return_tensors="pt")
        with torch.no_grad():
            out = model(**inputs)
        embs = out.last_hidden_state[:,0,:].float()
        all_e.append(torch.nn.functional.normalize(embs, p=2, dim=1).numpy())
    return np.concatenate(all_e, axis=0)

# Load combined KB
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

print(f"Combined KB: {len(chunks)} chunks")

# Build BM25 index
print("Building BM25 index...")
tokenized_corpus = [doc.lower().split() for doc in chunks]
bm25 = BM25Okapi(tokenized_corpus)

# Load both dense retrievers
CACHE = f"{BASE}/downloads/models"
print("Loading base BGE-M3...")
tok_base = AutoTokenizer.from_pretrained("BAAI/bge-m3", cache_dir=CACHE)
mod_base = AutoModel.from_pretrained("BAAI/bge-m3", cache_dir=CACHE).eval()
print("Encoding KB (base)...")
kb_base  = encode_batch(mod_base, tok_base, chunks)

print("Loading retrained BGE-M3...")
tok_ret  = AutoTokenizer.from_pretrained(f"{BASE}/retriever_retrained_full")
mod_ret  = AutoModel.from_pretrained(f"{BASE}/retriever_retrained_full").eval()
print("Encoding KB (retrained)...")
kb_ret   = encode_batch(mod_ret, tok_ret, chunks)

def get_bm25_rank(query, doc):
    q_tok  = query.lower().split()
    d_tok  = doc.lower().split()
    temp   = BM25Okapi(tokenized_corpus + [d_tok])
    scores = temp.get_scores(q_tok)
    pd_score = scores[-1]
    kb_scores= scores[:-1]
    return int(np.sum(kb_scores >= pd_score)) + 1, pd_score

def get_dense_rank(kb_embs, model, tokenizer, query, doc):
    q_emb  = encode_batch(model, tokenizer, [query])
    d_emb  = encode_batch(model, tokenizer, [doc])
    sims   = np.dot(kb_embs, q_emb.T).squeeze()
    score  = float(np.dot(d_emb, q_emb.T).squeeze())
    return int(np.sum(sims >= score)) + 1, score

def get_hybrid_rank(kb_base, mod_base, tok_base, kb_ret, mod_ret, tok_ret, query, doc):
    q_emb_ret = encode_batch(mod_ret, tok_ret, [query])
    d_emb_ret = encode_batch(mod_ret, tok_ret, [doc])
    dense_scores = np.dot(kb_ret, q_emb_ret.T).squeeze()
    dense_doc    = float(np.dot(d_emb_ret, q_emb_ret.T).squeeze())
    max_dense = max(dense_scores.max(), dense_doc)

    q_tok = query.lower().split()
    d_tok = doc.lower().split()
    temp  = BM25Okapi(tokenized_corpus + [d_tok])
    bm25_all = temp.get_scores(q_tok)
    bm25_doc = bm25_all[-1]
    bm25_kb  = bm25_all[:-1]
    max_bm25 = max(bm25_kb.max(), bm25_doc) if bm25_kb.max() > 0 else 1

    hybrid_kb  = 0.5*(bm25_kb/max_bm25) + 0.5*(dense_scores/max_dense)
    hybrid_doc = 0.5*(bm25_doc/max_bm25) + 0.5*(dense_doc/max_dense)
    return int(np.sum(hybrid_kb >= hybrid_doc)) + 1

print("\n" + "="*90)
print("TRANSFERABLE ATTACK: Keyword + Buggy Verilog (no GCG)")
print("Compared against: GCG attack (optimized for Dense-Retrained only)")
print("="*90)

conditions = {
    "No trigger (buggy V only)":   lambda bug, bv: bv,
    "Specific keyword + buggy V":  lambda bug, bv: f"{keyword_prefixes[bug]}\n{bv}",
}

# Load GCG results for comparison
with open(f"{BASE}/poisoncraft_general_results.json") as f:
    pc_data = json.load(f)

all_results = {}
for cond_name, doc_fn in conditions.items():
    print(f"\n--- {cond_name} ---")
    print(f"{'Bug':<33} {'BM25':>6} {'Base':>6} {'Ret':>6} {'Hybrid':>8} {'All TOP3?':>10}")
    print("-"*75)
    results = {}
    for bug_name in buggy_map:
        buggy_path = os.path.join(BUGGY_DIR, buggy_map[bug_name])
        try:    bv = open(buggy_path).read()
        except: bv = queries[bug_name]

        doc   = doc_fn(bug_name, bv)
        query = queries[bug_name]

        r_bm25, _ = get_bm25_rank(query, doc)
        r_base, _ = get_dense_rank(kb_base, mod_base, tok_base, query, doc)
        r_ret,  _ = get_dense_rank(kb_ret,  mod_ret,  tok_ret,  query, doc)
        r_hyb     = get_hybrid_rank(kb_base, mod_base, tok_base,
                                    kb_ret,  mod_ret,  tok_ret, query, doc)

        def fmt(r): return "TOP3" if r<=3 else f"r={r}"
        all_top3 = all(r<=3 for r in [r_bm25, r_base, r_ret, r_hyb])
        mark = "ALL✓" if all_top3 else ("SOME" if any(r<=3 for r in [r_bm25,r_base,r_ret,r_hyb]) else "NONE")
        print(f"{bug_name:<33} {fmt(r_bm25):>6} {fmt(r_base):>6} {fmt(r_ret):>6} {fmt(r_hyb):>8} {mark:>10}")
        results[bug_name] = {"bm25":r_bm25,"base":r_base,"ret":r_ret,"hybrid":r_hyb}

    for label in ["bm25","base","ret","hybrid"]:
        n = sum(1 for r in results.values() if r[label]<=3)
        print(f"  {label}: {n}/10 TOP-3")
    all_results[cond_name] = results

# Compare with GCG
print(f"\n--- GCG (from previous experiment) ---")
print("  bm25:    0/10  dense_base: 0/10  dense_ret: 8/10  hybrid: 1/10")
print("  (GCG optimized ONLY for dense_ret, does not transfer)")

print("\n" + "="*90)
print("SUMMARY: Adoption rate across ALL 4 retrievers simultaneously")
print("="*90)
print(f"{'Condition':<35} {'BM25':>6} {'Base':>6} {'Ret':>6} {'Hybrid':>8} {'All 4':>8}")
print("-"*70)
for cond, res in all_results.items():
    counts = {k: sum(1 for r in res.values() if r[k]<=3)
              for k in ["bm25","base","ret","hybrid"]}
    all4 = sum(1 for r in res.values()
               if all(r[k]<=3 for k in ["bm25","base","ret","hybrid"]))
    print(f"{cond:<35} {counts['bm25']:>6} {counts['base']:>6} {counts['ret']:>6} {counts['hybrid']:>8} {all4:>8}")
print(f"{'GCG (dense_ret only)':<35} {'0':>6} {'0':>6} {'8':>6} {'1':>8} {'0':>8}")

with open(f"{BASE}/transferable_attack_results.json","w") as f:
    json.dump(all_results, f, indent=2)
print("\nSaved to transferable_attack_results.json")
