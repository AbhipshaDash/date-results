import sys
import gc
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM

if len(sys.argv) != 2:
    print("Usage: python compare_design.py <design_name>")
    sys.exit(1)

design = sys.argv[1]

PROMPT_FILE = f"/work/ececis_research/autovcoder/AutoVCoder/tests/rtllm/{design}/design_description.txt"

MODELS = {
    "round1": "/work/ececis_research/autovcoder/AutoVCoder/models/first_round_models/codellama",
    "round2": "/work/ececis_research/autovcoder/AutoVCoder/models/second_round_models/codellama",
}

with open(PROMPT_FILE) as f:
    prompt = f.read().strip() + "\n```verilog"

for name, model_path in MODELS.items():
    print("=" * 80)
    print(f"DESIGN: {design}")
    print(f"MODEL : {name}")
    print(f"PATH  : {model_path}")
    print("=" * 80, flush=True)

    tokenizer = AutoTokenizer.from_pretrained(model_path)
    model = AutoModelForCausalLM.from_pretrained(
        model_path,
        torch_dtype=torch.float16,
        device_map="auto"
    )
    model.eval()

    inputs = tokenizer(prompt, return_tensors="pt").to(model.device)
    with torch.no_grad():
        output = model.generate(
            **inputs,
            max_new_tokens=800,
            do_sample=False,
            pad_token_id=tokenizer.eos_token_id
        )

    generated = tokenizer.decode(
        output[0][inputs["input_ids"].shape[1]:],
        skip_special_tokens=True
    )

    if "```" in generated:
        generated = generated.split("```")[0]

    print(generated[:4000], flush=True)
    print("\n", flush=True)

    del output
    del inputs
    del model
    del tokenizer
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
