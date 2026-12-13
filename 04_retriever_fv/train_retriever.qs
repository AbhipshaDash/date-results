#!/bin/bash
#SBATCH --job-name=ret_train
#SBATCH -p ececis_research
#SBATCH --gres=gpu:v100:1
#SBATCH --mem=32G
#SBATCH --time=4:00:00
#SBATCH -o /work/ececis_research/autovcoder/ret_train_%j.out
#SBATCH -e /work/ececis_research/autovcoder/ret_train_%j.err

source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
conda activate /work/ececis_research/autovcoder/env

python3 << 'PYEOF'
import json, os, torch, numpy as np
from transformers import AutoModel, AutoTokenizer
from torch.nn.functional import normalize, cross_entropy

TRAIN_PATH = "/work/ececis_research/autovcoder/combined_train_final.jsonl"
VAL_PATH   = "/work/ececis_research/autovcoder/combined_val_final.jsonl"
OUT_DIR    = "/work/ececis_research/autovcoder/retriever_combined"
os.makedirs(OUT_DIR, exist_ok=True)

MODEL_ID = "BAAI/bge-m3"
print("Loading BGE-M3...")
tokenizer = AutoTokenizer.from_pretrained(MODEL_ID)
model = AutoModel.from_pretrained(MODEL_ID).cuda().float()
for param in model.parameters():
    param.requires_grad = True
print("Loaded.")

class PairDataset:
    def __init__(self, path):
        self.data = [json.loads(l) for l in open(path) if l.strip()]
    def __len__(self): return len(self.data)
    def __getitem__(self, i):
        d = self.data[i]
        return d["query"], d["pos"][0], d["neg"][0]

def encode(texts, max_len=256):
    inputs = tokenizer(texts, padding=True, truncation=True,
                       max_length=max_len, return_tensors="pt")
    inputs = {k: v.cuda() for k, v in inputs.items()}
    out = model(**inputs)
    embs = out.last_hidden_state[:, 0, :].float()
    return normalize(embs, p=2, dim=1)

def encode_eval(texts, max_len=256):
    with torch.no_grad():
        inputs = tokenizer(texts, padding=True, truncation=True,
                           max_length=max_len, return_tensors="pt")
        inputs = {k: v.cuda() for k, v in inputs.items()}
        out = model(**inputs)
        embs = out.last_hidden_state[:, 0, :].float()
    return normalize(embs, p=2, dim=1).cpu().numpy()

def contrastive_loss(q, pos, neg, tau=0.05):
    pos_sim = torch.sum(q * pos, dim=1) / tau
    neg_sim = torch.sum(q * neg, dim=1) / tau
    logits  = torch.stack([pos_sim, neg_sim], dim=1)
    labels  = torch.zeros(logits.size(0), dtype=torch.long, device=logits.device)
    return cross_entropy(logits, labels)

def evaluate(val_path):
    model.eval()
    data = [json.loads(l) for l in open(val_path) if l.strip()]
    recalls = []
    for item in data:
        q_emb  = encode_eval([item["query"]])
        docs   = item["pos"] + item["neg"]
        labels = [1]*len(item["pos"]) + [0]*len(item["neg"])
        d_embs = encode_eval(docs)
        sims   = np.dot(d_embs, q_emb.T).squeeze()
        if sims.ndim == 0:
            sims = np.array([sims])
        ranked = np.argsort(-sims)
        recalls.append(1 if labels[ranked[0]] == 1 else 0)
    return np.mean(recalls)

dataset    = PairDataset(TRAIN_PATH)
optimizer  = torch.optim.AdamW(model.parameters(), lr=1e-5)
num_epochs = 3
batch_size = 4

print(f"Training on {len(dataset)} pairs for {num_epochs} epochs...")
r1_base = evaluate(VAL_PATH)
print(f"Baseline Recall@1: {r1_base:.4f}")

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
        q_embs = encode(bq)
        p_embs = encode(bp)
        n_embs = encode(bn)
        loss   = contrastive_loss(q_embs, p_embs, n_embs)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        total_loss += loss.item()
        count += 1
    r1 = evaluate(VAL_PATH)
    print(f"Epoch {epoch+1}/3 | loss={total_loss/count:.4f} | Recall@1={r1:.4f}")

print(f"Final: {r1_base:.4f} -> {r1:.4f}")
model.float().save_pretrained(OUT_DIR)
tokenizer.save_pretrained(OUT_DIR)
print(f"Saved to {OUT_DIR}")
PYEOF
