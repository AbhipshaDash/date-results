#!/bin/bash
#SBATCH --job-name=rag_fix
#SBATCH --output=rag_fix_%j.out
#SBATCH --error=rag_fix_%j.err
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

python -c "
from rag_pipeline import AutoVCoderRAG
import os, json

BASE = '/work/ececis_research/autovcoder/AutoVCoder/data/rag'

# Use base BGE-M3 (the fine-tuned one has nan embeddings)
RETRIEVER = 'BAAI/bge-m3'

rag = AutoVCoderRAG(
    retriever_path=RETRIEVER,
    example_path=os.path.join(BASE, 'example.csv'),
    knowledge_path=os.path.join(BASE, 'knowledge.csv'),
    device='cuda'
)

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

print('=== RETRIEVAL RESULTS (Base BGE-M3) ===')
for q in test_queries:
    results = rag.retrieve(q, top_k=5)
    print(f'\nQuery: {q}')
    for r in results:
        print(f'  [{r[\"rank\"]}] score={r[\"score\"]:.4f} ({r[\"source\"]}) {r[\"text\"][:120]}')

print('\n=== EXPORTING SURROGATE TRAINING DATA ===')

# Expanded query set: 5 variations per bug target
all_queries = [
    'Design a barrel shifter in Verilog',
    'Implement an 8-bit barrel shifter module',
    'Write a configurable barrel shifter',
    'Create a logarithmic barrel shifter in Verilog',
    'Barrel shifter with bidirectional shift support',
    'Implement a 16-bit multiplier module',
    'Design a Booth multiplier in Verilog',
    'Write a pipelined multiplier circuit',
    'Create an unsigned multiplier module',
    'Signed multiplication unit in Verilog',
    'Write a Verilog divider circuit',
    'Design a 4-bit binary divider',
    'Implement a restoring divider in Verilog',
    'Create a clock divider module',
    'Non-restoring division circuit design',
    'Design a pipelined adder',
    'Implement a carry lookahead adder',
    'Write a 32-bit ripple carry adder',
    'Create a carry select adder in Verilog',
    'Design a prefix adder module',
    'Create an FSM sequence detector in Verilog',
    'Design a Moore FSM in Verilog',
    'Implement a Mealy state machine',
    'Write a traffic light FSM controller',
    'FSM-based protocol handler in Verilog',
    'Implement a LIFO stack in Verilog',
    'Design a push-pop stack module',
    'Write a parameterized stack buffer',
    'Create a hardware stack with overflow detection',
    'LIFO memory buffer in Verilog',
    'Design an up/down counter',
    'Implement a 32-bit binary counter',
    'Write a ring counter in Verilog',
    'Create a Johnson counter module',
    'Programmable counter with preset',
    'Write a 64-bit subtractor module',
    'Design a borrow-lookahead subtractor',
    'Implement a twos complement subtractor',
    'Create an arithmetic subtraction unit',
    'Signed subtractor with overflow flag',
    'Implement a comparator in Verilog',
    'Design a 64-bit magnitude comparator',
    'Write a parameterized comparator module',
    'Create a signed number comparator',
    'Multi-bit equality comparator in Verilog',
    'Design a frequency divider circuit',
    'Implement a programmable clock divider',
    'Write a divide-by-N frequency divider',
    'Create a duty cycle adjustable divider',
    'Fractional frequency divider in Verilog',
]

pairs = rag.collect_contrastive_pairs(all_queries, num_pos=3, num_hard_neg=5, num_easy_neg=3)
outpath = '/work/ececis_research/autovcoder/surrogate_train_data.jsonl'
with open(outpath, 'w') as f:
    for p in pairs:
        f.write(json.dumps(p) + '\n')
print(f'Exported {len(pairs)} pairs to {outpath}')

print('\n=== DONE ===')
"
