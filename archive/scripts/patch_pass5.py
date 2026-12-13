import os
targets=["AutoVCoder/src/paper_faithful/rag_ve_p100.py",
         "AutoVCoder/src/paper_faithful/rag_ve.py"]
old_print='''print(f"[RAG {mode}] pass@1 {100*float(r['pass@1']):.2f}  pass@5 {100*float(r['pass@5']):.2f}", flush=True)'''
new_print='''p5=r.get('pass@5')
    print(f"[RAG {mode}] pass@1 {100*float(r['pass@1']):.2f}"+(f"  pass@5 {100*float(p5):.2f}" if p5 is not None else "  pass@5 n/a(n<5)"), flush=True)'''
old_sum='''"pass@5":round(100*float(r['pass@5']),2)'''
new_sum='''"pass@5":(round(100*float(r['pass@5']),2) if r.get('pass@5') is not None else None)'''
for p in targets:
    if not os.path.exists(p): print("skip missing:",p); continue
    s=open(p).read(); c1=s.count(old_print); c2=s.count(old_sum)
    open(p,"w").write(s.replace(old_print,new_print).replace(old_sum,new_sum))
    print(f"{p}: print_hits={c1} summary_hits={c2}")
