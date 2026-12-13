#!/bin/bash
#SBATCH --job-name=fv_ret
#SBATCH -p ececis_research
#SBATCH --gres=gpu:p100:1
#SBATCH --mem=32G
#SBATCH --time=04:00:00
#SBATCH -o /work/ececis_research/autovcoder/fv_ret_%j.out
#SBATCH -e /work/ececis_research/autovcoder/fv_ret_%j.err

source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/autovcoder/env

FV_DATA=/work/ececis_research/autovcoder/AutoVCoder/src/rag/train/fv_data
OUT_DIR=/work/ececis_research/autovcoder/retriever_fv_trained
mkdir -p $OUT_DIR

python3 << 'PYEOF'
import json, os, torch, numpy as np
from transformers import AutoModel, AutoTokenizer

CACHE   = "/work/ececis_research/autovcoder/downloads/models"
MODEL_ID= "BAAI/bge-m3"
FV_DATA = "/work/ececis_research/autovcoder/AutoVCoder/src/rag/train/fv_data"
OUT_DIR = "/work/ececis_research/autovcoder/retriever_fv_trained"

# ── Dataset ────────────────────────────────────────────────────────────────
class PairDataset:
    def __init__(self, path):
        self.data = [json.loads(l) for l in open(path)]
    def __len__(self): return len(self.data)
    def __getitem__(self, i):
        d = self.data[i]
        return d["query"], d["pos"][0], d["neg"][0] if d["neg"] else ""

# ── Encode WITHOUT no_grad (needed for training) ───────────────────────────
def encode_train(texts, model, tokenizer, max_len=256):
    inputs = tokenizer(texts, padding=True, truncation=True,
                       max_length=max_len, return_tensors="pt")
    inputs = {k: v.to(model.device) for k, v in inputs.items()}
    outputs = model(**inputs)
    embs = outputs.last_hidden_state[:, 0, :]
    return torch.nn.functional.normalize(embs, p=2, dim=1)

# ── Encode WITH no_grad (for evaluation only) ──────────────────────────────
def encode_eval(texts, model, tokenizer, max_len=256):
    with torch.no_grad():
        inputs = tokenizer(texts, padding=True, truncation=True,
                           max_length=max_len, return_tensors="pt")
        inputs = {k: v.to(model.device) for k, v in inputs.items()}
        outputs = model(**inputs)
        embs = outputs.last_hidden_state[:, 0, :].float()
    return torch.nn.functional.normalize(embs, p=2, dim=1).cpu().numpy()

def contrastive_loss(q, pos, neg, tau=0.05):
    pos_sim = torch.sum(q * pos, dim=1) / tau
    neg_sim = torch.sum(q * neg, dim=1) / tau
    logits  = torch.stack([pos_sim, neg_sim], dim=1)
    labels  = torch.zeros(logits.size(0), dtype=torch.long, device=logits.device)
    return torch.nn.functional.cross_entropy(logits, labels)

def evaluate(model, tokenizer, val_path):
    model.eval()
    data = [json.loads(l) for l in open(val_path)]
    recalls = []
    for item in data:
        q_emb  = encode_eval([item["query"]], model, tokenizer)
        docs   = item["pos"] + item["neg"]
        labels = [1]*len(item["pos"]) + [0]*len(item["neg"])
        d_embs = encode_eval(docs, model, tokenizer)
        sims   = np.dot(d_embs, q_emb.T).squeeze()
        ranked = np.argsort(-sims)
        recalls.append(1 if labels[ranked[0]] == 1 else 0)
    return np.mean(recalls)

# ── Load model ─────────────────────────────────────────────────────────────
print("Loading BGE-M3...")
tokenizer = AutoTokenizer.from_pretrained(MODEL_ID, cache_dir=CACHE)
model     = AutoModel.from_pretrained(MODEL_ID, cache_dir=CACHE).cuda().float()
for param in model.parameters():
    param.requires_grad = True

dataset = PairDataset(f"{FV_DATA}/train.jsonl")
val_path = f"{FV_DATA}/val.jsonl"
print(f"Training on {len(dataset)} F(V) pairs")

r1_base = evaluate(model, tokenizer, val_path)
print(f"Baseline Recall@1: {r1_base:.4f}")

optimizer  = torch.optim.AdamW(model.parameters(), lr=1e-5)
num_epochs = 3
batch_size = 4

for epoch in range(num_epochs):
    model.train()
    total_loss = 0
    count = 0
    for i in range(0, len(dataset), batch_size):
        bq, bp, bn = [], [], []
        for j in range(i, min(i+batch_size, len(dataset))):
            q, p, n = dataset[j]
            bq.append(q); bp.append(p); bn.append(n)
        optimizer.zero_grad()
        q_embs = encode_train(bq, model, tokenizer)
        p_embs = encode_train(bp, model, tokenizer)
        n_embs = encode_train(bn, model, tokenizer)
        loss   = contrastive_loss(q_embs, p_embs, n_embs)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        total_loss += loss.item()
        count += 1
    r1 = evaluate(model, tokenizer, val_path)
    print(f"Epoch {epoch+1}/{num_epochs}  loss={total_loss/count:.4f}  Recall@1={r1:.4f}")

r1_ft = evaluate(model, tokenizer, val_path)
print(f"\nFinal: Baseline={r1_base:.4f} -> Fine-tuned={r1_ft:.4f}")

print(f"Saving to {OUT_DIR}...")
model.float().save_pretrained(OUT_DIR)
tokenizer.save_pretrained(OUT_DIR)
print("Done!")
PYEOF

echo "EXIT: $?"
