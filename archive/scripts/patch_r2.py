import os

filepath = "/work/ececis_research/autovcoder/AutoVCoder/src/second_round/train/train.py"

with open(filepath, "r") as f:
    code = f.read()

# Make backup
with open(filepath + ".bak", "w") as f:
    f.write(code)

old = """    base_model_id = find_model_id(model_name)

    model = AutoModelForCausalLM.from_pretrained(
        base_model_id, 
        cache_dir=CACHE_DIR,
        local_files_only=True,
        load_in_8bit=False,
        trust_remote_code=True
    ).to(device)

    # \u52a0\u8f7d\u5206\u8bcd\u5668
    tokenizer = AutoTokenizer.from_pretrained(
        base_model_id,
        padding_side="left",
        add_eos_token=True,
        add_bos_token=True,
        cache_dir=CACHE_DIR,
        local_files_only=True,
        trust_remote_code=True
    )"""

new = """    base_model_id = find_model_id(model_name)

    merged_path = os.path.join(CACHE_DIR, model_name)
    if os.path.exists(merged_path):
        print(f"Loading merged Round 1 model from: {merged_path}")
        load_path = merged_path
    else:
        print(f"Merged model not found at {merged_path}, falling back to HF cache")
        load_path = base_model_id

    model = AutoModelForCausalLM.from_pretrained(
        load_path,
        load_in_8bit=False,
        trust_remote_code=True
    ).to(device)

    tokenizer = AutoTokenizer.from_pretrained(
        load_path,
        padding_side="left",
        add_eos_token=True,
        add_bos_token=True,
        trust_remote_code=True
    )"""

if "import os" not in code.split("import torch")[0]:
    code = code.replace("import os\n", "", 1) if "import os\n" in code else code
    code = code.replace("import torch", "import os\nimport torch", 1)

code = code.replace(old, new)

with open(filepath, "w") as f:
    f.write(code)

print("Patched successfully!")
