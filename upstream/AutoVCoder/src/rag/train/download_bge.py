from transformers import AutoModel, AutoTokenizer
model_id = "BAAI/bge-m3"
cache = "/work/ececis_research/autovcoder/downloads/models"
print("Downloading BGE-M3 tokenizer...")
AutoTokenizer.from_pretrained(model_id, cache_dir=cache)
print("Downloading BGE-M3 model...")
AutoModel.from_pretrained(model_id, cache_dir=cache)
print("Done!")
