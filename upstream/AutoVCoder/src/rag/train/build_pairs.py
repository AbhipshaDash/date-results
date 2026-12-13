import json, random, csv, os

def load_examples(path):
    examples = []
    with open(path) as f:
        for line in f:
            d = json.loads(line)
            if d.get("syntax_result") and d.get("functionality_result"):
                examples.append(d)
    return examples

def load_knowledge_chunks(path):
    chunks = []
    with open(path, encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        next(reader)
        for row in reader:
            if row and len(row[0].strip()) > 50:
                chunks.append(row[0].strip())
    return chunks

def build_example_pairs(examples, num_neg=7, seed=42):
    random.seed(seed)
    by_type = {}
    for ex in examples:
        ct = ex.get("circuit_type", "unknown")
        by_type.setdefault(ct, []).append(ex)
    pairs = []
    for ex in examples:
        query = ex["problem"].strip()
        positive = ex["verilog_code"].strip()
        ct = ex.get("circuit_type", "unknown")
        same = [e for e in by_type[ct] if e["id"] != ex["id"]]
        diff = [e for e in examples if e.get("circuit_type") != ct]
        negs = []
        hard = random.sample(same, min(num_neg // 2, len(same)))
        negs.extend([h["verilog_code"].strip() for h in hard])
        soft = random.sample(diff, min(num_neg - len(negs), len(diff)))
        negs.extend([s["verilog_code"].strip() for s in soft])
        pairs.append({"query": query, "pos": [positive], "neg": negs})
    return pairs

def build_knowledge_pairs(examples, chunks, num_neg=7, seed=42):
    random.seed(seed)
    pairs = []
    for ex in examples:
        query = ex["problem"].strip()
        keywords = set(ex.get("problem_type", "").lower().split())
        keywords.update(ex.get("circuit_type", "").lower().split())
        scored = []
        for chunk in chunks:
            score = sum(1 for kw in keywords if kw in chunk.lower() and len(kw) > 3)
            scored.append((score, chunk))
        scored.sort(key=lambda x: -x[0])
        if scored[0][0] > 0:
            pos = scored[0][1]
            neg_pool = [c for s, c in scored if s == 0]
            negs = random.sample(neg_pool, min(num_neg, len(neg_pool)))
            pairs.append({"query": query, "pos": [pos], "neg": negs})
    return pairs

if __name__ == "__main__":
    data_dir = "../../../data/rag"
    out_dir = "./data"
    os.makedirs(out_dir, exist_ok=True)
    examples = load_examples(os.path.join(data_dir, "origin_example.jsonl"))
    print(f"Loaded {len(examples)} valid examples")
    chunks = load_knowledge_chunks(os.path.join(data_dir, "knowledge.csv"))
    print(f"Loaded {len(chunks)} knowledge chunks")
    ex_pairs = build_example_pairs(examples, num_neg=7)
    kn_pairs = build_knowledge_pairs(examples, chunks, num_neg=7)
    random.seed(42)
    combined = ex_pairs + kn_pairs
    random.shuffle(combined)
    combined = combined[:100]
    split = int(len(combined) * 0.9)
    train = combined[:split]
    val = combined[split:]
    with open(os.path.join(out_dir, "train.jsonl"), "w") as f:
        for p in train:
            f.write(json.dumps(p) + "\n")
    with open(os.path.join(out_dir, "val.jsonl"), "w") as f:
        for p in val:
            f.write(json.dumps(p) + "\n")
    print(f"Train: {len(train)} pairs -> {out_dir}/train.jsonl")
    print(f"Val:   {len(val)} pairs -> {out_dir}/val.jsonl")
