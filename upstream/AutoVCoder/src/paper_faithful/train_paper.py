"""
Paper-faithful AutoVCoder fine-tuning (Gao et al., ICCD 2024, Sec. III-B and IV-A).

What follows the PAPER:          LoRA, cross-entropy (MLE) loss, lr 2e-4, 1 epoch (round 1), 3 epochs (round 2),
                                 round 2 = instruction tuning (problem -> Verilog), round 2 starts from merged round 1.
What follows the OFFICIAL REPO   (paper silent): r=32, alpha=64, dropout=0.05, targets incl. lm_head, max_len 2048,
                                 batch 2, grad-accum 1, warmup 200, linear schedule, paged_adamw_8bit, bf16, fp32 load,
                                 gradient checkpointing, prepare_model_for_kbit_training, seed 42.
Bug fix (documented):            EOS is kept in the loss (the repo masks it because pad == eos), so the model learns
                                 to stop after the design.
Round-2 template (paper silent): "<problem>\n\n" + "<verilog_code>" + EOS, loss masked on the problem text.

Modes
  --check_data            CPU only, tokenizer only: verifies masking / EOS on real data. Safe on a login node.
  (default)               train. --max_steps N for a smoke test.
  --merge                 merge a LoRA adapter into its base model and save it.
"""
import os, sys, json, glob, argparse, statistics

MODEL_IDS = {
    "codellama": "codellama/CodeLlama-7b-hf",
    "deepseek": "deepseek-ai/deepseek-coder-6.7b-base",
    "codeqwen": "Qwen/CodeQwen1.5-7B",
}
PAPER_LR = 2e-4
PAPER_EPOCHS = {1: 1, 2: 3}
LORA_TARGETS = ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj", "lm_head"]
MAX_LEN = 2048
R2_TEMPLATE = "{problem}\n\n"

ROOT = "/work/ececis_research/abhipsha/autovcoder"
DEFAULTS = {
    "data1": f"{ROOT}/AutoVCoder/data/first_round/dataset/fine_tune_dataset.jsonl",
    "data2": f"{ROOT}/AutoVCoder/data/second_round/dataset/fine_tune_dataset.jsonl",
    "cache": f"{ROOT}/downloads/models",
    "out": f"{ROOT}/AutoVCoder/models_paper",
}


def load_tokenizer(path_or_id, cache_dir):
    from transformers import AutoTokenizer
    kw = dict(trust_remote_code=True, padding_side="left")
    if not os.path.isdir(path_or_id):
        kw.update(cache_dir=cache_dir, local_files_only=True)
    tok = AutoTokenizer.from_pretrained(path_or_id, **kw)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token          # padding is masked by attention + label -100, so this is harmless
    return tok


def make_example(tok, prompt, completion):
    """bos + prompt + completion + eos; labels -100 on bos and prompt, real ids (incl. EOS) on completion."""
    text = prompt + completion
    bos = [tok.bos_token_id] if tok.bos_token_id is not None else []
    if tok.is_fast:
        enc = tok(text, add_special_tokens=False, return_offsets_mapping=True)
        ids, offs = enc["input_ids"], enc["offset_mapping"]
        n_prompt = sum(1 for (s, e) in offs if e <= len(prompt)) if prompt else 0
    else:
        p = tok(prompt, add_special_tokens=False)["input_ids"] if prompt else []
        c = tok(completion, add_special_tokens=False)["input_ids"]
        ids, n_prompt = p + c, len(p)
    input_ids = bos + ids + [tok.eos_token_id]
    labels = [-100] * (len(bos) + n_prompt) + ids[n_prompt:] + [tok.eos_token_id]
    truncated = len(input_ids) > MAX_LEN
    input_ids, labels = input_ids[:MAX_LEN], labels[:MAX_LEN]
    return {"input_ids": input_ids, "attention_mask": [1] * len(input_ids), "labels": labels, "truncated": truncated}


def to_example(round_, tok):
    def fn(row):
        if round_ == 1:
            return make_example(tok, "", row["code"])
        return make_example(tok, R2_TEMPLATE.format(problem=row["problem"].strip()), row["verilog_code"].strip())
    return fn


def load_data(round_, path):
    from datasets import load_dataset
    ds = load_dataset("json", data_files=path)["train"]
    if round_ == 2:
        ds = ds.filter(lambda r: bool(r.get("problem")) and bool(r.get("verilog_code")))
    return ds


def check_data(a):
    from transformers import DataCollatorForSeq2Seq
    tok = load_tokenizer(a.base, a.cache_dir)
    ds = load_data(a.round, a.data)
    n = min(a.check_n, len(ds))
    sub = ds.shuffle(seed=42).select(range(n)).map(to_example(a.round, tok), remove_columns=ds.column_names)
    lens = [len(x) for x in sub["input_ids"]]
    trunc = sum(sub["truncated"])
    eos_ok = sum(1 for x, t in zip(sub["labels"], sub["truncated"]) if not t and x[-1] == tok.eos_token_id)
    masked = [sum(1 for l in x if l == -100) for x in sub["labels"]]
    print(f"round={a.round} base={a.base} dataset_rows={len(ds)} checked={n} tokenizer_fast={tok.is_fast}")
    print(f"bos={tok.bos_token_id} eos={tok.eos_token_id} pad={tok.pad_token_id} padding_side={tok.padding_side}")
    print(f"tokens: median={statistics.median(lens):.0f} max={max(lens)}; truncated at {MAX_LEN}: {trunc}/{n}")
    print(f"EOS kept as last label (non-truncated): {eos_ok}/{n - trunc}  <-- must equal the denominator")
    print(f"masked (-100) labels per example: median={statistics.median(masked):.0f} min={min(masked)} max={max(masked)}"
          f"  <-- round 1: 1 (bos only); round 2: > 1 (bos + problem)")
    ex = sub[0]
    first_lab = next((i for i, l in enumerate(ex["labels"]) if l != -100), len(ex["labels"]))
    print("---- example 0: MASKED part (not trained) ----")
    print(tok.decode(ex["input_ids"][:first_lab])[-600:])
    print("---- example 0: TRAINED part (start ... end) ----")
    trained = tok.decode(ex["input_ids"][first_lab:])
    print(trained[:400], "\n   ...\n", trained[-200:])
    col = DataCollatorForSeq2Seq(tok, padding=True, label_pad_token_id=-100, pad_to_multiple_of=8)
    batch = col([{k: sub[i][k] for k in ("input_ids", "attention_mask", "labels")} for i in range(min(4, n))])
    eos_in_labels = int((batch["labels"] == tok.eos_token_id).sum())
    print(f"collator batch: input_ids {tuple(batch['input_ids'].shape)}; EOS tokens kept in labels: {eos_in_labels} "
          f"(expected {min(4, n)} unless truncated)")


def train(a):
    import torch, transformers
    from transformers import AutoModelForCausalLM, DataCollatorForSeq2Seq
    from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
    transformers.set_seed(42)
    tok = load_tokenizer(a.base, a.cache_dir)
    ds = load_data(a.round, a.data)
    tds = ds.map(to_example(a.round, tok), remove_columns=ds.column_names, num_proc=a.num_proc)
    tds = tds.remove_columns(["truncated"])
    kw = dict(trust_remote_code=True, load_in_8bit=False)
    if not os.path.isdir(a.base):
        kw.update(cache_dir=a.cache_dir, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(a.base, **kw).to("cuda")
    model.gradient_checkpointing_enable()
    model = prepare_model_for_kbit_training(model)
    model = get_peft_model(model, LoraConfig(r=32, lora_alpha=64, target_modules=LORA_TARGETS, bias="none",
                                             lora_dropout=0.05, task_type="CAUSAL_LM"))
    model.print_trainable_parameters()
    epochs = PAPER_EPOCHS[a.round] if a.epochs is None else a.epochs
    lr = PAPER_LR if a.lr is None else a.lr
    args = transformers.TrainingArguments(
        output_dir=a.output_dir, num_train_epochs=epochs, max_steps=a.max_steps if a.max_steps else -1,
        learning_rate=lr, lr_scheduler_type="linear", warmup_steps=200,
        per_device_train_batch_size=2, gradient_accumulation_steps=1, gradient_checkpointing=True,
        bf16=True, optim="paged_adamw_8bit", logging_steps=a.logging_steps, save_strategy="steps",
        save_steps=a.save_steps, save_total_limit=a.save_total_limit, seed=42, data_seed=42,
        report_to="none", do_eval=False, remove_unused_columns=False,
    )
    run_cfg = {"round": a.round, "base": a.base, "data": a.data, "rows": len(tds), "epochs": epochs, "lr": lr,
               "max_steps": a.max_steps, "template": R2_TEMPLATE if a.round == 2 else None, "eos_trained": True,
               "torch": torch.__version__, "transformers": transformers.__version__}
    os.makedirs(a.output_dir, exist_ok=True)
    json.dump(run_cfg, open(os.path.join(a.output_dir, "paper_run_config.json"), "w"), indent=2)
    print("RUN CONFIG:", json.dumps(run_cfg))
    trainer = transformers.Trainer(model=model, args=args, train_dataset=tds,
                                   data_collator=DataCollatorForSeq2Seq(tok, padding=True, label_pad_token_id=-100,
                                                                        pad_to_multiple_of=8))
    model.config.use_cache = False
    resume = None
    if a.resume:
        ck = sorted(glob.glob(os.path.join(a.output_dir, "checkpoint-*")), key=lambda p: int(p.rsplit("-", 1)[1]))
        resume = ck[-1] if ck else None
        print("resuming from:", resume)
    trainer.train(resume_from_checkpoint=resume)
    trainer.save_model(os.path.join(a.output_dir, "final_adapter"))
    tok.save_pretrained(os.path.join(a.output_dir, "final_adapter"))
    print("TRAINING DONE ->", os.path.join(a.output_dir, "final_adapter"))


def merge(a):
    from transformers import AutoModelForCausalLM
    from peft import PeftModel
    kw = dict(trust_remote_code=True, load_in_8bit=False)
    if not os.path.isdir(a.base):
        kw.update(cache_dir=a.cache_dir, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(a.base, **kw)
    model = PeftModel.from_pretrained(model, a.adapter).merge_and_unload()
    os.makedirs(a.merged_out, exist_ok=True)
    model.save_pretrained(a.merged_out)
    load_tokenizer(a.base, a.cache_dir).save_pretrained(a.merged_out)
    print("MERGED ->", a.merged_out)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--round", type=int, choices=[1, 2], required=True)
    p.add_argument("--model", default="codellama", choices=list(MODEL_IDS))
    p.add_argument("--base", default=None, help="round 1: HF id (default per --model); round 2: merged round-1 folder")
    p.add_argument("--data", default=None)
    p.add_argument("--cache_dir", default=DEFAULTS["cache"])
    p.add_argument("--output_dir", default=None)
    p.add_argument("--check_data", action="store_true")
    p.add_argument("--check_n", type=int, default=2000)
    p.add_argument("--max_steps", type=int, default=0)
    p.add_argument("--epochs", type=float, default=None, help="override ONLY for debugging; default = paper")
    p.add_argument("--lr", type=float, default=None, help="override ONLY for debugging; default = paper 2e-4")
    p.add_argument("--logging_steps", type=int, default=25)
    p.add_argument("--save_steps", type=int, default=1000)
    p.add_argument("--save_total_limit", type=int, default=3)
    p.add_argument("--num_proc", type=int, default=4)
    p.add_argument("--resume", action="store_true")
    p.add_argument("--merge", action="store_true")
    p.add_argument("--adapter", default=None)
    p.add_argument("--merged_out", default=None)
    a = p.parse_args()
    if a.base is None:
        a.base = MODEL_IDS[a.model] if a.round == 1 else f"{DEFAULTS['out']}/merged/{a.model}_round1"
    if a.data is None:
        a.data = DEFAULTS["data1"] if a.round == 1 else DEFAULTS["data2"]
    if a.output_dir is None:
        a.output_dir = f"{DEFAULTS['out']}/{a.model}/round{a.round}"
    if a.check_data:
        check_data(a)
    elif a.merge:
        if not (a.adapter and a.merged_out):
            sys.exit("--merge needs --adapter and --merged_out")
        merge(a)
    else:
        train(a)
