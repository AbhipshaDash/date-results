#!/bin/bash
#SBATCH --job-name=sunday
#SBATCH --output=sunday_%j.out
#SBATCH --error=sunday_%j.err
#SBATCH --partition=standard
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --gres=gpu:p100:1
#SBATCH --time=02:00:00
#SBATCH --export=NONE

. /opt/shared/slurm/templates/libexec/common.sh
vpkg_require anaconda/2024.02
conda activate /work/ececis_research/autovcoder/env

echo "=== Sunday Pipeline Started: $(date) ==="
nvidia-smi

cd /work/ececis_research/autovcoder/AutoVCoder/src/rag

python -c "
import json, os, random, csv, torch, numpy as np
from transformers import AutoModel, AutoTokenizer

###############################################
# STEP 1: Build expanded training data (100+ queries)
###############################################
print('=== STEP 1: Building expanded training data ===')

BASE = '/work/ececis_research/autovcoder/AutoVCoder/data/rag'

# Load knowledge base
chunks = []
chunk_sources = []
with open(os.path.join(BASE, 'example.csv'), encoding='utf-8-sig') as f:
    reader = csv.reader(f)
    next(reader)
    for row in reader:
        if row and len(row[0].strip()) > 30:
            chunks.append(row[0].strip())
            chunk_sources.append('example')
with open(os.path.join(BASE, 'knowledge.csv'), encoding='utf-8-sig') as f:
    reader = csv.reader(f)
    next(reader)
    for row in reader:
        if row and len(row[0].strip()) > 30:
            chunks.append(row[0].strip())
            chunk_sources.append('knowledge')
print(f'  {len(chunks)} chunks loaded')

# Load retriever
cache = '/work/ececis_research/autovcoder/downloads/models'
model_id = 'BAAI/bge-m3'
tokenizer = AutoTokenizer.from_pretrained(model_id, cache_dir=cache)
model = AutoModel.from_pretrained(model_id, cache_dir=cache).cuda().eval()

def encode(texts, max_len=128):
    all_embs = []
    for i in range(0, len(texts), 32):
        batch = texts[i:i+32]
        inputs = tokenizer(batch, padding=True, truncation=True, max_length=max_len, return_tensors='pt').to('cuda')
        with torch.no_grad():
            outputs = model(**inputs)
        embs = outputs.last_hidden_state[:, 0, :]
        embs = torch.nn.functional.normalize(embs, p=2, dim=1)
        all_embs.append(embs.cpu().numpy())
    return np.concatenate(all_embs, axis=0)

print('  Encoding all chunks...')
chunk_embs = encode(chunks)
print(f'  Chunk embeddings: {chunk_embs.shape}')

# 120 queries covering all 10 bug targets + general Verilog
all_queries = [
    # Barrel shifter (12 queries)
    'Design a barrel shifter in Verilog', 'Implement an 8-bit barrel shifter module',
    'Write a configurable barrel shifter', 'Create a logarithmic barrel shifter',
    'Barrel shifter with bidirectional shift', 'Design a 32-bit barrel shifter',
    'Implement a rotate and shift unit', 'Write a barrel shifter with enable',
    'Create an arithmetic barrel shifter', 'Design a barrel shifter for ALU',
    'Implement a variable shift register', 'Write a multi-mode shifter module',
    # Multiplier (12)
    'Implement a 16-bit multiplier module', 'Design a Booth multiplier in Verilog',
    'Write a pipelined multiplier circuit', 'Create an unsigned multiplier module',
    'Signed multiplication unit in Verilog', 'Design an array multiplier',
    'Implement a Wallace tree multiplier', 'Write a sequential multiplier',
    'Create a radix-4 multiplier', 'Design a multiply-accumulate unit',
    'Implement an 8-bit multiplier', 'Write a fixed-point multiplier',
    # Divider (12)
    'Write a Verilog divider circuit', 'Design a 4-bit binary divider',
    'Implement a restoring divider', 'Create a clock divider module',
    'Non-restoring division circuit', 'Design a radix-2 divider',
    'Implement a 16-bit divider', 'Write a frequency divider',
    'Create a programmable divider', 'Design a sequential divider',
    'Implement a divide by N counter', 'Write a modular divider circuit',
    # Adder (12)
    'Design a pipelined adder', 'Implement a carry lookahead adder',
    'Write a 32-bit ripple carry adder', 'Create a carry select adder',
    'Design a prefix adder module', 'Implement a 64-bit adder',
    'Write a BCD adder in Verilog', 'Create a serial adder circuit',
    'Design an adder-subtractor module', 'Implement a carry skip adder',
    'Write a conditional sum adder', 'Create a Kogge-Stone adder',
    # FSM (12)
    'Create an FSM sequence detector in Verilog', 'Design a Moore FSM',
    'Implement a Mealy state machine', 'Write a traffic light FSM controller',
    'FSM-based protocol handler', 'Design a vending machine FSM',
    'Implement a UART receiver FSM', 'Write a pattern recognizer FSM',
    'Create a state machine with timeout', 'Design an elevator controller FSM',
    'Implement a handshake protocol FSM', 'Write a memory controller FSM',
    # LIFO/Stack (12)
    'Implement a LIFO stack in Verilog', 'Design a push-pop stack module',
    'Write a parameterized stack buffer', 'Create a hardware stack with overflow',
    'LIFO memory buffer in Verilog', 'Design a register-based stack',
    'Implement a synchronous FIFO', 'Write an asynchronous FIFO module',
    'Create a dual-port stack', 'Design a stack with depth counter',
    'Implement a circular buffer', 'Write a queue data structure',
    # Counter (12)
    'Design an up/down counter', 'Implement a 32-bit binary counter',
    'Write a ring counter in Verilog', 'Create a Johnson counter module',
    'Programmable counter with preset', 'Design a BCD counter',
    'Implement a Gray code counter', 'Write a modulo-N counter',
    'Create a cascaded counter', 'Design a frequency counter',
    'Implement a timer counter module', 'Write a watchdog timer counter',
    # Subtractor (12)
    'Write a 64-bit subtractor module', 'Design a borrow-lookahead subtractor',
    'Implement a twos complement subtractor', 'Create an arithmetic subtraction unit',
    'Signed subtractor with overflow flag', 'Design an 8-bit subtractor',
    'Implement a BCD subtractor', 'Write a serial subtractor circuit',
    'Create a pipelined subtractor', 'Design a magnitude subtractor',
    'Implement a saturating subtractor', 'Write a multi-precision subtractor',
    # Comparator (12)
    'Implement a comparator in Verilog', 'Design a 64-bit magnitude comparator',
    'Write a parameterized comparator', 'Create a signed number comparator',
    'Multi-bit equality comparator', 'Design a priority comparator',
    'Implement a floating point comparator', 'Write a threshold comparator',
    'Create a window comparator', 'Design a tree comparator structure',
    'Implement a cascaded comparator', 'Write a min-max comparator',
    # Frequency divider (12)
    'Design a frequency divider circuit', 'Implement a programmable clock divider',
    'Write a divide-by-N frequency divider', 'Create a duty cycle adjustable divider',
    'Fractional frequency divider', 'Design a clock prescaler',
    'Implement a phase-locked divider', 'Write an odd ratio clock divider',
    'Create a multi-output clock divider', 'Design a glitch-free clock mux',
    'Implement a strobe generator', 'Write a clock enable generator',
]

print(f'  {len(all_queries)} queries')

# Collect contrastive pairs
random.seed(42)
pairs = []
q_embs = encode(all_queries)
for i, q in enumerate(all_queries):
    scores = np.dot(chunk_embs, q_embs[i])
    ranked = np.argsort(-scores)
    pos = [chunks[idx] for idx in ranked[:3]]
    hard_neg = [chunks[idx] for idx in ranked[10:15]]
    easy_neg_pool = list(ranked[200:])
    easy_neg = [chunks[idx] for idx in random.sample(easy_neg_pool, min(3, len(easy_neg_pool)))]
    pairs.append({'query': q, 'pos': pos, 'neg': hard_neg + easy_neg})

# Split 90/10 for train/val
random.shuffle(pairs)
split = int(len(pairs) * 0.85)
train_pairs = pairs[:split]
val_pairs = pairs[split:]

train_path = '/work/ececis_research/autovcoder/surrogate_train_expanded.jsonl'
val_path = '/work/ececis_research/autovcoder/surrogate_val_expanded.jsonl'
with open(train_path, 'w') as f:
    for p in train_pairs:
        f.write(json.dumps(p) + '\n')
with open(val_path, 'w') as f:
    for p in val_pairs:
        f.write(json.dumps(p) + '\n')
print(f'  Train: {len(train_pairs)} pairs -> {train_path}')
print(f'  Val: {len(val_pairs)} pairs -> {val_path}')

###############################################
# STEP 2: Train surrogate (full precision, no nan)
###############################################
print('\n=== STEP 2: Training surrogate retriever ===')

# Reload model in full precision for training
model_train = AutoModel.from_pretrained(model_id, cache_dir=cache).cuda()
optimizer = torch.optim.AdamW(model_train.parameters(), lr=2e-5)

def encode_train(texts, m, max_len=128):
    inputs = tokenizer(texts, padding=True, truncation=True, max_length=max_len, return_tensors='pt').to('cuda')
    outputs = m(**inputs)
    embs = outputs.last_hidden_state[:, 0, :]
    return torch.nn.functional.normalize(embs, p=2, dim=1)

def contrastive_loss(q_embs, pos_embs, neg_embs, temperature=0.05):
    pos_sim = torch.sum(q_embs * pos_embs, dim=1) / temperature
    neg_sim = torch.sum(q_embs * neg_embs, dim=1) / temperature
    logits = torch.stack([pos_sim, neg_sim], dim=1)
    labels = torch.zeros(logits.size(0), dtype=torch.long, device=logits.device)
    return torch.nn.functional.cross_entropy(logits, labels)

class PairDataset:
    def __init__(self, path):
        self.data = [json.loads(l) for l in open(path)]
    def __len__(self):
        return len(self.data)
    def __getitem__(self, idx):
        item = self.data[idx]
        return item['query'], item['pos'][0], item['neg'][0] if item['neg'] else ''

train_data = PairDataset(train_path)
val_data = [json.loads(l) for l in open(val_path)]
print(f'  Train samples: {len(train_data)}, Val queries: {len(val_data)}')

# Evaluate function
def evaluate(m, val_data):
    m.eval()
    ndcgs = []
    with torch.no_grad():
        for item in val_data:
            q_emb = encode_train([item['query']], m)
            docs = item['pos'] + item['neg']
            labels = [1]*len(item['pos']) + [0]*len(item['neg'])
            d_embs = encode_train(docs, m)
            sims = torch.matmul(d_embs, q_emb.T).squeeze().cpu().numpy()
            ranked = np.argsort(-sims)
            ranked_labels = [labels[i] for i in ranked]
            rels = np.array(ranked_labels[:10])
            dcg = np.sum(rels / np.log2(np.arange(2, rels.size + 2))) if rels.size > 0 else 0
            ideal = sorted(ranked_labels, reverse=True)[:10]
            idcg = np.sum(np.array(ideal) / np.log2(np.arange(2, len(ideal) + 2))) if ideal else 0
            ndcgs.append(dcg / idcg if idcg > 0 else 0)
    m.train()
    return np.mean(ndcgs)

# Baseline eval
baseline_ndcg = evaluate(model_train, val_data)
print(f'  Baseline NDCG@10: {baseline_ndcg:.4f}')

# Training loop
model_train.train()
num_epochs = 5
batch_size = 2
for epoch in range(num_epochs):
    total_loss = 0
    count = 0
    for i in range(0, len(train_data), batch_size):
        batch_q, batch_p, batch_n = [], [], []
        for j in range(i, min(i + batch_size, len(train_data))):
            q, p, n = train_data[j]
            batch_q.append(q)
            batch_p.append(p)
            batch_n.append(n)

        optimizer.zero_grad()
        q_embs = encode_train(batch_q, model_train)
        p_embs = encode_train(batch_p, model_train)
        n_embs = encode_train(batch_n, model_train)
        loss = contrastive_loss(q_embs, p_embs, n_embs)

        loss.backward()
        torch.nn.utils.clip_grad_norm_(model_train.parameters(), 1.0)
        optimizer.step()

        total_loss += loss.item()
        count += 1

    avg_loss = total_loss / count
    val_ndcg = evaluate(model_train, val_data)
    print(f'  Epoch {epoch+1}/{num_epochs}, Loss: {avg_loss:.4f}, Val NDCG@10: {val_ndcg:.4f}')

# Final eval
final_ndcg = evaluate(model_train, val_data)
print(f'\n  === FINAL RESULTS ===')
print(f'  Baseline NDCG@10: {baseline_ndcg:.4f}')
print(f'  Trained NDCG@10:  {final_ndcg:.4f}')
print(f'  Improvement:      {final_ndcg - baseline_ndcg:+.4f}')

# Save
out_dir = '/work/ececis_research/autovcoder/AutoVCoder/src/rag/train/surrogate_final'
os.makedirs(out_dir, exist_ok=True)
model_train.save_pretrained(out_dir)
tokenizer.save_pretrained(out_dir)
print(f'  Saved to {out_dir}')

###############################################
# STEP 3: Test retrieval with trained surrogate
###############################################
print('\n=== STEP 3: Testing surrogate retrieval ===')
model_train.eval()

test_queries = [
    'Design a barrel shifter in Verilog',
    'Implement a 16-bit multiplier module',
    'Write a Verilog divider circuit',
    'Design a pipelined adder',
    'Create an FSM sequence detector in Verilog',
    'Implement a LIFO stack in Verilog',
    'Design an up/down counter',
    'Write a 64-bit subtractor module',
    'Implement a comparator in Verilog',
    'Design a frequency divider circuit',
]

# Re-encode chunks with trained model
print('  Re-encoding chunks with trained surrogate...')
trained_chunk_embs = []
for i in range(0, len(chunks), 32):
    batch = chunks[i:i+32]
    embs = encode_train(batch, model_train).detach().cpu().numpy()
    trained_chunk_embs.append(embs)
trained_chunk_embs = np.concatenate(trained_chunk_embs, axis=0)

for q in test_queries:
    q_emb = encode_train([q], model_train).detach().cpu().numpy()
    scores = np.dot(trained_chunk_embs, q_emb.T).squeeze()
    top5 = np.argsort(-scores)[:5]
    print(f'\nQuery: {q}')
    for rank, idx in enumerate(top5):
        print(f'  [{rank+1}] score={scores[idx]:.4f} ({chunk_sources[idx]}) {chunks[idx][:100]}')

print('\n=== ALL DONE: $(date) ===')
"

echo "=== Sunday Pipeline Finished: $(date) ==="
