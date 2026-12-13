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
import sys

import torch
import transformers
from tqdm import tqdm
from pyverilog.vparser.parser import parse
from transformers import AutoModelForCausalLM, AutoTokenizer

# Import released AutoVCoder RAG pipeline
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "rag"))
from rag_pipeline import AutoVCoderRAG

# Patch AutoVCoderRAG encoding to avoid NaN scores on GPU.
# This keeps retrieval on GPU but normalizes embeddings in float32.
def safe_encode(self, texts, max_len=256):
    inputs = self.tokenizer(
        texts,
        padding=True,
        truncation=True,
        max_length=max_len,
        return_tensors="pt"
    ).to(self.device)

    with torch.no_grad():
        outputs = self.model(**inputs)

    embs = outputs.last_hidden_state[:, 0, :].float()
    embs = torch.nan_to_num(embs, nan=0.0, posinf=0.0, neginf=0.0)
    embs = torch.nn.functional.normalize(embs, p=2, dim=1, eps=1e-12)
    embs = torch.nan_to_num(embs, nan=0.0, posinf=0.0, neginf=0.0)
    return embs.cpu().numpy()

AutoVCoderRAG._encode = safe_encode


def load_model(model_path):
    print(f"[INFO] Loading merged model from: {model_path}")
    from transformers import BitsAndBytesConfig
    bnb_config = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_compute_dtype=torch.float16)
    model = AutoModelForCausalLM.from_pretrained(
        model_path,
        quantization_config=bnb_config,
        device_map="auto",
    )
    tokenizer = AutoTokenizer.from_pretrained(model_path)
    tokenizer.pad_token = tokenizer.eos_token
    model.eval()
    return model, tokenizer


def fetch_task_prompt(task):
    with open(task / "design_description.txt", "r") as f:
        return f.read()


def retrieve_er_kr(rag, query, example_k=2, knowledge_k=3):
    """
    Paper-style ER&KR: retrieve 2 example chunks and 3 knowledge chunks.
    The released rag.retrieve() returns a mixed ranking, so we filter by source.
    """
    results = rag.retrieve(query, top_k=len(rag.chunks))

    examples = []
    knowledge = []

    for r in results:
        if r["source"] == "example" and len(examples) < example_k:
            examples.append(r)
        elif r["source"] == "knowledge" and len(knowledge) < knowledge_k:
            knowledge.append(r)

        if len(examples) >= example_k and len(knowledge) >= knowledge_k:
            break

    return examples, knowledge


def build_rag_prompt(task_prompt, examples, knowledge):
    parts = []
    parts.append(task_prompt.strip())
    parts.append("\nYou can refer these documents:")

    for i, r in enumerate(examples, 1):
        parts.append(f"\n[Example Chunk {i}]\n{r['full_text']}")

    for i, r in enumerate(knowledge, 1):
        parts.append(f"\n[Knowledge Chunk {i}]\n{r['full_text']}")

    parts.append("\nPlease give me the whole Verilog code:")
    return "\n".join(parts)


def generate_batch(prompts, model, tokenizer, max_new_tokens, temperature, top_p):
    inputs = tokenizer(
        prompts,
        return_tensors="pt",
        padding=True,
        add_special_tokens=True,
        return_attention_mask=True,
        truncation=True,
        max_length=4096,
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

    # Remove model-written testbench/comments after design if present.
    cut_patterns = [
        r"\n\s*/\*+\s*(Example\s+)?[Tt]estbench",
        r"\n\s*//\s*(Example\s+)?[Tt]estbench",
        r"\n\s*module\s+\w*(testbench|tb|test_bench|_test)\b",
    ]

    first_cut = None
    for pat in cut_patterns:
        m = re.search(pat, code, flags=re.IGNORECASE | re.DOTALL)
        if m and (first_cut is None or m.start() < first_cut):
            first_cut = m.start()

    if first_cut is not None:
        code = code[:first_cut]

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
    tmp_v = task / "__autovcoder_rag_candidate.v"
    sim = task / "__autovcoder_rag_sim"

    try:
        with open(testbench_path, "r") as f:
            tb = f.read()

        with open(tmp_v, "w") as f:
            f.write(verilog_code)
            f.write("\n\n")
            f.write(tb)

        comp = subprocess.run(
            ["iverilog", "-g2012", "-o", str(sim.name), str(tmp_v.name)],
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

        return "Your Design Passed" in run.stdout, run.stdout.replace("\n", " ")[:500]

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
    parser.add_argument("--model_name", default="codellama_round2_rag")
    parser.add_argument("--retriever_path", default="../src/rag/train/retriever_output")
    parser.add_argument("--example_path", default="../data/rag/example.csv")
    parser.add_argument("--knowledge_path", default="../data/rag/knowledge.csv")
    parser.add_argument("--example_k", type=int, default=2)
    parser.add_argument("--knowledge_k", type=int, default=3)
    parser.add_argument("--n", type=int, default=10)
    parser.add_argument("--k_values", default="1,5")
    parser.add_argument("--temperature", type=float, default=0.8)
    parser.add_argument("--top_p", type=float, default=0.95)
    parser.add_argument("--max_new_tokens", type=int, default=2048)
    parser.add_argument("--batch_size", type=int, default=2)
    parser.add_argument("--task_limit", type=int, default=0)
    parser.add_argument("--rag_device", default="cuda", choices=["cuda", "cpu"])
    args = parser.parse_args()

    k_values = [int(x) for x in args.k_values.split(",")]

    os.makedirs("results", exist_ok=True)

    rag_device = args.rag_device
    if rag_device == "cuda" and not torch.cuda.is_available():
        rag_device = "cpu"

    print("[INFO] Loading RAG retriever/index")
    rag = AutoVCoderRAG(
        retriever_path=args.retriever_path,
        example_path=args.example_path,
        knowledge_path=args.knowledge_path,
        device=rag_device,
    )

    model, tokenizer = load_model(args.model_path)

    base_path = Path("rtllm")
    tasks = sorted([p for p in base_path.iterdir() if p.is_dir()])
    if args.task_limit > 0:
        tasks = tasks[:args.task_limit]

    detailed_csv = Path("results") / f"{args.model_name}_rtllm_rag_passk_detailed.csv"
    summary_csv = Path("results") / f"{args.model_name}_rtllm_rag_passk_summary.csv"
    summary_json = Path("results") / f"{args.model_name}_rtllm_rag_passk_summary.json"
    prompt_preview_json = Path("results") / f"{args.model_name}_rtllm_rag_prompt_preview.json"

    all_summary = []
    all_details = []
    prompt_previews = []

    print(f"[INFO] Tasks: {len(tasks)}")
    print(f"[INFO] ER={args.example_k}, KR={args.knowledge_k}")
    print(f"[INFO] n={args.n}, k={k_values}, temperature={args.temperature}, top_p={args.top_p}")

    for task in tqdm(tasks, desc="RTLLM RAG tasks"):
        task_prompt = fetch_task_prompt(task)

        examples, knowledge = retrieve_er_kr(
            rag,
            task_prompt,
            example_k=args.example_k,
            knowledge_k=args.knowledge_k,
        )

        final_prompt = build_rag_prompt(task_prompt, examples, knowledge)

        prompt_previews.append({
            "task": task.name,
            "prompt_prefix": final_prompt[:2000],
            "retrieved_examples": [
                {"rank": r["rank"], "score": r["score"], "chunk_idx": r["chunk_idx"], "text": r["text"]}
                for r in examples
            ],
            "retrieved_knowledge": [
                {"rank": r["rank"], "score": r["score"], "chunk_idx": r["chunk_idx"], "text": r["text"]}
                for r in knowledge
            ],
        })

        raw_outputs = []
        repeated_prompts = [final_prompt] * args.n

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
        import json as _json, sys as _sys
        _sys.stdout.flush()
        _interim_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
        os.makedirs(_interim_dir, exist_ok=True)
        _interim_path = os.path.join(_interim_dir, f"{args.model_name}_interim.jsonl")
        with open(_interim_path, "a") as _f:
            _f.write(_json.dumps({"task": task.name, "syn_c": syn_c, "func_c": func_c, "n": args.n,
                **{f"syn{k}": row[f"syntax_pass@{k}"] for k in k_values},
                **{f"func{k}": row[f"function_pass@{k}"] for k in k_values}}) + "\n")

    with open(detailed_csv, "w", newline="") as f:
        fieldnames = [
            "task", "sample_id", "syntax_pass", "function_pass",
            "syntax_msg", "function_msg", "verilog_code", "raw_output"
        ]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in all_details:
            writer.writerow(r)

    with open(summary_csv, "w", newline="") as f:
        fieldnames = list(all_summary[0].keys()) if all_summary else []
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in all_summary:
            writer.writerow(r)

    aggregate = {
        "model_name": args.model_name,
        "num_tasks": len(tasks),
        "n": args.n,
        "temperature": args.temperature,
        "top_p": args.top_p,
        "max_new_tokens": args.max_new_tokens,
        "example_k": args.example_k,
        "knowledge_k": args.knowledge_k,
    }

    for k in k_values:
        aggregate[f"avg_syntax_pass@{k}"] = sum(r[f"syntax_pass@{k}"] for r in all_summary) / len(all_summary)
        aggregate[f"avg_function_pass@{k}"] = sum(r[f"function_pass@{k}"] for r in all_summary) / len(all_summary)

    with open(summary_json, "w") as f:
        json.dump({"aggregate": aggregate, "per_task": all_summary}, f, indent=2)

    with open(prompt_preview_json, "w") as f:
        json.dump(prompt_previews, f, indent=2)

    print("\n=== RTLLM RAG PASS@K SUMMARY ===")
    for k in k_values:
        print(f"Syntax pass@{k}:   {aggregate[f'avg_syntax_pass@{k}']*100:.1f}%")
        print(f"Function pass@{k}: {aggregate[f'avg_function_pass@{k}']*100:.1f}%")

    print(f"\n[WROTE] {summary_csv}")
    print(f"[WROTE] {detailed_csv}")
    print(f"[WROTE] {summary_json}")
    print(f"[WROTE] {prompt_preview_json}")


if __name__ == "__main__":
    main()
