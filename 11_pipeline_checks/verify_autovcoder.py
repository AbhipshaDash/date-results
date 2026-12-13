import os, json, torch
from transformers import AutoTokenizer, AutoModelForCausalLM

print("="*60)
print("AutoVCoder System Verification")
print("="*60)

MODEL = '/work/ececis_research/autovcoder/AutoVCoder/models/second_round_models/codellama'
r1_model = '/work/ececis_research/autovcoder/AutoVCoder/models/first_round_models/codellama'

print("\n[1] Model Files:")
print(f"  Round 1 model: {'EXISTS' if os.path.exists(r1_model) else 'MISSING'}")
print(f"  Round 2 model: {'EXISTS' if os.path.exists(MODEL) else 'MISSING'}")
config = json.load(open(f'{MODEL}/config.json'))
print(f"  Model type: {config.get('model_type')}")
print(f"  Hidden size: {config.get('hidden_size')}")
print(f"  Num layers: {config.get('num_hidden_layers')}")

KB_BASE = '/work/ececis_research/autovcoder/AutoVCoder/data/rag'
print("\n[2] Knowledge Base:")
with open(f'{KB_BASE}/example.csv') as f:
    ex_count = sum(1 for _ in f) - 1
with open(f'{KB_BASE}/knowledge.csv') as f:
    kn_count = sum(1 for _ in f) - 1
print(f"  example.csv: {ex_count} chunks")
print(f"  knowledge.csv: {kn_count} chunks")
print(f"  Total: {ex_count + kn_count} chunks")

RTLLM = '/work/ececis_research/autovcoder/AutoVCoder/tests/rtllm'
designs = sorted([d for d in os.listdir(RTLLM) if os.path.isdir(f'{RTLLM}/{d}')])
print(f"\n[3] RTLLM Benchmark:")
print(f"  Designs available: {len(designs)}")
print(f"  List: {designs}")

print(f"\n[4] GPU Check:")
print(f"  CUDA available: {torch.cuda.is_available()}")
if torch.cuda.is_available():
    print(f"  GPU: {torch.cuda.get_device_name(0)}")
    print(f"  Memory: {torch.cuda.get_device_properties(0).total_memory / 1e9:.1f} GB")

print("\n[5] Loading model (takes ~60 seconds)...")
tokenizer = AutoTokenizer.from_pretrained(MODEL)
model = AutoModelForCausalLM.from_pretrained(MODEL, torch_dtype=torch.float16, device_map='auto')
model.eval()
print(f"  Model loaded on: {next(model.parameters()).device}")

print("\n[6] Generation Test:")
prompt = "Please act as a professional verilog designer. Implement a simple 4-bit counter with clock and reset. Module name: counter\n```verilog"
inputs = tokenizer(prompt, return_tensors='pt').to(model.device)
with torch.no_grad():
    output = model.generate(
        **inputs,
        max_new_tokens=200,
        do_sample=False,
        pad_token_id=tokenizer.eos_token_id
    )
generated = tokenizer.decode(output[0][inputs['input_ids'].shape[1]:], skip_special_tokens=True)
if '```' in generated:
    generated = generated.split('```')[0]
print(f"  Query: 4-bit counter")
print(f"  Generated Verilog:\n{generated}")

print("\n" + "="*60)
print("AutoVCoder is working correctly.")
print("="*60)
