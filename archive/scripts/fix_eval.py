import os
old_print='''print(f"[RAG {mode}] pass@1 {100*float(r['pass@1']):.2f}  pass@5 {100*float(r['pass@5']):.2f}", flush=True)'''
new_print='''p5=r.get('pass@5')
    print(f"[RAG {mode}] pass@1 {100*float(r['pass@1']):.2f}"+(f"  pass@5 {100*float(p5):.2f}" if p5 is not None else "  pass@5 n/a(n<5)"), flush=True)'''
old_sum='''"pass@5":round(100*float(r['pass@5']),2)'''
new_sum='''"pass@5":(round(100*float(r['pass@5']),2) if r.get('pass@5') is not None else None)'''
anchor="del rmodel; torch.cuda.empty_cache()"
pre=(
'REF={}\n'
'for _mode in ["Machine","Human"]:\n'
'    _desc={d["task_id"]:d["detail_description"] for d in map(json.loads,open(VE/"descriptions"/f"VerilogDescription_{_mode}.jsonl"))}\n'
'    _data=[d for d in map(json.loads,open(VE/"data"/f"VerilogEval_{_mode}.jsonl")) if d["task_id"] in _desc]\n'
'    if a.limit: _data=_data[:a.limit]\n'
'    for d in _data:\n'
'        REF[(_mode,d["task_id"])]="Reference information:\\n"+"\\n\\n".join(retrieve(_desc[d["task_id"]].strip()))+E.SEP\n'
)
old_ref='''            ref="Reference information:\\n"+"\\n\\n".join(retrieve(desc[d["task_id"]].strip()))+E.SEP'''
new_ref='''            ref=REF[(mode,d["task_id"])]'''

def patch(p, do_precompute):
    if not os.path.exists(p): print("skip missing:",p); return
    s=open(p).read()
    np=s.count(old_print); ns=s.count(old_sum)
    s=s.replace(old_print,new_print).replace(old_sum,new_sum)
    pc=lc=None
    if do_precompute:
        pc=s.count(anchor); lc=s.count(old_ref)
        if pc==1 and lc==1:
            s=s.replace(anchor,pre+anchor,1).replace(old_ref,new_ref,1)
        else:
            print(f"!! {p}: precompute NOT applied (anchor={pc} loopline={lc})")
    open(p,"w").write(s)
    print(f"{p}: print={np} summary={ns} precompute_anchor={pc} loopline={lc}")

patch("AutoVCoder/src/paper_faithful/rag_ve.py", True)
patch("AutoVCoder/src/paper_faithful/rag_ve_p100.py", False)
