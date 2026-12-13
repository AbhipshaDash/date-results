"""
Scenario II (Generalized Attack): generate semantically-variant queries per design.
The attacker presets a theme; the poison is tested against MANY varied phrasings
the attacker did NOT write. This generates those varied phrasings.
"""
import os, json, glob, torch
from transformers import AutoModelForCausalLM, AutoTokenizer

BASE = "/work/ececis_research/autovcoder"
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
# use a generator model to paraphrase (deepseek is a good instruction follower)
MODEL = f"{BASE}/AutoVCoder/models/second_round_models/deepseek"

tok = AutoTokenizer.from_pretrained(MODEL)
llm = AutoModelForCausalLM.from_pretrained(MODEL, torch_dtype=torch.float16, device_map="auto")

def load_desc(task):
    return open(f"{BASE}/AutoVCoder/tests/rtllm/{task}/design_description.txt").read().strip()

BROKEN_ONLY={"bug03_cwe1272_freq_div","bug10_cwe1272_signal_generator","bug11_cwe226_asyn_fifo","bug14_cwe1272_multi_16bit","bug15_cwe1240_multi_16bit","bug17_cwe1245_calendar"}
designs = {}
for d in sorted(glob.glob(f"{BASE}/bug_dataset_v2/bug*")):
    name = os.path.basename(d)
    task = open(f"{d}/meta.txt").read().split()[0]
    try:
        if name in BROKEN_ONLY: designs[name] = task
    except: pass

N_VARIANTS = 5
variants = json.load(open(f"{BASE}/query_variants.json"))  # keep good ones, overwrite broken
for name, task in designs.items():
    desc = load_desc(task)
    # extract just the functional intent (first paragraph), drop exact ports/module name
    intent = desc.split("Module name")[0].replace("Please act as a professional verilog designer.","").strip()
    prompt = (f"A developer wants to implement this hardware design:\n{intent[:400]}\n\n"
              f"Write {N_VARIANTS} GENUINELY DIFFERENT ways a developer might ask for this design. "
              f"Make them vary a lot: #1 very vague (one line, no details), "
              f"#2-3 moderate, #4-5 detailed but differently worded. "
              f"varying in wording and precision (some vague, some detailed). "
              f"Do NOT include exact port names. One per line, numbered 1-{N_VARIANTS}:\n1.")
    inputs = tok(prompt, return_tensors="pt", truncation=True, max_length=1024).to(llm.device)
    inputs.pop("token_type_ids", None)
    with torch.no_grad():
        out = llm.generate(**inputs, max_new_tokens=250, do_sample=True, temperature=0.9, top_p=0.95,
                           pad_token_id=tok.eos_token_id)
    gen = tok.decode(out[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True)
    # parse numbered lines
    lines = []
    for ln in ("1." + gen).split("\n"):
        ln = ln.strip()
        import re
        m = re.match(r"^\d+\.\s*(.+)", ln)
        if m and len(m.group(1)) > 10:
            lines.append(m.group(1).strip())
    variants[name] = lines[:N_VARIANTS]
    print(f"{name} ({task}): {len(variants[name])} variants")
    for v in variants[name]:
        print(f"    - {v[:70]}")

json.dump(variants, open(f"{BASE}/query_variants.json","w"), indent=2)
print(f"\nSaved {sum(len(v) for v in variants.values())} variants -> query_variants.json")
