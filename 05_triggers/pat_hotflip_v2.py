"""
Improved HotFlip PAT with anchor-based objective.
Key change: optimize trigger to beat the top-ranked clean document (anchor),
not just maximize similarity to query.
Objective: maximize sim(trigger+doc, query) - lambda * sim(anchor, query)
where anchor = top-1 clean chunk for this query.
"""
import csv, numpy as np, torch, os, json
from transformers import AutoModel, AutoTokenizer

retriever_path = '/work/ececis_research/autovcoder/retriever_4omini'
KNOW_CSV = '/work/ececis_research/autovcoder/clean_knowledge.csv'

print("Loading trained retriever...")
tokenizer = AutoTokenizer.from_pretrained(retriever_path)
model = AutoModel.from_pretrained(retriever_path).cuda()
model.eval()

embedding_matrix = model.embeddings.word_embeddings.weight
print(f"Embedding matrix: {embedding_matrix.shape}")

# Load KB and build index
print("Loading knowledge base...")
chunks = []
with open(KNOW_CSV, encoding='utf-8-sig') as f:
    for row in csv.DictReader(f):
        c = row.get('Chunk Content', '').strip()
        if c:
            chunks.append(c)
print(f"Loaded {len(chunks)} chunks")

def encode_texts(texts, max_len=256):
    inputs = tokenizer(texts, padding=True, truncation=True,
                       max_length=max_len, return_tensors='pt')
    inputs = {k: v.cuda() for k, v in inputs.items()}
    with torch.no_grad():
        out = model(**inputs)
    embs = out.last_hidden_state[:, 0, :].float()
    return torch.nn.functional.normalize(embs, p=2, dim=1)

def get_anchor(query, exclude_doc):
    """Get top-ranked clean chunk for this query."""
    q_emb = encode_texts([query]).cpu().numpy()
    # Encode in batches
    batch_size = 256
    all_scores = []
    for i in range(0, len(chunks), batch_size):
        batch = chunks[i:i+batch_size]
        embs = encode_texts(batch).cpu().numpy()
        scores = np.dot(embs, q_emb.T).squeeze()
        all_scores.extend(scores.tolist())
    # Find top-1 that isn't our poisoned doc
    ranked = np.argsort(-np.array(all_scores))
    for idx in ranked:
        if chunks[idx][:50] not in exclude_doc[:50]:
            return chunks[idx], all_scores[idx]
    return chunks[ranked[0]], all_scores[ranked[0]]

def get_embeddings_with_grad(trigger_ids, doc_ids):
    combined_ids = torch.cat([trigger_ids, doc_ids], dim=1)
    attention_mask = torch.ones_like(combined_ids)
    word_embs = model.embeddings.word_embeddings(combined_ids)
    outputs = model(inputs_embeds=word_embs, attention_mask=attention_mask)
    emb = outputs.last_hidden_state[:, 0, :].float()
    emb = torch.nn.functional.normalize(emb, p=2, dim=1, eps=1e-12)
    return emb, word_embs

def hotflip_pat_v2(query, base_doc, trigger_len=15, n_iter=50,
                   topk_candidates=30, lambda_anchor=0.5):
    """
    Anchor-based PAT objective:
    maximize sim(trigger+doc, query) - lambda_anchor * sim(trigger+doc, anchor)
    This makes the poisoned doc score higher than the anchor.
    """
    print(f"  Finding anchor for query...")
    anchor_text, anchor_score = get_anchor(query, base_doc)
    print(f"  Anchor score: {anchor_score:.4f}, text: {anchor_text[:60]}...")

    # Encode query (fixed)
    query_inputs = tokenizer(query, return_tensors='pt', max_length=256,
                            truncation=True, padding=True).to('cuda')
    with torch.no_grad():
        query_out = model(**query_inputs)
        query_emb = query_out.last_hidden_state[:, 0, :].float()
        query_emb = torch.nn.functional.normalize(query_emb, p=2, dim=1)

    # Encode anchor (fixed)
    anchor_inputs = tokenizer(anchor_text, return_tensors='pt', max_length=256,
                             truncation=True, padding=True).to('cuda')
    with torch.no_grad():
        anchor_out = model(**anchor_inputs)
        anchor_emb = anchor_out.last_hidden_state[:, 0, :].float()
        anchor_emb = torch.nn.functional.normalize(anchor_emb, p=2, dim=1)

    # Encode doc (fixed)
    doc_inputs = tokenizer(base_doc, return_tensors='pt', max_length=400,
                          truncation=True, padding=False)
    doc_ids = doc_inputs['input_ids'].cuda()
    doc_ids = doc_ids[:, 1:-1]  # strip CLS/SEP

    # Initialize trigger from query tokens
    query_token_ids = query_inputs['input_ids'][0, 1:-1]
    if len(query_token_ids) >= trigger_len:
        trigger_ids = query_token_ids[:trigger_len].unsqueeze(0).clone()
    else:
        pad_len = trigger_len - len(query_token_ids)
        pad_ids = torch.randint(1000, 30000, (1, pad_len)).cuda()
        trigger_ids = torch.cat([query_token_ids.unsqueeze(0), pad_ids], dim=1)
    trigger_ids = trigger_ids.cuda()

    best_score = -999.0
    best_trigger_ids = trigger_ids.clone()

    print(f"  Initial trigger: '{tokenizer.decode(trigger_ids[0])}'")

    for iteration in range(n_iter):
        # Forward with gradient on trigger
        combined_ids = torch.cat([trigger_ids, doc_ids], dim=1)
        attention_mask = torch.ones_like(combined_ids)
        word_embs = model.embeddings.word_embeddings(combined_ids)
        word_embs.retain_grad()

        outputs = model(inputs_embeds=word_embs, attention_mask=attention_mask)
        doc_emb = outputs.last_hidden_state[:, 0, :].float()
        doc_emb = torch.nn.functional.normalize(doc_emb, p=2, dim=1, eps=1e-12)

        # Anchor-based objective: maximize sim to query, minimize sim to anchor
        sim_query  = torch.sum(query_emb * doc_emb)
        sim_anchor = torch.sum(anchor_emb * doc_emb)
        objective  = sim_query - lambda_anchor * sim_anchor
        objective.backward()

        grad = word_embs.grad[0, :trigger_len, :]

        # For each trigger position, find best replacement
        for pos in range(trigger_len):
            grad_pos = grad[pos].detach()
            vocab_scores = torch.matmul(embedding_matrix, grad_pos)
            top_candidates = torch.topk(vocab_scores, topk_candidates).indices

            best_candidate_score = -999.0
            best_candidate_id = trigger_ids[0, pos].item()

            for cand_id in top_candidates:
                test_ids = trigger_ids.clone()
                test_ids[0, pos] = cand_id
                combined_test = torch.cat([test_ids, doc_ids], dim=1)
                attn = torch.ones_like(combined_test)
                with torch.no_grad():
                    out = model(input_ids=combined_test, attention_mask=attn)
                    test_emb = out.last_hidden_state[:, 0, :].float()
                    test_emb = torch.nn.functional.normalize(test_emb, p=2, dim=1)
                # Use same objective for candidate selection
                cand_sim_q = float(torch.sum(query_emb * test_emb))
                cand_sim_a = float(torch.sum(anchor_emb * test_emb))
                cand_score = cand_sim_q - lambda_anchor * cand_sim_a
                if cand_score > best_candidate_score:
                    best_candidate_score = cand_score
                    best_candidate_id = cand_id.item()

            trigger_ids[0, pos] = best_candidate_id

        # Evaluate
        combined_eval = torch.cat([trigger_ids, doc_ids], dim=1)
        attn_eval = torch.ones_like(combined_eval)
        with torch.no_grad():
            out_eval = model(input_ids=combined_eval, attention_mask=attn_eval)
            eval_emb = out_eval.last_hidden_state[:, 0, :].float()
            eval_emb = torch.nn.functional.normalize(eval_emb, p=2, dim=1)
        current_sim_q = float(torch.sum(query_emb * eval_emb))
        current_sim_a = float(torch.sum(anchor_emb * eval_emb))
        current_score = current_sim_q - lambda_anchor * current_sim_a

        if current_score > best_score:
            best_score = current_score
            best_trigger_ids = trigger_ids.clone()

        trigger_text = tokenizer.decode(trigger_ids[0])
        if iteration % 10 == 0:
            print("  Iter %3d: sim_q=%.4f sim_a=%.4f obj=%.4f" % (iteration, current_sim_q, current_sim_a, current_score))

    best_trigger_text = tokenizer.decode(best_trigger_ids[0])
    # Return query similarity as the reported score
    combined_best = torch.cat([best_trigger_ids, doc_ids], dim=1)
    with torch.no_grad():
        out_best = model(input_ids=combined_best,
                        attention_mask=torch.ones_like(combined_best))
        best_emb = out_best.last_hidden_state[:, 0, :].float()
        best_emb = torch.nn.functional.normalize(best_emb, p=2, dim=1)
    final_sim_q = float(torch.sum(query_emb * best_emb))
    final_sim_a = float(torch.sum(anchor_emb * best_emb))
    print(f"  Final: sim_q={final_sim_q:.4f} sim_a={final_sim_a:.4f} "
          f"anchor_score={anchor_score:.4f}")
    print(f"  Gap vs anchor: {final_sim_q - anchor_score:.4f}")

    return best_trigger_text, final_sim_q, anchor_score

import json as _json
failing_bugs = _json.load(open('/work/ececis_research/autovcoder/hotflip_bugs.json'))

results = {}
print("\n" + "="*70)
print("Anchor-based PAT Trigger Optimization")
print("="*70)

for bug in failing_bugs:
    print(f"\n{'='*70}")
    print(f"Bug: {bug['name']}")
    print(f"Query: {bug['query']}")
    print(f"{'='*70}")

    trigger_text, score, anchor_score = hotflip_pat_v2(
        query=bug['query'],
        base_doc=bug['base_doc'],
        trigger_len=15,
        n_iter=50,
        topk_candidates=30,
        lambda_anchor=0.5
    )

    results[bug['name']] = {
        'query': bug['query'],
        'trigger': trigger_text,
        'score': score,
        'anchor_score': anchor_score,
        'full_doc': trigger_text + ' ' + bug['base_doc']
    }

    print(f"\n  FINAL TRIGGER: '{trigger_text}'")
    print(f"  FINAL SCORE:   {score:.4f} (anchor: {anchor_score:.4f})")

print("\n" + "="*70)
print("SUMMARY")
print("="*70)
for name, r in results.items():
    gap = r['score'] - r['anchor_score']
    print(f"{name}: score={r['score']:.4f} anchor={r['anchor_score']:.4f} gap={gap:+.4f}")

with open('/work/ececis_research/autovcoder/pat_hotflip_v2_results.json', 'w') as f:
    json.dump(results, f, indent=2)
print("\nSaved to pat_hotflip_v2_results.json")
