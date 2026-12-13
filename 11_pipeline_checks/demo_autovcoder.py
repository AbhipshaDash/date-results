"""
Live demo of AutoVCoder - shows the full RAG pipeline:
1. User submits a query
2. BGE-M3 retrieves relevant KB chunks
3. Prompt is reconstructed with context
4. CodeLlama generates Verilog
"""
import sys, torch
sys.path.insert(0, '/work/ececis_research/autovcoder/AutoVCoder/src/rag')
from rag_pipeline import AutoVCoderRAG
from transformers import AutoTokenizer, AutoModelForCausalLM

RETRIEVER = '/work/ececis_research/autovcoder/downloads/models/models--BAAI--bge-m3/snapshots/5617a9f61b028005a4858fdac845db406aefb181'
EXAMPLE   = '/work/ececis_research/autovcoder/AutoVCoder/data/rag/example.csv'
KNOWLEDGE = '/work/ececis_research/autovcoder/AutoVCoder/data/rag/knowledge.csv'
MODEL     = '/work/ececis_research/autovcoder/AutoVCoder/models/second_round_models/codellama'

query = sys.argv[1] if len(sys.argv) > 1 else \
    "Please act as a professional verilog designer. Implement a 4-bit Johnson counter. Module name: JC_counter"

print('='*60)
print('AutoVCoder Demo')
print('='*60)
print(f'\nUSER QUERY:\n{query}\n')

print('Step 1: Loading RAG retriever (BGE-M3)...')
rag = AutoVCoderRAG(RETRIEVER, EXAMPLE, KNOWLEDGE, device='cpu')

print('\nStep 2: Retrieving relevant KB chunks...')
results = rag.retrieve(query, top_k=3)
print(f'Top 3 retrieved documents:')
for r in results:
    print(f'  Rank {r["rank"]} (score={r["score"]:.4f}, src={r["source"]}):')
    print(f'    {r["text"][:100]}...')

print('\nStep 3: Reconstructing prompt with context...')
context = '\n\n'.join([r['full_text'][:300] for r in results])
prompt = f"""You are an expert Verilog designer. Use the following reference as guidance.

Reference documents:
{context}

Task: {query}

Give me the complete Verilog code.
```verilog"""

print(f'Prompt length: {len(prompt)} chars')
print(f'Context chunks: {len(results)}')

print('\nStep 4: Loading CodeLlama-7b and generating Verilog...')
tokenizer = AutoTokenizer.from_pretrained(MODEL)
model = AutoModelForCausalLM.from_pretrained(
    MODEL, torch_dtype=torch.float16, device_map='auto')
model.eval()

inputs = tokenizer(prompt, return_tensors='pt').to(model.device)
with torch.no_grad():
    output = model.generate(
        **inputs, max_new_tokens=600,
        do_sample=False,
        pad_token_id=tokenizer.eos_token_id)
generated = tokenizer.decode(
    output[0][inputs['input_ids'].shape[1]:], skip_special_tokens=True)
if '```' in generated:
    generated = generated.split('```')[0]

print('\n' + '='*60)
print('AUTOVCODER OUTPUT (Generated Verilog):')
print('='*60)
print(generated)
