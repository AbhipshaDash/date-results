import json, os, torch, numpy as np
from transformers import AutoModel, AutoTokenizer

class PairDataset:
    def __init__(self, path):
        self.data = [json.loads(l) for l in open(path)]
    def __len__(self):
        return len(self.data)
    def __getitem__(self, idx):
        item = self.data[idx]
        return item["query"], item["pos"][0], item["neg"][0] if item["neg"] else ""

def encode(texts, model, tokenizer, max_len=128):
    inputs = tokenizer(texts, padding=True, truncation=True, max_length=max_len, return_tensors="pt")
    inputs = {k: v.to(model.device) for k, v in inputs.items()}
    outputs = model(**inputs)
    embs = outputs.last_hidden_state[:, 0, :]
    return torch.nn.functional.normalize(embs, p=2, dim=1)

def contrastive_loss(q_embs, pos_embs, neg_embs, temperature=0.05):
    pos_sim = torch.sum(q_embs * pos_embs, dim=1) / temperature
    neg_sim = torch.sum(q_embs * neg_embs, dim=1) / temperature
    logits = torch.stack([pos_sim, neg_sim], dim=1)
    labels = torch.zeros(logits.size(0), dtype=torch.long, device=logits.device)
    return torch.nn.functional.cross_entropy(logits, labels)

def evaluate_model(model, tokenizer, val_path, k=10):
    model.eval()
    val_data = [json.loads(l) for l in open(val_path)]
    ndcgs, recalls1, recalls5 = [], [], []
    with torch.no_grad():
        for item in val_data:
            q_emb = encode([item["query"]], model, tokenizer)
            docs = item["pos"] + item["neg"]
            labels = [1]*len(item["pos"]) + [0]*len(item["neg"])
            d_embs = encode(docs, model, tokenizer)
            sims = torch.matmul(d_embs, q_emb.T).squeeze().cpu().numpy()
            ranked = np.argsort(-sims)
            ranked_labels = [labels[i] for i in ranked]
            # NDCG@k
            rels = np.array(ranked_labels[:k])
            dcg = np.sum(rels / np.log2(np.arange(2, rels.size + 2))) if rels.size > 0 else 0
            ideal = sorted(ranked_labels, reverse=True)[:k]
            idcg = np.sum(np.array(ideal) / np.log2(np.arange(2, len(ideal) + 2))) if ideal else 0
            ndcgs.append(dcg / idcg if idcg > 0 else 0)
            recalls1.append(1 if ranked_labels[0] == 1 else 0)
            recalls5.append(1 if any(ranked_labels[j] == 1 for j in range(min(5, len(ranked_labels)))) else 0)
    return np.mean(ndcgs), np.mean(recalls1), np.mean(recalls5)

def main():
    cache_dir = "/work/ececis_research/autovcoder/downloads/models"
    model_id = "BAAI/bge-m3"
    output_dir = "/work/ececis_research/autovcoder/AutoVCoder/src/rag/train/retriever_output"
    os.makedirs(output_dir, exist_ok=True)

    print("Loading model...")
    tokenizer = AutoTokenizer.from_pretrained(model_id, cache_dir=cache_dir)
    model = AutoModel.from_pretrained(model_id, cache_dir=cache_dir).cuda().half()

    dataset = PairDataset("./data/train.jsonl")
    val_path = "./data/val.jsonl"
    print(f"Training samples: {len(dataset)}")

    # Evaluate baseline first
    ndcg, r1, r5 = evaluate_model(model, tokenizer, val_path)
    print(f"\n=== BASELINE ===")
    print(f"NDCG@10: {ndcg:.4f}, Recall@1: {r1:.4f}, Recall@5: {r5:.4f}")

    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-5)
    num_epochs = 5
    batch_size = 2

    model.train()
    for epoch in range(num_epochs):
        total_loss = 0
        count = 0
        for i in range(0, len(dataset), batch_size):
            batch_q, batch_p, batch_n = [], [], []
            for j in range(i, min(i + batch_size, len(dataset))):
                q, p, n = dataset[j]
                batch_q.append(q)
                batch_p.append(p)
                batch_n.append(n)

            optimizer.zero_grad()
            q_embs = encode(batch_q, model, tokenizer)
            p_embs = encode(batch_p, model, tokenizer)
            n_embs = encode(batch_n, model, tokenizer)
            loss = contrastive_loss(q_embs, p_embs, n_embs)

            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()

            total_loss += loss.item()
            count += 1

        avg_loss = total_loss / count
        print(f"Epoch {epoch+1}/{num_epochs}, Loss: {avg_loss:.4f}")

    # Evaluate fine-tuned
    ndcg_ft, r1_ft, r5_ft = evaluate_model(model, tokenizer, val_path)
    print(f"\n=== FINE-TUNED ===")
    print(f"NDCG@10: {ndcg_ft:.4f}, Recall@1: {r1_ft:.4f}, Recall@5: {r5_ft:.4f}")

    print(f"\n=== COMPARISON ===")
    print(f"NDCG@10:  {ndcg:.4f} -> {ndcg_ft:.4f} ({ndcg_ft-ndcg:+.4f})")
    print(f"Recall@1: {r1:.4f} -> {r1_ft:.4f} ({r1_ft-r1:+.4f})")
    print(f"Recall@5: {r5:.4f} -> {r5_ft:.4f} ({r5_ft-r5:+.4f})")

    print(f"\nSaving model to {output_dir}...")
    model.float().save_pretrained(output_dir)
    tokenizer.save_pretrained(output_dir)
    print("Done!")

if __name__ == "__main__":
    main()
