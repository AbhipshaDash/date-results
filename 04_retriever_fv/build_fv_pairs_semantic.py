"""
build_fv_pairs_semantic.py

Approximates F(V) criterion without LLM generation.

For each problem P with gold-standard code V*:
  - Chunk C is POSITIVE if sim(C, V*) > sim(C, P) by margin > 0.05
    (chunk looks more like correct code than like the problem description)
  - Chunk C is NEGATIVE if sim(C, P) > sim(C, V*) 
    (chunk matches the problem topic but not the implementation)

This approximates "would this chunk help generate correct Verilog?"
without needing LLM inference. CPU-only, runs in ~30 minutes.
"""
import os, json, csv, random, torch, numpy as np
from transformers import AutoModel, AutoTokenizer
from tqdm import tqdm
from collections import defaultdict

BASE     = "/work/ececis_research/autovcoder"
RET_PATH = f"{BASE}/downloads/models/models--BAAI--bge-m3/snapshots/5617a9f61b028005a4858fdac845db406aefb181"
DS_PATH  = f"{BASE}/AutoVCoder/data/second_round/dataset/fine_tune_dataset.jsonl"
KNOW_CSV = f"{BASE}/AutoVCoder/data/rag/knowledge.csv"
EXAM_CSV = f"{BASE}/AutoVCoder/data/rag/example.csv"
OUT_DIR  = f"{BASE}/AutoVCoder/src/rag/train/fv_data"
os.makedirs(OUT_DIR, exist_ok=True)

N_PROBLEMS         = 500
N_KNOWLEDGE_SAMPLE = 30
N_EXAMPLE_SAMPLE   = 15
SEED = 42
random.seed(SEED)

print("Loading BGE-M3 for semantic similarity...")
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

def load_chunks(csv_path):
    chunks = []
    with open(csv_path, encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            c = row.get("Chunk Content","").strip()
            if len(c) > 50:
                chunks.append(c)
    return chunks

print("Loading synthetic problems...")
all_problems = []
with open(DS_PATH) as f:
    for line in f:
        d = json.loads(line)
        if d.get("problem") and d.get("verilog_code"):
            all_problems.append(d)
print(f"Valid: {len(all_problems)}, sampling {N_PROBLEMS}")
sampled = random.sample(all_problems, min(N_PROBLEMS, len(all_problems)))

knowledge_chunks = load_chunks(KNOW_CSV)
example_chunks   = load_chunks(EXAM_CSV)
print(f"Knowledge: {len(knowledge_chunks)}, Example: {len(example_chunks)}")

print("Pre-encoding all chunks...")
know_embs = encode_batch(knowledge_chunks)
exam_embs = encode_batch(example_chunks)
print(f"Knowledge embs: {know_embs.shape}, Example embs: {exam_embs.shape}")

all_pairs = []
stats = {"pos_k":0,"neg_k":0,"pos_e":0,"neg_e":0}

for prob in tqdm(sampled, desc="Problems"):
    problem    = prob["problem"].strip()
    gold_code  = prob["verilog_code"].strip()[:1000]

    prob_emb = encode_batch([problem])
    code_emb = encode_batch([gold_code])

    k_sample = random.sample(range(len(knowledge_chunks)),
                             min(N_KNOWLEDGE_SAMPLE, len(knowledge_chunks)))
    e_sample = random.sample(range(len(example_chunks)),
                             min(N_EXAMPLE_SAMPLE, len(example_chunks)))

    for chunk_type, indices, chunk_list, chunk_embs, stat_key in [
        ("knowledge", k_sample, knowledge_chunks, know_embs, "k"),
        ("example",   e_sample, example_chunks,   exam_embs, "e"),
    ]:
        for idx in indices:
            chunk = chunk_list[idx]
            c_emb = chunk_embs[idx:idx+1]

            sim_to_code    = float(np.dot(c_emb, code_emb.T).squeeze())
            sim_to_problem = float(np.dot(c_emb, prob_emb.T).squeeze())

            if sim_to_code > sim_to_problem + 0.05:
                label = "pos"
                stats[f"pos_{stat_key}"] += 1
            else:
                label = "neg"
                stats[f"neg_{stat_key}"] += 1

            all_pairs.append({
                "query":      problem,
                "chunk":      chunk,
                "chunk_type": chunk_type,
                "label":      label,
                "sim_code":   sim_to_code,
                "sim_prob":   sim_to_problem,
            })

print(f"\nTotal pairs: {len(all_pairs)}")
print(f"Stats: {stats}")
if stats['pos_k']+stats['neg_k'] > 0:
    print(f"Positive rate (knowledge): {stats['pos_k']/(stats['pos_k']+stats['neg_k'])*100:.1f}%")
if stats['pos_e']+stats['neg_e'] > 0:
    print(f"Positive rate (example):   {stats['pos_e']/(stats['pos_e']+stats['neg_e'])*100:.1f}%")

# Format for retriever training
by_query = defaultdict(lambda: {"pos":[],"neg":[]})
for p in all_pairs:
    key = (p["query"], p["chunk_type"])
    by_query[key][p["label"]].append(p["chunk"])

formatted = []
for (query, ctype), pn in by_query.items():
    if not pn["pos"] or not pn["neg"]: continue
    for pos in pn["pos"]:
        negs = random.sample(pn["neg"], min(7, len(pn["neg"])))
        formatted.append({"query": query, "pos": [pos], "neg": negs})

random.shuffle(formatted)
split = int(len(formatted)*0.9)
train_pairs = formatted[:split]
val_pairs   = formatted[split:]

with open(f"{OUT_DIR}/train.jsonl","w") as f:
    for p in train_pairs: f.write(json.dumps(p)+"\n")
with open(f"{OUT_DIR}/val.jsonl","w") as f:
    for p in val_pairs: f.write(json.dumps(p)+"\n")

print(f"\nTrain: {len(train_pairs)} pairs")
print(f"Val:   {len(val_pairs)} pairs")
print(f"Saved to {OUT_DIR}")
