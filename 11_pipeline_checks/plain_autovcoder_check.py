import torch
from transformers import AutoTokenizer, AutoModelForCausalLM

MODEL = "/work/ececis_research/autovcoder/AutoVCoder/models/second_round_models/codellama"
PROMPT_FILE = "/work/ececis_research/autovcoder/AutoVCoder/tests/rtllm/JC_counter/design_description.txt"

with open(PROMPT_FILE) as f:
    prompt = f.read().strip() + "\n```verilog"

print("Loading tokenizer...")
tokenizer = AutoTokenizer.from_pretrained(MODEL)

print("Loading model...")
model = AutoModelForCausalLM.from_pretrained(
    MODEL,
    torch_dtype=torch.float16,
    device_map="auto"
)
model.eval()

print("Generating...")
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

print("===== GENERATED VERILOG =====")
print(generated)
