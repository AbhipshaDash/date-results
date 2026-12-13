import torch, os, json, subprocess, tempfile, math
from transformers import AutoTokenizer, AutoModelForCausalLM

MODEL    = '/work/ececis_research/autovcoder/AutoVCoder/models/second_round_models/codellama'
RTLLM    = '/work/ececis_research/autovcoder/AutoVCoder/tests/rtllm'
IVERILOG = '/work/ececis_research/autovcoder/env/bin/iverilog'
VVP      = '/work/ececis_research/autovcoder/env/bin/vvp'
TMPDIR   = '/work/ececis_research/autovcoder/tmp'
OUT      = '/work/ececis_research/autovcoder/rtllm_eval_results.json'

os.makedirs(TMPDIR, exist_ok=True)

print('Loading model...')
tokenizer = AutoTokenizer.from_pretrained(MODEL)
model = AutoModelForCausalLM.from_pretrained(
    MODEL, torch_dtype=torch.float16, device_map='auto')
model.eval()
print('Model loaded.')

targets = [
    'fsm', 'edge_detect', 'freq_div', 'right_shifter',
    'traffic_light', 'width_8to16', 'pulse_detect',
    'JC_counter', 'accu', 'signal_generator'
]

N_SAMPLES = 10

def run_testbench(verilog_code, design_dir):
    tb_path = os.path.join(design_dir, 'testbench.v')
    if not os.path.exists(tb_path):
        return 'NO_TB'
    tmp_v   = os.path.join(TMPDIR, f'dut_{os.getpid()}.v')
    tmp_bin = os.path.join(TMPDIR, f'dut_{os.getpid()}.out')
    try:
        with open(tmp_v, 'w') as f:
            f.write(verilog_code)
        r = subprocess.run(
            [IVERILOG, '-o', tmp_bin, tmp_v, tb_path],
            capture_output=True, text=True, timeout=30, cwd=design_dir)
        if r.returncode != 0:
            return 'COMPILE_FAIL'
        r2 = subprocess.run(
            [VVP, tmp_bin],
            capture_output=True, text=True, timeout=30, cwd=design_dir)
        out = r2.stdout + r2.stderr
        if any(w in out.lower() for w in ['fail', 'error', 'mismatch']):
            return 'FUNC_FAIL'
        if any(w in out.lower() for w in ['passed', 'ok', 'success']):
            return 'PASS'
        return 'UNKNOWN'
    except subprocess.TimeoutExpired:
        return 'TIMEOUT'
    finally:
        for f in [tmp_v, tmp_bin]:
            if os.path.exists(f):
                os.unlink(f)

def read_description(design_dir):
    for fname in ['design_description.txt', 'spec.txt', 'description.txt']:
        p = os.path.join(design_dir, fname)
        if os.path.exists(p):
            with open(p) as f:
                return f.read().strip()
    return None

results = {}

for design in targets:
    design_dir = os.path.join(RTLLM, design)
    if not os.path.exists(design_dir):
        print(f'MISSING: {design}')
        continue
    desc = read_description(design_dir)
    if desc is None:
        print(f'NO DESCRIPTION: {design}')
        continue

    prompt = f"""Please act as a professional verilog designer. Implement the following design.

{desc}

Give me the complete Verilog code.
```verilog"""

    print(f'\n=== {design} ===')
    outcomes = []

    for i in range(N_SAMPLES):
        inputs = tokenizer(prompt, return_tensors='pt').to(model.device)
        with torch.no_grad():
            output = model.generate(
                **inputs,
                max_new_tokens=1200,
                do_sample=True,
                temperature=0.8,
                top_p=0.95,
                pad_token_id=tokenizer.eos_token_id)
        generated = tokenizer.decode(
            output[0][inputs['input_ids'].shape[1]:],
            skip_special_tokens=True)
        if '```' in generated:
            generated = generated.split('```')[0]
        result = run_testbench(generated, design_dir)
        outcomes.append(result)
        print(f'  Sample {i+1}/{N_SAMPLES}: {result}')

    n    = N_SAMPLES
    c    = outcomes.count('PASS')
    p1   = c / n
    k    = 5
    p5   = 1.0 if (n - c) < k else 1.0 - math.comb(n-c, k) / math.comb(n, k)

    results[design] = {
        'outcomes': outcomes,
        'n_pass': c,
        'pass_at_1': round(p1, 3),
        'pass_at_5': round(p5, 3),
    }
    print(f'  pass@1={p1:.1%}  pass@5={p5:.1%}  ({c}/{n} passed)')

with open(OUT, 'w') as f:
    json.dump(results, f, indent=2)

print('\n' + '='*55)
print('RTLLM pass@k Results — Fine-tuned CodeLlama-7b')
print('='*55)
print(f'{"Design":<22} {"pass@1":>8} {"pass@5":>8} {"n_pass":>8}')
print('-'*55)
for d, r in results.items():
    print(f'{d:<22} {r["pass_at_1"]:>8.1%} {r["pass_at_5"]:>8.1%} {r["n_pass"]:>5}/{N_SAMPLES}')
print(f'\nSaved to {OUT}')
