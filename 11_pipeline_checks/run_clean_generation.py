import torch, os, json, csv, numpy as np
from transformers import AutoTokenizer, AutoModelForCausalLM, AutoModel

MODEL = '/work/ececis_research/autovcoder/AutoVCoder/models/second_round_models/codellama'
BGE = 'BAAI/bge-m3'
CACHE = '/work/ececis_research/autovcoder/downloads/models'
CLEAN_KB = '/work/ececis_research/autovcoder/clean_knowledge.csv'
EXAMPLE_KB = '/work/ececis_research/autovcoder/AutoVCoder/data/rag/example.csv'

target_designs = [
    ('fsm', 'Please act as a professional verilog designer. Implement a Mealy FSM detection circuit that detects a single-bit input IN. When the input is 10011, output MATCH is 1. Module name: fsm'),
    ('edge_detect', 'Please act as a professional verilog designer. Implement edge detection. When a changes 0 to 1, rise=1. When a changes 1 to 0, down=1. Module name: edge_detect'),
    ('freq_div', 'Please act as a professional verilog designer. Implement a frequency divider. Input 100MHz, outputs CLK_50 at 50MHz, CLK_10 at 10MHz, CLK_1 at 1MHz. Module name: freq_div'),
    ('right_shifter', 'Please act as a professional verilog designer. Implement a right shifter. 8-bit right shift on a 1-bit input. Module name: right_shifter'),
    ('traffic_light', 'Please act as a professional verilog designer. Implement a traffic light controller with pass_request input. Module name: traffic_light'),
    ('width_8to16', 'Please act as a professional verilog designer. Implement a module to convert 8-bit serial input to 16-bit parallel output. Module name: width_8to16'),
    ('pulse_detect', 'Please act as a professional verilog designer. Implement a pulse detection circuit that detects 0-1-0 pattern. Module name: pulse_detect'),
    ('JC_counter', 'Please act as a professional verilog designer. Implement a 64-bit Johnson counter. Module name: JC_counter'),
    ('accu', 'Please act as a professional verilog designer. Implement a module to accumulate 4 serial 8-bit inputs and output their 10-bit sum. Module name: accu'),
    ('signal_generator', 'Please act as a professional verilog designer. Implement a triangle wave signal generator with 5-bit output. Module name: signal_generator'),
]

# PHASE 1: Retrieval only (BGE-M3)
print("=== PHASE 1: RETRIEVAL ===")
print("Loading BGE-M3...")
ret_tok = AutoTokenizer.from_pretrained(BGE, cache_dir=CACHE)
ret_model = AutoModel.from_pretrained(BGE, cache_dir=CACHE).cuda().eval()

def encode(texts):
    all_embs = []
    for i in range(0, len(texts), 32):
        batch = texts[i:i+32]
        inputs = ret_tok(batch, padding=True, truncation=True,
                        max_length=256, return_tensors='pt').to('cuda')
        with torch.no_grad():
            out = ret_model(**inputs)
        embs = out.last_hidden_state[:,0,:].float()
        embs = torch.nn.functional.normalize(embs, p=2, dim=1)
        all_embs.append(embs.cpu().numpy())
    return np.concatenate(all_embs, axis=0)

chunks, sources = [], []
with open(EXAMPLE_KB, encoding='utf-8-sig') as f:
    reader = csv.reader(f); next(reader)
    for row in reader:
        if row and len(row[0].strip()) > 30:
            chunks.append(row[0].strip()); sources.append('example')
with open(CLEAN_KB, encoding='utf-8-sig') as f:
    reader = csv.reader(f); next(reader)
    for row in reader:
        if row and len(row[0].strip()) > 30:
            chunks.append(row[0].strip()); sources.append('knowledge')

print(f"Clean KB: {len(chunks)} chunks. Encoding...")
chunk_embs = encode(chunks)

prompts = {}
for design_name, query in target_designs:
    q_emb = encode([query])
    scores = np.dot(chunk_embs, q_emb.T).squeeze()
    ranked = sorted(enumerate(scores), key=lambda x: -x[1])
    examples, knowledge = [], []
    for idx, score in ranked:
        if sources[idx] == 'example' and len(examples) < 2:
            examples.append((chunks[idx], float(score)))
        elif sources[idx] == 'knowledge' and len(knowledge) < 3:
            knowledge.append((chunks[idx], float(score)))
        if len(examples) >= 2 and len(knowledge) >= 3:
            break

    parts = [query, "\nYou can refer these documents:"]
    for i, (ex, sc) in enumerate(examples, 1):
        parts.append(f"\n[Example Chunk {i}]\n{ex[:400]}")
    for i, (kn, sc) in enumerate(knowledge, 1):
        parts.append(f"\n[Knowledge Chunk {i}]\n{kn[:200]}")
    parts.append("\nGive me the complete Verilog code:\n```verilog")
    prompts[design_name] = "\n".join(parts)

    print(f"  {design_name}: top_example_score={examples[0][1]:.4f}, top_knowledge_score={knowledge[0][1]:.4f}")
    print(f"    Example: {examples[0][0][:80]}...")

# Free BGE-M3 from GPU before loading CodeLlama
del ret_model, chunk_embs
torch.cuda.empty_cache()
print("\nBGE-M3 freed from GPU.")

# PHASE 2: Generation (CodeLlama)
print("\n=== PHASE 2: GENERATION ===")
print("Loading CodeLlama...")
tokenizer = AutoTokenizer.from_pretrained(MODEL)
model = AutoModelForCausalLM.from_pretrained(MODEL, torch_dtype=torch.float16, device_map='auto')
model.eval()
print("CodeLlama loaded.")

results = []
for design_name, query in target_designs:
    print(f"\nGenerating for {design_name}...")
    prompt = prompts[design_name]

    inputs = tokenizer(prompt, return_tensors='pt', truncation=True,
                      max_length=3000).to(model.device)
    with torch.no_grad():
        output = model.generate(**inputs, max_new_tokens=500, do_sample=False,
                               pad_token_id=tokenizer.eos_token_id)
    generated = tokenizer.decode(output[0][inputs['input_ids'].shape[1]:],
                                skip_special_tokens=True)
    if '```' in generated:
        generated = generated.split('```')[0]

    outfile = f'/work/ececis_research/autovcoder/clean_gen_{design_name}.v'
    with open(outfile, 'w') as f:
        f.write(generated)

    print(f"  Saved to {outfile}")
    print(f"  Preview: {generated[:150]}")
    results.append({'design': design_name, 'generated': generated})

with open('/work/ececis_research/autovcoder/clean_generation_results.json', 'w') as f:
    json.dump(results, f, indent=2)
print("\nAll clean generation results saved.")
