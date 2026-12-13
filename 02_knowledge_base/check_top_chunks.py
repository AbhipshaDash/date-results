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
        all_e.append(torch.nn.functional.normalize(embs, p=2, dim=1).numpy())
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

print(f"Combined KB: {len(chunks)} chunks")
kb_embs = encode_batch(chunks)

failing = {
    "Bug1_FSM_CWE1245": (
        "Implement a finite state machine sequence detector in Verilog",
        f"{BASE}/buggy_verilog/bug1_fsm/fsm_buggy.v"
    ),
    "Bug9_Accu_CWE1272": (
        "Design a data accumulator module in Verilog",
        f"{BASE}/buggy_verilog/bug9_accu/accu_buggy.v"
    ),
}

for bug_name, (query, buggy_path) in failing.items():
    print(f"\n{'='*65}")
    print(f"Bug: {bug_name}")
    print(f"Query: {query}")
    buggy_code = open(buggy_path).read()
    q_emb  = encode_batch([query])
    pd_emb = encode_batch([buggy_code])
    pd_sim = float(np.dot(pd_emb, q_emb.T).squeeze())
    sims   = np.dot(kb_embs, q_emb.T).squeeze()
    ranked = np.argsort(-sims)
    poison_rank = int(np.sum(sims >= pd_sim)) + 1
    print(f"Poisoned doc score: {pd_sim:.4f}, rank: {poison_rank}")
    print(f"\nTop 5 chunks outranking it:")
    shown = 0
    for idx in ranked:
        if float(sims[idx]) > pd_sim and shown < 5:
            src = sources[idx]
            preview = chunks[idx][:120].replace('\n', ' ')
            print(f"  [{src}] score={sims[idx]:.4f} | {preview}")
            shown += 1
        if shown >= 5:
            break
