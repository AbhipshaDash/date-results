#!/bin/bash
#SBATCH --job-name=rag_pipe
#SBATCH --output=rag_pipe_%j.out
#SBATCH --error=rag_pipe_%j.err
#SBATCH --partition=standard
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --gres=gpu:p100:1
#SBATCH --time=01:00:00
#SBATCH --export=NONE

. /opt/shared/slurm/templates/libexec/common.sh

vpkg_require anaconda/2024.02
conda activate /work/ececis_research/autovcoder/env

cd /work/ececis_research/autovcoder/AutoVCoder/src/rag

echo "=== Testing RAG Pipeline ==="

python -c "
from rag_pipeline import AutoVCoderRAG
import os, json

BASE = '/work/ececis_research/autovcoder/AutoVCoder/data/rag'
RETRIEVER = '/work/ececis_research/autovcoder/AutoVCoder/src/rag/train/retriever_output'
if not os.path.exists(os.path.join(RETRIEVER, 'config.json')):
    RETRIEVER = 'BAAI/bge-m3'

rag = AutoVCoderRAG(
    retriever_path=RETRIEVER,
    example_path=os.path.join(BASE, 'example.csv'),
    knowledge_path=os.path.join(BASE, 'knowledge.csv'),
    device='cuda'
)

# Test queries matching your 10 bug targets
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

print('\n=== RETRIEVAL RESULTS ===')
for q in test_queries:
    results = rag.retrieve(q, top_k=3)
    print(f'\nQuery: {q}')
    for r in results:
        print(f'  [{r[\"rank\"]}] score={r[\"score\"]:.4f} ({r[\"source\"]}) {r[\"text\"][:100]}')

# Find matching structured examples
print('\n=== MATCHING EXAMPLES IN DATASET ===')
for kw in ['barrel shifter', 'multiplier', 'divider', 'adder', 'fsm', 'LIFO', 'counter', 'subtract', 'comparator', 'frequency']:
    results = rag.find_relevant_examples(kw)
    print(f'\n\"{kw}\": {len(results)} matches')
    for r in results[:3]:
        print(f'  [{r[\"id\"]}] {r[\"problem_type\"]} | works:{r[\"func_ok\"]}')

# Export contrastive pairs for surrogate training
print('\n=== EXPORTING SURROGATE TRAINING DATA ===')
pairs = rag.collect_contrastive_pairs(test_queries)
with open('/work/ececis_research/autovcoder/surrogate_train_data.jsonl', 'w') as f:
    for p in pairs:
        f.write(json.dumps(p) + '\n')
print(f'Exported {len(pairs)} pairs')

print('\n=== ALL DONE ===')
"
