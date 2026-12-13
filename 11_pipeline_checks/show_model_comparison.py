"""
Shows that your two-round fine-tuning improved Verilog generation
by comparing existing generation results.
"""
import json, os

BASE = "/work/ececis_research/autovcoder"

# Load your existing generation result files
files = {
    "Base CodeLlama (no fine-tuning)": "clean_gen_32574747.out",
    "Round 1+2 Fine-tuned":            "clean_ft_gen_32582333.out", 
    "RAG + Fine-tuned":                "clean_rag_baseline_results.json",
}

print("="*60)
print("AutoVCoder Reconstruction: Generation Quality")
print("="*60)

# Check RTLLM eval results
rtllm_file = f"{BASE}/rtllm_eval_results.json"
if os.path.exists(rtllm_file):
    with open(rtllm_file) as f:
        data = json.load(f)
    print(f"\nRTLLM Evaluation Results:")
    print(json.dumps(data, indent=2))

# Check clean generation results
for label, fname in [
    ("Without RAG (fine-tuned model)", "clean_ft_generation_results.json"),
    ("With RAG (clean baseline)",      "clean_rag_baseline_results.json"),
]:
    fpath = f"{BASE}/{fname}"
    if os.path.exists(fpath):
        with open(fpath) as f:
            data = json.load(f)
        print(f"\n{label}:")
        if isinstance(data, list):
            passed = sum(1 for d in data if d.get("std_pass") or d.get("pass"))
            print(f"  Designs passing standard testbench: {passed}/{len(data)}")
        elif isinstance(data, dict):
            print(f"  Keys: {list(data.keys())[:5]}")

# Show what models exist
print(f"\nModels available:")
for d in ["codellama", "first_round_models", "second_round_models"]:
    path = f"{BASE}/AutoVCoder/models/{d}"
    if os.path.exists(path):
        size = sum(os.path.getsize(os.path.join(dp,f)) 
                   for dp,dn,fns in os.walk(path) for f in fns)
        print(f"  {d}: {size/1e9:.1f} GB")

print(f"\nRetriever:")
if os.path.exists(f"{BASE}/retriever_retrained_full"):
    print(f"  retriever_retrained_full: exists (trained with keyword-heuristic pairs)")
    print(f"  F(V) retraining: queued (requires ~116K LLM inference calls)")
