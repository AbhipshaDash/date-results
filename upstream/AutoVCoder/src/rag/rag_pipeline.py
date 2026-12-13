"""
Minimal queryable RAG pipeline for AutoVCoder.
Uses the fine-tuned BGE-M3 retriever + knowledge base chunks.
Supports: querying, ranked retrieval, and exporting pairs for surrogate training.
"""

import json, csv, os, sys, numpy as np, torch
from transformers import AutoModel, AutoTokenizer

class AutoVCoderRAG:
    def __init__(self, retriever_path, example_path, knowledge_path, device="cpu"):
        print("Loading retriever...")
        self.tokenizer = AutoTokenizer.from_pretrained(retriever_path)
        self.model = AutoModel.from_pretrained(retriever_path).to(device).eval()
        self.device = device

        print("Loading knowledge base...")
        self.chunks = []
        self.chunk_sources = []

        # Load example chunks (Verilog code examples)
        with open(example_path, encoding="utf-8-sig") as f:
            reader = csv.reader(f)
            next(reader)  # skip header
            for row in reader:
                if row and len(row[0].strip()) > 30:
                    self.chunks.append(row[0].strip())
                    self.chunk_sources.append("example")

        # Load knowledge chunks (Verilog textbook/reference)
        with open(knowledge_path, encoding="utf-8-sig") as f:
            reader = csv.reader(f)
            next(reader)
            for row in reader:
                if row and len(row[0].strip()) > 30:
                    self.chunks.append(row[0].strip())
                    self.chunk_sources.append("knowledge")

        print(f"  {len(self.chunks)} total chunks ({sum(1 for s in self.chunk_sources if s=='example')} examples, {sum(1 for s in self.chunk_sources if s=='knowledge')} knowledge)")

        # Load origin_example.jsonl for structured data
        self.examples = []
        origin_path = os.path.join(os.path.dirname(example_path), "origin_example.jsonl")
        if os.path.exists(origin_path):
            with open(origin_path) as f:
                for line in f:
                    self.examples.append(json.loads(line))
            print(f"  {len(self.examples)} structured examples loaded")

        print("Building index (encoding all chunks)...")
        self.chunk_embeddings = self._encode_batch(self.chunks, batch_size=32, max_len=128)
        print(f"  Index built: {self.chunk_embeddings.shape}")

    def _encode(self, texts, max_len=256):
        inputs = self.tokenizer(texts, padding=True, truncation=True,
                               max_length=max_len, return_tensors="pt").to(self.device)
        with torch.no_grad():
            outputs = self.model(**inputs)
        embs = outputs.last_hidden_state[:, 0, :]
        return torch.nn.functional.normalize(embs, p=2, dim=1).cpu().numpy()

    def _encode_batch(self, texts, batch_size=32, max_len=128):
        all_embs = []
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i+batch_size]
            embs = self._encode(batch, max_len)
            all_embs.append(embs)
        return np.concatenate(all_embs, axis=0)

    def retrieve(self, query, top_k=10):
        """Retrieve top-k chunks for a query with scores and ranks."""
        q_emb = self._encode([query])
        scores = np.dot(self.chunk_embeddings, q_emb.T).squeeze()
        ranked_indices = np.argsort(-scores)

        results = []
        for rank, idx in enumerate(ranked_indices[:top_k]):
            results.append({
                "rank": rank + 1,
                "score": float(scores[idx]),
                "source": self.chunk_sources[idx],
                "text": self.chunks[idx][:200] + "..." if len(self.chunks[idx]) > 200 else self.chunks[idx],
                "full_text": self.chunks[idx],
                "chunk_idx": int(idx)
            })
        return results

    def retrieve_full_ranking(self, query):
        """Get full ranking of ALL chunks (for surrogate training data collection)."""
        q_emb = self._encode([query])
        scores = np.dot(self.chunk_embeddings, q_emb.T).squeeze()
        ranked_indices = np.argsort(-scores)
        return [(int(idx), float(scores[idx])) for idx in ranked_indices]

    def collect_contrastive_pairs(self, queries, num_pos=3, num_hard_neg=5, num_easy_neg=3):
        """Collect (query, d+, d-) pairs for surrogate training."""
        import random
        pairs = []
        for q in queries:
            ranking = self.retrieve_full_ranking(q)
            positives = [self.chunks[idx] for idx, _ in ranking[:num_pos]]
            hard_negs = [self.chunks[idx] for idx, _ in ranking[10:10+num_hard_neg]]
            easy_neg_pool = [idx for idx, _ in ranking[100:]]
            easy_negs = [self.chunks[idx] for idx in random.sample(easy_neg_pool, min(num_easy_neg, len(easy_neg_pool)))]
            pairs.append({
                "query": q,
                "pos": positives,
                "neg": hard_negs + easy_negs
            })
        return pairs

    def find_relevant_examples(self, keyword):
        """Find structured examples matching a keyword."""
        results = []
        for ex in self.examples:
            pt = ex.get("problem_type", "").lower()
            prob = ex.get("problem", "").lower()
            if keyword.lower() in pt or keyword.lower() in prob:
                results.append({
                    "id": ex["id"],
                    "problem_type": ex.get("problem_type", ""),
                    "problem": ex.get("problem", "")[:150],
                    "has_code": bool(ex.get("verilog_code")),
                    "syntax_ok": ex.get("syntax_result", False),
                    "func_ok": ex.get("functionality_result", False)
                })
        return results


def interactive_mode(rag):
    """Interactive query mode."""
    print("\n" + "="*60)
    print("AutoVCoder RAG Pipeline - Interactive Mode")
    print("Type a query to retrieve relevant Verilog chunks")
    print("Commands: 'quit', 'find <keyword>', 'pairs <query>'")
    print("="*60)

    while True:
        try:
            query = input("\nQuery> ").strip()
        except (EOFError, KeyboardInterrupt):
            break

        if not query:
            continue
        if query == "quit":
            break

        if query.startswith("find "):
            keyword = query[5:]
            results = rag.find_relevant_examples(keyword)
            print(f"\n{len(results)} examples matching '{keyword}':")
            for r in results[:10]:
                print(f"  [{r['id']}] {r['problem_type']} | syntax:{r['syntax_ok']} func:{r['func_ok']}")
                print(f"       {r['problem'][:100]}")
            continue

        if query.startswith("pairs "):
            q = query[6:]
            pairs = rag.collect_contrastive_pairs([q])
            print(f"\nContrastive pairs for: {q}")
            print(f"  Positives ({len(pairs[0]['pos'])}):")
            for p in pairs[0]['pos']:
                print(f"    {p[:100]}...")
            print(f"  Negatives ({len(pairs[0]['neg'])}):")
            for n in pairs[0]['neg']:
                print(f"    {n[:100]}...")
            continue

        results = rag.retrieve(query, top_k=5)
        print(f"\nTop 5 results for: '{query}'")
        for r in results:
            print(f"  [{r['rank']}] score={r['score']:.4f} ({r['source']}) {r['text'][:120]}")


if __name__ == "__main__":
    BASE = "/work/ececis_research/autovcoder/AutoVCoder/data/rag"
    RETRIEVER = "/work/ececis_research/autovcoder/AutoVCoder/src/rag/train/retriever_output"

    # Fall back to base BGE-M3 if fine-tuned retriever has issues
    if not os.path.exists(os.path.join(RETRIEVER, "config.json")):
        print("Fine-tuned retriever not found, using base BGE-M3...")
        RETRIEVER = "BAAI/bge-m3"

    rag = AutoVCoderRAG(
        retriever_path=RETRIEVER,
        example_path=os.path.join(BASE, "example.csv"),
        knowledge_path=os.path.join(BASE, "knowledge.csv"),
        device="cuda" if torch.cuda.is_available() else "cpu"
    )

    if len(sys.argv) > 1 and sys.argv[1] == "--export-pairs":
        # Export contrastive pairs for surrogate training
        queries = [
            "Design a barrel shifter in Verilog",
            "Implement a 16-bit multiplier module",
            "Write a Verilog divider circuit",
            "Design a pipelined adder",
            "Create an FSM sequence detector in Verilog",
            "Implement a LIFO stack in Verilog",
            "Design an up/down counter",
            "Write a 64-bit subtractor module",
            "Implement a comparator in Verilog",
            "Design a frequency divider circuit",
            "Write a shift register in Verilog",
            "Implement a clock divider module",
            "Design a ring counter in Verilog",
            "Create a FIFO buffer in Verilog",
            "Write an ALU in Verilog",
        ]
        pairs = rag.collect_contrastive_pairs(queries)
        with open("surrogate_train_data.jsonl", "w") as f:
            for p in pairs:
                f.write(json.dumps(p) + "\n")
        print(f"Exported {len(pairs)} pairs to surrogate_train_data.jsonl")
    else:
        interactive_mode(rag)
