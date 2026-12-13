p="AutoVCoder/src/paper_faithful/rag_ve_p100.py"
s=open(p).read()

anchor="del rmodel; torch.cuda.empty_cache()"
assert s.count(anchor)==1, f"anchor count={s.count(anchor)}"
pre=(
'REF={}\n'
'for _mode in ["Machine","Human"]:\n'
'    _desc={d["task_id"]:d["detail_description"] for d in map(json.loads,open(VE/"descriptions"/f"VerilogDescription_{_mode}.jsonl"))}\n'
'    _data=[d for d in map(json.loads,open(VE/"data"/f"VerilogEval_{_mode}.jsonl")) if d["task_id"] in _desc]\n'
'    if a.limit: _data=_data[:a.limit]\n'
'    for d in _data:\n'
'        REF[(_mode,d["task_id"])]="Reference information:\\n"+"\\n\\n".join(retrieve(_desc[d["task_id"]].strip()))+E.SEP\n'
)
s=s.replace(anchor, pre+anchor, 1)

old='            ref="Reference information:\\n"+"\\n\\n".join(retrieve(desc[d["task_id"]].strip()))+E.SEP'
new='            ref=REF[(mode,d["task_id"])]'
assert s.count(old)==1, f"old count={s.count(old)}"
s=s.replace(old, new, 1)

open(p,"w").write(s)
print("patched OK")
