import os
import torch
import argparse
from datasets import load_dataset
from peft import prepare_model_for_kbit_training, LoraConfig, get_peft_model
from accelerate import Accelerator
import transformers
from datetime import datetime
from transformers import AutoModelForCausalLM, AutoTokenizer

def main(model_name, dataset_name, DATASET_PATH, CACHE_DIR):
    dataset_path = os.path.join(DATASET_PATH, dataset_name)
    train_dataset = load_dataset('json', data_files=dataset_path)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    merged_path = os.path.join(CACHE_DIR, model_name)
    print(f"Loading merged Round 1 model from: {merged_path}")

    model = AutoModelForCausalLM.from_pretrained(
        merged_path,
        load_in_8bit=False,
        trust_remote_code=True
    ).to(device)

    tokenizer = AutoTokenizer.from_pretrained(
        merged_path,
        padding_side="left",
        add_eos_token=True,
        add_bos_token=True,
        trust_remote_code=True
    )
    tokenizer.pad_token = tokenizer.eos_token

    def generate_and_tokenize_prompt(prompt):
        result = tokenizer(
            prompt["verilog_code"],
            truncation=True,
            max_length=2048,
            padding=False,
        )
        result["labels"] = result["input_ids"].copy()
        return result

    tokenized_train_dataset = train_dataset.map(generate_and_tokenize_prompt)

    model.gradient_checkpointing_enable()
    model = prepare_model_for_kbit_training(model)

    config = LoraConfig(
        r=32,
        lora_alpha=64,
        target_modules=[
            "q_proj", "k_proj", "v_proj", "o_proj",
            "gate_proj", "up_proj", "down_proj", "lm_head",
        ],
        bias="none",
        lora_dropout=0.05,
        task_type="CAUSAL_LM",
    )

    model = get_peft_model(model, config)

    accelerator = Accelerator()
    if torch.cuda.device_count() > 1:
        model.is_parallelizable = True
        model.model_parallel = True
    model = accelerator.prepare_model(model)

    run_name = f"{model_name}-finetune-r2-{datetime.now().strftime('%Y-%m-%d-%H-%M')}"
    output_dir = f"../../../models/{model_name}/{run_name}"

    trainer = transformers.Trainer(
        model=model,
        train_dataset=tokenized_train_dataset['train'],
        args=transformers.TrainingArguments(
            output_dir=output_dir,
            warmup_steps=200,
            per_device_train_batch_size=1,
            gradient_accumulation_steps=2,
            gradient_checkpointing=True,
            num_train_epochs=1,
            learning_rate=2.5e-5,
            bf16=True,
            optim="paged_adamw_8bit",
            logging_steps=25,
            logging_dir="./logs",
            save_strategy="steps",
            save_steps=1000,
            do_eval=False,
        ),
        data_collator=transformers.DataCollatorForLanguageModeling(tokenizer, mlm=False),
    )

    model.config.use_cache = False
    trainer.train()
    print("Round 2 training complete!")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--model_name', type=str, default="codellama")
    parser.add_argument('--dataset_name', type=str, default="fine_tune_dataset.jsonl")
    parser.add_argument('--DATASET_PATH', type=str, default='../../../data/second_round/dataset')
    parser.add_argument('--CACHE_DIR', type=str, default='../../../models/first_round_models')
    args = parser.parse_args()
    main(args.model_name, args.dataset_name, args.DATASET_PATH, args.CACHE_DIR)
