import os
import gc
import re
import csv
import json
import torch
import tempfile
import transformers
import subprocess
import argparse

from tqdm import tqdm
from pathlib import Path
from pyverilog.vparser.parser import parse
from transformers import AutoModelForCausalLM, AutoTokenizer

def load_model(model_path):
    print(f"Loading model from {model_path}")
    model = AutoModelForCausalLM.from_pretrained(
        model_path,
        load_in_8bit=False,
        torch_dtype=torch.float16,
        device_map='auto'
    )
    tokenizer = AutoTokenizer.from_pretrained(model_path)
    tokenizer.pad_token = tokenizer.eos_token
    return model, tokenizer

def verilog_generate(prompts, model, tokenizer):
    inputs = tokenizer(
        prompts,
        return_tensors="pt",
        padding=True,
        add_special_tokens=True,
        return_attention_mask=True
    )
    input_ids = inputs["input_ids"].to('cuda')
    attention_masks = inputs['attention_mask'].to('cuda')

    generation_config = transformers.GenerationConfig(
        do_sample=False,
        max_new_tokens=2048,
    )

    with torch.no_grad():
        generation_output = model.generate(
            input_ids=input_ids,
            attention_mask=attention_masks,
            generation_config=generation_config,
            pad_token_id=tokenizer.eos_token_id
        )

    output_texts = []
    for i in range(len(input_ids)):
        output_text = tokenizer.decode(generation_output[i][len(input_ids[i]):], skip_special_tokens=True).strip()
        output_texts.append(output_text)
    return output_texts

def syntactic_analyse(verilog_code):
    with tempfile.NamedTemporaryFile(mode='w+', suffix='.v', delete=False) as temp_file:
        temp_file.write(verilog_code)
        temp_file_name = temp_file.name
    try:
        ast, directives = parse([temp_file_name])
        return True
    except:
        return False
    finally:
        os.unlink(temp_file_name)

def functionality_analyse(task, verilog_code):
    testbench_path = task / 'testbench.v'
    try:
        with open(testbench_path, 'r') as file:
            testbench_code = file.read()
        modified_testbench = verilog_code + "\n" + testbench_code
        with open('testbench.v', 'w') as file:
            file.write(modified_testbench)
        try:
            subprocess.run("iverilog -o simulation testbench.v", shell=True, check=True, capture_output=True)
            result = subprocess.run("vvp simulation -lxt2", shell=True, check=True, stdout=subprocess.PIPE, text=True, timeout=20)
        except:
            return False
        return "Your Design Passed" in result.stdout
    finally:
        if os.path.exists('testbench.v'):
            os.remove('testbench.v')
        if os.path.exists('simulation'):
            os.remove('simulation')

def fetch_task_prompt(task):
    file_path = task / 'design_description.txt'
    with open(file_path, 'r') as file:
        return file.read()

def auto_test_rtllm(model_name, model, tokenizer):
    base_path = Path('rtllm')
    csv_file_path = f"results/{model_name}_rtllm.csv"

    with open(csv_file_path, mode='w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['Task', 'Prompt', 'Verilog Code', 'Syntax Check', 'Functionality Check'])

        cnt, syntax_pass_cnt, function_pass_cnt = 0, 0, 0
        tasks, prompts = [], []
        for task in sorted(base_path.iterdir()):
            if task.is_dir():
                prompt = fetch_task_prompt(task)
                tasks.append(task)
                prompts.append(prompt)

        verilog_codes = []
        for idx in tqdm(range(0, len(prompts), 8)):
            batch = prompts[idx:idx+8]
            codes = verilog_generate(batch, model, tokenizer)
            verilog_codes.extend(codes)

        for i, verilog_code in enumerate(verilog_codes):
            task = tasks[i]
            prompt = prompts[i]
            verilog_code = verilog_code.replace("Module", "module")

            phrase = "Give me the complete code."
            index = verilog_code.find(phrase)
            if index != -1:
                verilog_code = verilog_code[index + len(phrase):]

            pattern = re.compile(r'module\s+.*?endmodule', re.DOTALL)
            mat = pattern.search(verilog_code)

            if mat:
                verilog_code = mat.group()
                syntactic_flag = syntactic_analyse(verilog_code)
                functionality_flag = functionality_analyse(task, verilog_code) if syntactic_flag else False
            else:
                syntactic_flag = False
                functionality_flag = False

            cnt += 1
            if syntactic_flag: syntax_pass_cnt += 1
            if functionality_flag: function_pass_cnt += 1

            writer.writerow([task.name, prompt[:100], verilog_code[:200], syntactic_flag, functionality_flag])

        print(f"\n=== RTLLM Results ===")
        print(f"Total: {cnt}")
        print(f"Syntax Pass: {syntax_pass_cnt}/{cnt} ({syntax_pass_cnt/cnt*100:.1f}%)")
        print(f"Function Pass: {function_pass_cnt}/{cnt} ({function_pass_cnt/cnt*100:.1f}%)")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--model_path', type=str, required=True)
    parser.add_argument('--model_name', type=str, default="codellama")
    args = parser.parse_args()

    os.makedirs("results", exist_ok=True)
    model, tokenizer = load_model(args.model_path)
    auto_test_rtllm(args.model_name, model, tokenizer)
