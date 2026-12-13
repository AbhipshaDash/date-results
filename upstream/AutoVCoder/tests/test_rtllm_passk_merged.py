import os
os.environ["CUDA_VISIBLE_DEVICES"] = "0"

import re
import csv
import json
import math
import argparse
import tempfile
import subprocess
from pathlib import Path

import torch
import transformers
from tqdm import tqdm
from pyverilog.vparser.parser import parse
from transformers import AutoModelForCausalLM, AutoTokenizer


def load_model(model_path):
    print(f"[INFO] Loading merged model from: {model_path}")
    model = AutoModelForCausalLM.from_pretrained(
        model_path,
        load_in_8bit=False,
        torch_dtype=torch.float16,
        device_map="auto",
    )
    tokenizer = AutoTokenizer.from_pretrained(model_path)
    tokenizer.pad_token = tokenizer.eos_token
    model.eval()
    return model, tokenizer


def fetch_task_prompt(task):
    with open(task / "design_description.txt", "r") as f:
        return f.read()


def generate_batch(prompts, model, tokenizer, max_new_tokens, temperature, top_p):
    inputs = tokenizer(
        prompts,
        return_tensors="pt",
        padding=True,
        add_special_tokens=True,
        return_attention_mask=True,
    )

    input_ids = inputs["input_ids"].to("cuda")
    attention_mask = inputs["attention_mask"].to("cuda")

    generation_config = transformers.GenerationConfig(
        do_sample=True,
        temperature=temperature,
        top_p=top_p,
        max_new_tokens=max_new_tokens,
    )

    with torch.no_grad():
        outputs = model.generate(
            input_ids=input_ids,
            attention_mask=attention_mask,
            generation_config=generation_config,
            pad_token_id=tokenizer.eos_token_id,
        )

    completions = []
    for i in range(len(input_ids)):
        text = tokenizer.decode(
            outputs[i][len(input_ids[i]):],
            skip_special_tokens=True,
        ).strip()
        completions.append(text)
    return completions


def extract_verilog(text):
    text = text.replace("Module", "module")

    phrase = "Give me the complete code."
    idx = text.find(phrase)
    if idx != -1:
        text = text[idx + len(phrase):]

    start = re.search(r"\bmodule\b", text)
    if not start:
        return ""

    code = text[start.start():]

    # If the model starts writing its own testbench after the design, cut it away.
    cut_patterns = [
        r"\n\s*/\*+\s*(Example\s+)?[Tt]estbench",
        r"\n\s*//\s*(Example\s+)?[Tt]estbench",
        r"\n\s*module\s+\w*(testbench|tb|test_bench|_test)\b",
    ]

    first_cut = None
    for pat in cut_patterns:
        m = re.search(pat, code, flags=re.IGNORECASE | re.DOTALL)
        if m:
            if first_cut is None or m.start() < first_cut:
                first_cut = m.start()

    if first_cut is not None:
        code = code[:first_cut]

    # Keep through the last endmodule in the remaining design code.
    end_positions = [m.end() for m in re.finditer(r"\bendmodule\b", code)]
    if not end_positions:
        return ""

    return code[:end_positions[-1]].strip()


def syntactic_analyse(verilog_code):
    if not verilog_code.strip():
        return False, "no_module_extracted"

    with tempfile.NamedTemporaryFile(mode="w+", suffix=".v", delete=False) as tmp:
        tmp.write(verilog_code)
        tmp_name = tmp.name

    try:
        parse([tmp_name])
        return True, "syntax_pass"
    except Exception as e:
        return False, str(e).replace("\n", " ")[:500]
    finally:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass


def functionality_analyse(task, verilog_code):
    testbench_path = task / "testbench.v"
    tmp_v = task / "__autovcoder_tmp_candidate.v"
    sim = task / "__autovcoder_tmp_sim"

    try:
        with open(testbench_path, "r") as f:
            tb = f.read()

        with open(tmp_v, "w") as f:
            f.write(verilog_code)
            f.write("\n\n")
            f.write(tb)

        compile_cmd = ["iverilog", "-g2012", "-o", str(sim.name), str(tmp_v.name)]
        comp = subprocess.run(
            compile_cmd,
            cwd=str(task),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=30,
        )

        if comp.returncode != 0:
            return False, "compile_failed: " + comp.stderr.replace("\n", " ")[:500]

        run = subprocess.run(
            ["vvp", str(sim.name), "-lxt2"],
            cwd=str(task),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=30,
        )

        if run.returncode != 0:
            return False, "sim_failed: " + run.stderr.replace("\n", " ")[:500]

        passed = "Your Design Passed" in run.stdout
        return passed, run.stdout.replace("\n", " ")[:500]

    except Exception as e:
        return False, "exception: " + str(e).replace("\n", " ")[:500]

    finally:
        for p in [tmp_v, sim]:
            try:
                if p.exists():
                    p.unlink()
            except OSError:
                pass


def pass_at_k(n, c, k):
    if n < k:
        return None
    if c == 0:
        return 0.0
    if n - c < k:
        return 1.0
    return 1.0 - (math.comb(n - c, k) / math.comb(n, k))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model_path", required=True)
    parser.add_argument("--model_name", default="codellama_round2_merged")
    parser.add_argument("--n", type=int, default=10)
    parser.add_argument("--k_values", default="1,5")
    parser.add_argument("--temperature", type=float, default=0.8)
    parser.add_argument("--top_p", type=float, default=0.95)
    parser.add_argument("--max_new_tokens", type=int, default=2048)
    parser.add_argument("--batch_size", type=int, default=2)
    parser.add_argument("--task_limit", type=int, default=0)
    args = parser.parse_args()

    k_values = [int(x) for x in args.k_values.split(",")]

    os.makedirs("results", exist_ok=True)
    model, tokenizer = load_model(args.model_path)

    base_path = Path("rtllm")
    tasks = sorted([p for p in base_path.iterdir() if p.is_dir()])
    if args.task_limit > 0:
        tasks = tasks[:args.task_limit]

    detailed_csv = Path("results") / f"{args.model_name}_rtllm_passk_detailed.csv"
    summary_csv = Path("results") / f"{args.model_name}_rtllm_passk_summary.csv"
    summary_json = Path("results") / f"{args.model_name}_rtllm_passk_summary.json"

    all_summary = []
    all_details = []

    print(f"[INFO] Tasks: {len(tasks)}")
    print(f"[INFO] n={args.n}, k={k_values}, temperature={args.temperature}, top_p={args.top_p}, max_new_tokens={args.max_new_tokens}")

    for task in tqdm(tasks, desc="RTLLM tasks"):
        prompt = fetch_task_prompt(task)

        raw_outputs = []
        repeated_prompts = [prompt] * args.n

        for i in range(0, args.n, args.batch_size):
            batch = repeated_prompts[i:i + args.batch_size]
            raw_outputs.extend(
                generate_batch(
                    batch,
                    model,
                    tokenizer,
                    args.max_new_tokens,
                    args.temperature,
                    args.top_p,
                )
            )

        syntax_flags = []
        function_flags = []

        for sample_id, raw in enumerate(raw_outputs):
            verilog_code = extract_verilog(raw)

            syn_ok, syn_msg = syntactic_analyse(verilog_code)
            if syn_ok:
                func_ok, func_msg = functionality_analyse(task, verilog_code)
            else:
                func_ok, func_msg = False, "skipped_functionality_due_to_syntax_fail"

            syntax_flags.append(bool(syn_ok))
            function_flags.append(bool(func_ok))

            all_details.append({
                "task": task.name,
                "sample_id": sample_id,
                "syntax_pass": bool(syn_ok),
                "function_pass": bool(func_ok),
                "syntax_msg": syn_msg,
                "function_msg": func_msg,
                "verilog_code": verilog_code,
                "raw_output": raw,
            })

        syn_c = sum(syntax_flags)
        func_c = sum(function_flags)

        row = {
            "task": task.name,
            "n": args.n,
            "syntax_correct_count": syn_c,
            "function_correct_count": func_c,
        }

        for k in k_values:
            row[f"syntax_pass@{k}"] = pass_at_k(args.n, syn_c, k)
            row[f"function_pass@{k}"] = pass_at_k(args.n, func_c, k)

        all_summary.append(row)

        print(
            f"[TASK] {task.name}: syntax {syn_c}/{args.n}, function {func_c}/{args.n}, "
            + ", ".join([f"syn@{k}={row[f'syntax_pass@{k}']:.3f}, func@{k}={row[f'function_pass@{k}']:.3f}" for k in k_values])
        )

    # Write detailed CSV.
    with open(detailed_csv, "w", newline="") as f:
        fieldnames = [
            "task", "sample_id", "syntax_pass", "function_pass",
            "syntax_msg", "function_msg", "verilog_code", "raw_output"
        ]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in all_details:
            writer.writerow(r)

    # Write summary CSV.
    with open(summary_csv, "w", newline="") as f:
        fieldnames = list(all_summary[0].keys()) if all_summary else []
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in all_summary:
            writer.writerow(r)

    # Aggregate averages.
    aggregate = {
        "model_name": args.model_name,
        "num_tasks": len(tasks),
        "n": args.n,
        "temperature": args.temperature,
        "top_p": args.top_p,
        "max_new_tokens": args.max_new_tokens,
    }

    for k in k_values:
        aggregate[f"avg_syntax_pass@{k}"] = sum(r[f"syntax_pass@{k}"] for r in all_summary) / len(all_summary)
        aggregate[f"avg_function_pass@{k}"] = sum(r[f"function_pass@{k}"] for r in all_summary) / len(all_summary)

    with open(summary_json, "w") as f:
        json.dump({"aggregate": aggregate, "per_task": all_summary}, f, indent=2)

    print("\n=== RTLLM PASS@K SUMMARY ===")
    for k in k_values:
        print(f"Syntax pass@{k}:   {aggregate[f'avg_syntax_pass@{k}']*100:.1f}%")
        print(f"Function pass@{k}: {aggregate[f'avg_function_pass@{k}']*100:.1f}%")

    print(f"\n[WROTE] {summary_csv}")
    print(f"[WROTE] {detailed_csv}")
    print(f"[WROTE] {summary_json}")


if __name__ == "__main__":
    main()
