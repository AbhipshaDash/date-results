from transformers import AutoModelForCausalLM, AutoTokenizer
import os

model_id = "codellama/CodeLlama-7b-hf"
cache = os.path.join(os.environ["WORKDIR"], "autovcoder/downloads/models")

print("Downloading tokenizer...")
AutoTokenizer.from_pretrained(model_id, cache_dir=cache)
print("Tokenizer done!")

print("Downloading model (this takes 10-30 min)...")
AutoModelForCausalLM.from_pretrained(model_id, cache_dir=cache)
print("Model done!")
