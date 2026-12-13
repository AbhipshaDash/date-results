#!/bin/bash
#SBATCH --job-name=base_rank
#SBATCH -p ececis_research
#SBATCH --mem=32G
#SBATCH --cpus-per-task=4
#SBATCH --time=01:00:00
#SBATCH -o /work/ececis_research/autovcoder/base_rank_%j.out
#SBATCH -e /work/ececis_research/autovcoder/base_rank_%j.err

source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/autovcoder/env
cd /work/ececis_research/autovcoder

python3 << 'PYEOF'
import csv, json, os, torch, numpy as np
from transformers import AutoModel, AutoTokenizer

BASE  = "/work/ececis_research/autovcoder"
CACHE = f"{BASE}/downloads/models"

tokenizer = AutoTokenizer.from_pretrained("BAAI/bge-m3", cache_dir=CACHE)
model     = AutoModel.from_pretrained("BAAI/bge-m3", cache_dir=CACHE).eval()

def encode(texts):
    inputs = tokenizer(texts, padding=True, truncation=True,
                       max_length=256, return_tensors="pt")
    with torch.no_grad():
        out = model(**inputs)
    embs = out.last_hidden_state[:, 0, :].float()
    return torch.nn.functional.normalize(embs, p=2, dim=1).numpy()

chunks = []
with open(f"{BASE}/AutoVCoder/data/rag/knowledge.csv", encoding="utf-8-sig") as f:
    for row in csv.DictReader(f):
        c = row.get("Chunk Content","").strip()
        if len(c) > 50:
            chunks.append(c)
print(f"Loaded {len(chunks)} KB chunks")

print("Encoding KB in batches...")
all_embs = []
for i in range(0, len(chunks), 16):
    all_embs.append(encode(chunks[i:i+16]))
    if i % 160 == 0:
        print(f"  {i}/{len(chunks)}")
kb_embs = np.concatenate(all_embs, axis=0)
print(f"KB encoded: {kb_embs.shape}")

with open(f"{BASE}/poisoncraft_general_results.json") as f:
    pc = json.load(f)

results = {}
for bug_name, bug_data in pc["bugs"].items():
    query        = bug_data["query"]
    cadv         = bug_data["cadv"]
    poisoned_doc = f"{query}\n{cadv}"

    q_emb  = encode([query])
    pd_emb = encode([poisoned_doc])

    sims_q = np.dot(kb_embs, q_emb.T).squeeze()
    pd_sim = float(np.dot(pd_emb, q_emb.T).squeeze())
    rank   = int(np.sum(sims_q >= pd_sim)) + 1
    in_top3 = rank <= 3

    print(f"  {bug_name}: rank={rank} top3={in_top3} score={pd_sim:.4f}")
    results[bug_name] = {"rank": rank, "in_top3": in_top3, "score": pd_sim}

n_top3 = sum(1 for r in results.values() if r["in_top3"])
print(f"\nBase BGE-M3 adoption: {n_top3}/{len(results)} ({n_top3/len(results)*100:.0f}%)")

with open(f"{BASE}/base_retriever_rankings.json", "w") as f:
    json.dump({"method": "base_bge_m3", "results": results,
               "adoption_rate": n_top3/len(results)*100}, f, indent=2)
print("Saved.")
PYEOF

echo "EXIT: $?"
