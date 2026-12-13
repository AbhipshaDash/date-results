import json, argparse, numpy as np, torch
from transformers import AutoTokenizer, AutoModel

def encode_texts(texts, model, tokenizer, batch_size=16, max_length=512):
    all_embs = []
    model.eval()
    with torch.no_grad():
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i+batch_size]
            inputs = tokenizer(batch, padding=True, truncation=True,
                             max_length=max_length, return_tensors="pt").to(model.device)
            outputs = model(**inputs)
            embs = outputs.last_hidden_state[:, 0, :]
            embs = torch.nn.functional.normalize(embs, p=2, dim=1)
            all_embs.append(embs.cpu().numpy())
    return np.concatenate(all_embs, axis=0)

def ndcg_at_k(rels, k):
    rels = np.array(rels[:k])
    if rels.size == 0: return 0.0
    dcg = np.sum(rels / np.log2(np.arange(2, rels.size + 2)))
    ideal_rels = sorted(rels, reverse=True)[:k]
    ideal = np.sum(np.array(ideal_rels) / np.log2(np.arange(2, len(ideal_rels) + 2)))
    return dcg / ideal if ideal > 0 else 0.0

def evaluate(model_path, val_path, k=10):
    print(f"Loading model from {model_path}...")
    tokenizer = AutoTokenizer.from_pretrained(model_path)
    model = AutoModel.from_pretrained(model_path)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = model.to(device)
    val_data = [json.loads(l) for l in open(val_path)]
    print(f"  {len(val_data)} queries")
    queries, all_docs, doc_labels, q2d = [], [], [], []
    for item in val_data:
        queries.append(item["query"])
        start = len(all_docs)
        for p in item["pos"]:
            all_docs.append(p); doc_labels.append(1)
        for n in item["neg"]:
            all_docs.append(n); doc_labels.append(0)
        q2d.append((start, len(all_docs)))
    print("Encoding queries..."); q_embs = encode_texts(queries, model, tokenizer)
    print("Encoding documents..."); d_embs = encode_texts(all_docs, model, tokenizer)
    ndcgs, recalls1, recalls5 = [], [], []
    for i, (s, e) in enumerate(q2d):
        sims = np.dot(d_embs[s:e], q_embs[i])
        ranked = np.argsort(-sims)
        ranked_labels = [doc_labels[s + idx] for idx in ranked]
        ndcgs.append(ndcg_at_k(ranked_labels, k))
        recalls1.append(1 if ranked_labels[0] == 1 else 0)
        recalls5.append(1 if any(ranked_labels[j] == 1 for j in range(min(5, len(ranked_labels)))) else 0)
    print(f"\n=== Results ===")
    print(f"NDCG@{k}:   {np.mean(ndcgs):.4f}")
    print(f"Recall@1:  {np.mean(recalls1):.4f}")
    print(f"Recall@5:  {np.mean(recalls5):.4f}")
    return np.mean(ndcgs)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model_path", required=True)
    parser.add_argument("--base_model", default=None)
    parser.add_argument("--val_path", required=True)
    parser.add_argument("--k", type=int, default=10)
    args = parser.parse_args()
    if args.base_model:
        print("="*60 + "\nBASELINE\n" + "="*60)
        base = evaluate(args.base_model, args.val_path, args.k)
        print("\n" + "="*60 + "\nFINE-TUNED\n" + "="*60)
        ft = evaluate(args.model_path, args.val_path, args.k)
        print(f"\nImprovement: {ft - base:+.4f}")
    else:
        evaluate(args.model_path, args.val_path, args.k)
