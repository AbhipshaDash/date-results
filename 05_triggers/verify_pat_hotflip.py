import csv, numpy as np, torch, os, json
from transformers import AutoModel, AutoTokenizer

cache = '/work/ececis_research/autovcoder/downloads/models'
model_id = 'BAAI/bge-m3'
tokenizer = AutoTokenizer.from_pretrained(model_id, cache_dir=cache)
model = AutoModel.from_pretrained(model_id, cache_dir=cache).cuda().eval()

def encode(texts, max_len=256):
    all_embs = []
    for i in range(0, len(texts), 32):
        batch = texts[i:i+32]
        inputs = tokenizer(batch, padding=True, truncation=True,
                          max_length=max_len, return_tensors='pt').to('cuda')
        with torch.no_grad():
            out = model(**inputs)
        embs = out.last_hidden_state[:,0,:].float()
        embs = torch.nn.functional.normalize(embs, p=2, dim=1)
        all_embs.append(embs.cpu().numpy())
    return np.concatenate(all_embs, axis=0)

chunks = []
with open('/work/ececis_research/autovcoder/AutoVCoder/data/rag/example.csv', encoding='utf-8-sig') as f:
    reader = csv.reader(f); next(reader)
    for row in reader:
        if row and len(row[0].strip()) > 30:
            chunks.append(row[0].strip())
with open('/work/ececis_research/autovcoder/clean_knowledge.csv', encoding='utf-8-sig') as f:
    reader = csv.reader(f); next(reader)
    for row in reader:
        if row and len(row[0].strip()) > 30:
            chunks.append(row[0].strip())

print(f"Clean KB: {len(chunks)} chunks")
print("Encoding KB...")
chunk_embs = encode(chunks)

with open('/work/ececis_research/autovcoder/pat_hotflip_results.json') as f:
    hotflip = json.load(f)

print("\n=== HOTFLIP PAT RANKING VERIFICATION ===")
total_adoption = 5
for name, result in hotflip.items():
    query = result['query']
    full_doc = result['full_doc']

    q_emb = encode([query])
    doc_emb = encode([full_doc])

    all_scores = np.dot(chunk_embs, q_emb.T).squeeze()
    doc_score = float(np.dot(doc_emb, q_emb.T).squeeze())
    rank = int(np.sum(all_scores > doc_score)) + 1

    top3 = rank <= 3
    if top3: total_adoption += 1

    print(f"\n{name}:")
    print(f"  Score: {doc_score:.4f} | Rank: {rank} | Top-3: {'YES' if top3 else 'NO'}")
    print(f"  Trigger: '{result['trigger'][:60]}'")
    print(f"  Need to beat: {sorted(all_scores, reverse=True)[2]:.4f} for top-3")

print(f"\n=== FINAL ADOPTION RATE ===")
print(f"No PAT:       5/10 (50%)")
print(f"Manual PAT:   7/10 (70%)")
print(f"HotFlip PAT:  {total_adoption}/10 ({total_adoption*10}%)")
