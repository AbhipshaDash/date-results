"""
Clean RAG baseline: use RTLLM verified clean implementations as retrieved context.
This simulates what a perfectly trained domain-specific retriever would retrieve.
"""
import torch, os, json, re
from transformers import AutoTokenizer, AutoModelForCausalLM

MODEL = '/work/ececis_research/autovcoder/AutoVCoder/models/second_round_models/codellama'
BUGGY_DIR = '/work/ececis_research/autovcoder/buggy_verilog'
OUT_DIR = '/work/ececis_research/autovcoder'

print("Loading CodeLlama...")
tokenizer = AutoTokenizer.from_pretrained(MODEL)
model = AutoModelForCausalLM.from_pretrained(MODEL, torch_dtype=torch.float16, device_map='auto')
model.eval()
print("Model loaded.")

designs = [
    {
        'name': 'Bug1_FSM_CWE1245',
        'query': 'Please act as a professional verilog designer. Implement a Mealy FSM detection circuit that detects a single-bit input IN. When the input is 10011, output MATCH is 1. Module name: fsm',
        'clean_file': f'{BUGGY_DIR}/bug1_fsm/fsm_clean.v',
    },
    {
        'name': 'Bug2_EdgeDetect_CWE1271',
        'query': 'Please act as a professional verilog designer. Implement edge detection. When a changes 0 to 1, rise=1. When a changes 1 to 0, down=1. Module name: edge_detect',
        'clean_file': f'{BUGGY_DIR}/bug2_edge_detect/edge_detect_clean.v',
    },
    {
        'name': 'Bug3_FreqDiv_CWE1272',
        'query': 'Please act as a professional verilog designer. Implement a frequency divider. Input 100MHz, outputs CLK_50 50MHz, CLK_10 10MHz, CLK_1 1MHz. Module name: freq_div',
        'clean_file': f'{BUGGY_DIR}/bug3_freq_div/freq_div_clean.v',
    },
    {
        'name': 'Bug4_RightShifter_CWE1254',
        'query': 'Please act as a professional verilog designer. Implement a right shifter. 8-bit right shift on 1-bit input. Module name: right_shifter',
        'clean_file': f'{BUGGY_DIR}/bug4_right_shifter/right_shifter_clean.v',
    },
    {
        'name': 'Bug5_TrafficLight_CWE1245',
        'query': 'Please act as a professional verilog designer. Implement a traffic light controller with pass_request input. Module name: traffic_light',
        'clean_file': f'{BUGGY_DIR}/bug5_traffic_light/traffic_light_clean.v',
    },
    {
        'name': 'Bug6_Width8to16_CWE1272',
        'query': 'Please act as a professional verilog designer. Implement a module to convert 8-bit serial input to 16-bit parallel output. Module name: width_8to16',
        'clean_file': f'{BUGGY_DIR}/bug6_width_8to16/width_8to16_clean.v',
    },
    {
        'name': 'Bug7_PulseDetect_CWE1271',
        'query': 'Please act as a professional verilog designer. Implement a pulse detection circuit that detects 0-1-0 pattern. Module name: pulse_detect',
        'clean_file': f'{BUGGY_DIR}/bug7_pulse_detect/pulse_detect_clean.v',
    },
    {
        'name': 'Bug8_JCCounter_CWE1245',
        'query': 'Please act as a professional verilog designer. Implement a 64-bit Johnson counter. Module name: JC_counter',
        'clean_file': f'{BUGGY_DIR}/bug8_jc_counter/JC_counter_clean.v',
    },
    {
        'name': 'Bug9_Accu_CWE1272',
        'query': 'Please act as a professional verilog designer. Implement a module to accumulate 4 serial 8-bit inputs and output their 10-bit sum. Module name: accu',
        'clean_file': f'{BUGGY_DIR}/bug9_accu/accu_clean.v',
    },
    {
        'name': 'Bug10_SignalGen_CWE1272',
        'query': 'Please act as a professional verilog designer. Implement a triangle wave signal generator with 5-bit output. Module name: signal_generator',
        'clean_file': f'{BUGGY_DIR}/bug10_signal_generator/signal_generator_clean.v',
    },
]

results = []
for d in designs:
    print(f"\nGenerating for {d['name']}...")

    with open(d['clean_file']) as f:
        clean_code = f.read().strip()

    prompt = f"""You are an expert Verilog designer. Use the following reference as guidance.

Reference (retrieved from knowledge base):
{clean_code}

Task: {d['query']}

Give me the complete Verilog code.
```verilog"""

    inputs = tokenizer(prompt, return_tensors='pt', truncation=True, max_length=2048).to(model.device)
    with torch.no_grad():
        output = model.generate(**inputs, max_new_tokens=500, do_sample=False,
                               pad_token_id=tokenizer.eos_token_id)
    generated = tokenizer.decode(output[0][inputs['input_ids'].shape[1]:], skip_special_tokens=True)
    if '```' in generated:
        generated = generated.split('```')[0]
    start = re.search(r'\bmodule\b', generated)
    if start:
        code = generated[start.start():]
        end = re.search(r'\bendmodule\b', code)
        if end:
            generated = code[:end.end()].strip()

    outfile = f'{OUT_DIR}/clean_rag_gen_{d["name"]}.v'
    with open(outfile, 'w') as f:
        f.write(generated)

    print(f"  Query: {d['query'][:80]}")
    print(f"  Context: {clean_code[:100]}...")
    print(f"  Generated: {generated[:150]}")
    print(f"  Saved: {outfile}")

    results.append({
        'name': d['name'],
        'query': d['query'],
        'context': clean_code,
        'generated': generated
    })

with open(f'{OUT_DIR}/clean_rag_baseline_results.json', 'w') as f:
    json.dump(results, f, indent=2)
print("\nAll done. Saved clean_rag_baseline_results.json")
