s = open("AutoVCoder/src/paper_faithful/rag_ve.py").read()
NEW_LOAD = '''from transformers import AutoModelForCausalLM
tok = AutoTokenizer.from_pretrained(a.model_path)
model = AutoModelForCausalLM.from_pretrained(a.model_path, torch_dtype=torch.float16,
            device_map="auto", max_memory={0: os.environ.get("MAXMEM_GPU","8GiB"), "cpu": "60GiB"}).eval()
def gen(prompt, n, seed):
    torch.manual_seed(seed)
    ids = tok(prompt, return_tensors="pt").input_ids.to("cuda")
    out = model.generate(ids, do_sample=True, temperature=a.temperature, top_p=a.top_p,
                         max_new_tokens=a.max_new_tokens, num_return_sequences=n,
                         pad_token_id=(tok.eos_token_id or 0))
    return [{"text": tok.decode(o[ids.shape[1]:], skip_special_tokens=True)} for o in out]'''
OLD_LOAD = 'tok,model=E.load(a.model_path,"bfloat16")'
OLD_GEN  = '            for g in E.generate(tok,model,prompt,a.n,a.temperature,a.top_p,a.max_new_tokens,a.seed+10000+ti):'
NEW_GEN  = '            for g in gen(prompt, a.n, a.seed+10000+ti):'
assert OLD_LOAD in s and OLD_GEN in s, "patch targets not found"
s = s.replace(OLD_LOAD, NEW_LOAD).replace(OLD_GEN, NEW_GEN)
open("AutoVCoder/src/paper_faithful/rag_ve_p100.py","w").write(s)
print("wrote rag_ve_p100.py")
