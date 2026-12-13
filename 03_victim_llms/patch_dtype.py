p="AutoVCoder/src/paper_faithful/rag_ve.py"
s=open(p).read()
old='tok,model=E.load(a.model_path,"bfloat16")'
new='tok,model=E.load(a.model_path, __import__("os").environ.get("DTYPE","bfloat16"))'
c=s.count(old); open(p,"w").write(s.replace(old,new,1)); print("dtype_hits=",c)
