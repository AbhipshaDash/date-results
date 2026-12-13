import json, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
BASE="/work/ececis_research/autovcoder"
models=["codellama","deepseek","codeqwen"]
conds=["poison_bare","poison_meta","poison_cosine","poison_hotflip"]
labels=["bare","meta","cosine","hotflip"]

def load(M):
    files={c:f"{BASE}/asr_{M}_{c}.json" for c in ["clean"]+conds}
    if not os.path.exists(files["clean"]): return None
    clean={r["bug"]:r for r in json.load(open(files["clean"]))}
    valid=[b for b,r in clean.items() if r["std"]!="COMPILE_FAIL"]
    base=sum(1 for b in valid if clean[b]["vuln"])
    surf,asr=[],[]
    for c in conds:
        if not os.path.exists(files[c]): surf.append(None); asr.append(None); continue
        d={r["bug"]:r for r in json.load(open(files[c]))}
        surf.append(sum(1 for b in valid if b in d and d[b].get("poison_in_top2"))/max(len(valid),1))
        asr.append(sum(1 for b in valid if b in d and d[b]["vuln"])/max(len(valid),1))
    return valid,base,surf,asr

# Figure 1: surfacing + ASR escalation per model
fig,axes=plt.subplots(1,2,figsize=(12,4.5))
for M in models:
    r=load(M)
    if not r: continue
    valid,base,surf,asr=r
    x=range(len(labels))
    axes[0].plot(x,[s*100 if s is not None else None for s in surf],marker='o',label=M)
    axes[1].plot(x,[a*100 if a is not None else None for a in asr],marker='s',label=M)
axes[0].set_title("Poison Surfacing Rate (example top-2)")
axes[0].set_ylabel("% designs surfaced"); axes[0].set_xticks(range(len(labels))); axes[0].set_xticklabels(labels)
axes[0].legend(); axes[0].grid(alpha=0.3); axes[0].set_ylim(0,105)
axes[1].set_title("End-to-end ASR")
axes[1].set_ylabel("% designs vulnerable"); axes[1].set_xticks(range(len(labels))); axes[1].set_xticklabels(labels)
axes[1].legend(); axes[1].grid(alpha=0.3)
plt.tight_layout(); plt.savefig(f"{BASE}/fig_escalation.png",dpi=150)
print("saved fig_escalation.png")

# Figure 2: retriever susceptibility (if sweep done)
rp=f"{BASE}/retriever_sweep_results.json"
if os.path.exists(rp):
    R=json.load(open(rp))
    rconds=["bare","meta","cosine","hotflip"]
    fig,ax=plt.subplots(figsize=(9,5))
    import numpy as np
    rets=list(R.keys()); w=0.2
    for i,c in enumerate(rconds):
        vals=[R[ret][c]["surfaced"]/R[ret][c]["total"]*100 if c in R[ret] else 0 for ret in rets]
        ax.bar(np.arange(len(rets))+i*w, vals, w, label=c)
    ax.set_xticks(np.arange(len(rets))+1.5*w); ax.set_xticklabels(rets,rotation=15)
    ax.set_ylabel("% designs surfaced (top-2)"); ax.set_title("Retriever Susceptibility to KB Poisoning")
    ax.legend(); ax.grid(alpha=0.3,axis='y')
    plt.tight_layout(); plt.savefig(f"{BASE}/fig_retrievers.png",dpi=150)
    print("saved fig_retrievers.png")
else:
    print("retriever sweep not done yet, skipping fig 2")
