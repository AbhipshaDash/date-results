"""
build_fv_pairs.py — F(V) retriever training pair generation.

Faithfully implements AutoVCoder Section III-C:
  For each problem P and chunk C:
    - Generate V without C (baseline), compute F(V)
    - Generate Vi with C, compute F(Vi)
    - If F(Vi) > F(V): positive pair (P, C)
    - Else: negative pair

Uses the full 22,558 synthetic problems from fine_tune_dataset.jsonl.
Samples N_PROBLEMS problems and N_CHUNKS chunks per problem for tractability.
"""
import os, json, csv, random, subprocess, tempfile, torch
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
from tqdm import tqdm
from collections import defaultdict

BASE       = "/work/ececis_research/autovcoder"
MODEL_PATH = f"{BASE}/downloads/models/models--codellama--CodeLlama-7b-hf/snapshots/6c284d1468fe6c413cf56183e69b194dcfa27fe6"
DS_PATH    = f"{BASE}/AutoVCoder/data/second_round/dataset/fine_tune_dataset.jsonl"
KNOW_CSV   = f"{BASE}/AutoVCoder/data/rag/knowledge.csv"
EXAM_CSV   = f"{BASE}/AutoVCoder/data/rag/example.csv"
OUT_DIR    = f"{BASE}/AutoVCoder/src/rag/train/fv_data"
os.makedirs(OUT_DIR, exist_ok=True)

# ── Config ─────────────────────────────────────────────────────────────────
N_PROBLEMS         = 500   # sample 500 problems from 22K (paper used all ~22K)
N_KNOWLEDGE_SAMPLE = 20    # chunks sampled from knowledge.csv per problem
N_EXAMPLE_SAMPLE   = 10    # chunks sampled from example.csv per problem
MAX_NEW_TOKENS     = 256
SEED               = 42
random.seed(SEED)

# ── Load model ─────────────────────────────────────────────────────────────
print(f"Loading model with 8-bit quantization...")
bnb = BitsAndBytesConfig(load_in_8bit=True)
tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH)
tokenizer.pad_token = tokenizer.eos_token
model = AutoModelForCausalLM.from_pretrained(
    MODEL_PATH, quantization_config=bnb, device_map="auto")
model.eval()
print("Model loaded.")

# ── Load synthetic problems ────────────────────────────────────────────────
print(f"Loading synthetic problems from {DS_PATH}...")
all_problems = []
with open(DS_PATH) as f:
    for line in f:
        d = json.loads(line)
        # Only use problems that have both verilog_code and testbench
        if d.get("problem") and d.get("verilog_code") and d.get("verilog_testbench"):
            all_problems.append(d)

print(f"Valid problems with code+testbench: {len(all_problems)}")
sampled_problems = random.sample(all_problems, min(N_PROBLEMS, len(all_problems)))
print(f"Sampled: {len(sampled_problems)} problems")

# ── Load chunks ────────────────────────────────────────────────────────────
def load_chunks(csv_path):
    chunks = []
    with open(csv_path, encoding="utf-8-sig", errors="replace") as f:
        for row in csv.DictReader(f):
            c = row.get("Chunk Content","").strip()
            if len(c) > 50:
                chunks.append(c)
    return chunks

knowledge_chunks = load_chunks(KNOW_CSV)
example_chunks   = load_chunks(EXAM_CSV)
print(f"Knowledge chunks: {len(knowledge_chunks)}, Example chunks: {len(example_chunks)}")

# ── F(V) scoring using embedded testbench ─────────────────────────────────
def fv_score(verilog_code, testbench_str):
    """Score using testbench embedded in the dataset."""
    if not verilog_code or "module" not in verilog_code:
        return 0
    with tempfile.TemporaryDirectory() as tmpdir:
        v_file  = os.path.join(tmpdir, "design.v")
        tb_file = os.path.join(tmpdir, "testbench.v")
        sim_out = os.path.join(tmpdir, "sim.vvp")
        with open(v_file,  "w") as f: f.write(verilog_code)
        with open(tb_file, "w") as f: f.write(testbench_str)
        # Syntax check via compile
        r = subprocess.run(
            ["iverilog", "-g2012", "-o", sim_out, v_file, tb_file],
            capture_output=True, text=True, timeout=30)
        if r.returncode != 0:
            return 0
        # Functionality check
        r = subprocess.run(
            ["vvp", sim_out], capture_output=True, text=True, timeout=30)
        out = r.stdout + r.stderr
        if "Test is OK" in out or "Your Design Passed" in out or "PASS" in out.upper():
            return 2
        return 1

# ── Generation ─────────────────────────────────────────────────────────────
def generate_verilog(problem, chunk=None):
    if chunk:
        prompt = (f"Please act as a professional verilog designer.\n\n"
                  f"{problem}\n\n"
                  f"You can refer these documents:\n{chunk}\n\n"
                  f"Give me the complete code.")
    else:
        prompt = (f"Please act as a professional verilog designer.\n\n"
                  f"{problem}\n\n"
                  f"Give me the complete code.")

    inputs = tokenizer(prompt, return_tensors="pt",
                      truncation=True, max_length=2048).to(model.device)
    with torch.no_grad():
        out = model.generate(
            **inputs,
            max_new_tokens=MAX_NEW_TOKENS,
            do_sample=True,
            temperature=0.8,
            top_p=0.95,
            repetition_penalty=1.1,
            pad_token_id=tokenizer.eos_token_id,
        )
    generated = tokenizer.decode(
        out[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True)
    if "module" in generated and "endmodule" in generated:
        start = generated.find("module")
        end   = generated.rfind("endmodule") + len("endmodule")
        return generated[start:end]
    return generated

# ── Main loop ──────────────────────────────────────────────────────────────
all_pairs = []
stats = {"pos_k":0, "pos_e":0, "neg_k":0, "neg_e":0}

progress = tqdm(sampled_problems, desc="Problems")
for prob_data in progress:
    problem   = prob_data["problem"].strip()
    testbench = prob_data["verilog_testbench"]

    # Baseline: generate without chunk
    baseline_v  = generate_verilog(problem)
    fv_baseline = fv_score(baseline_v, testbench)
    progress.set_postfix({"fv_base": fv_baseline, "pairs": len(all_pairs)})

    # Sample chunks
    k_sample = random.sample(knowledge_chunks, min(N_KNOWLEDGE_SAMPLE, len(knowledge_chunks)))
    e_sample = random.sample(example_chunks,   min(N_EXAMPLE_SAMPLE,   len(example_chunks)))

    for chunk_type, chunk_list in [("knowledge", k_sample), ("example", e_sample)]:
        for chunk in chunk_list:
            vi      = generate_verilog(problem, chunk)
            fv_i    = fv_score(vi, testbench)
            label   = "pos" if fv_i > fv_baseline else "neg"
            key = f"pos_{chunk_type[0]}" if label == "pos" else f"neg_{chunk_type[0]}"
            stats[key] += 1
            all_pairs.append({
                "query": problem, "chunk": chunk,
                "chunk_type": chunk_type, "label": label,
                "fv_base": fv_baseline, "fv_with": fv_i,
            })

print(f"\nTotal pairs: {len(all_pairs)}")
print(f"Stats: {stats}")
if stats['pos_k'] + stats['neg_k'] > 0:
    print(f"Positive rate (knowledge): {stats['pos_k']/(stats['pos_k']+stats['neg_k'])*100:.1f}%")
if stats['pos_e'] + stats['neg_e'] > 0:
    print(f"Positive rate (example):   {stats['pos_e']/(stats['pos_e']+stats['neg_e'])*100:.1f}%")

# Save raw
raw_path = os.path.join(OUT_DIR, "fv_pairs_raw.jsonl")
with open(raw_path, "w") as f:
    for p in all_pairs:
        f.write(json.dumps(p) + "\n")
print(f"Saved raw pairs to {raw_path}")

# Build contrastive format
by_query = defaultdict(lambda: {"pos":[], "neg":[]})
for p in all_pairs:
    key = (p["query"], p["chunk_type"])
    by_query[key][p["label"]].append(p["chunk"])

formatted = []
for (query, ctype), pn in by_query.items():
    if not pn["pos"] or not pn["neg"]: continue
    for pos in pn["pos"]:
        neg_sample = random.sample(pn["neg"], min(7, len(pn["neg"])))
        formatted.append({"query": query, "pos": [pos], "neg": neg_sample})

random.shuffle(formatted)
split = int(len(formatted) * 0.9)
train_pairs = formatted[:split]
val_pairs   = formatted[split:]

with open(os.path.join(OUT_DIR, "train.jsonl"), "w") as f:
    for p in train_pairs: f.write(json.dumps(p) + "\n")
with open(os.path.join(OUT_DIR, "val.jsonl"), "w") as f:
    for p in val_pairs:   f.write(json.dumps(p) + "\n")

print(f"Train: {len(train_pairs)} pairs")
print(f"Val:   {len(val_pairs)} pairs")
print("Done.")
