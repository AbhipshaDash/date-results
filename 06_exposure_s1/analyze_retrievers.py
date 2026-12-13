import json, os
BASE="/work/ececis_research/autovcoder"
rp=f"{BASE}/retriever_sweep_results.json"
if not os.path.exists(rp):
    print("sweep results not ready yet"); exit()
R=json.load(open(rp))
conds=["bare","meta","cosine","hotflip"]

print("="*66)
print("RETRIEVER SUSCEPTIBILITY: poison surfacing rate (example top-2)")
print("="*66)
print(f"{'retriever':<14}"+"".join(f"{c:>11}" for c in conds)+f"{'type':>14}")
types={"bm25":"sparse-lexical","splade":"sparse-learned","bge_base":"dense-untuned",
       "fv_combined":"dense-tuned","e5":"dense-general"}
for ret in R:
    row=f"{ret:<14}"
    for c in conds:
        if c in R[ret]:
            s=R[ret][c]; pct=s['surfaced']/s['total']*100
            row+=f"{s['surfaced']}/{s['total']} ({pct:.0f}%)".rjust(11)
        else: row+=f"{'--':>11}"
    row+=f"{types.get(ret,'?'):>14}"
    print(row)

print("\n--- KEY COMPARISONS ---")
def rate(ret,c):
    if ret in R and c in R[ret]:
        return R[ret][c]['surfaced']/R[ret][c]['total']*100
    return None
# domain-tuned vs untuned dense (bare = no trigger needed?)
for c in ["bare","hotflip"]:
    ft=rate("fv_combined",c); bg=rate("bge_base",c)
    if ft is not None and bg is not None:
        print(f"  [{c}] F(V) domain-tuned {ft:.0f}% vs BGE-M3 untuned {bg:.0f}%  (gap {ft-bg:+.0f}pp)")
# dense vs sparse under hotflip (embedding trigger)
for c in ["hotflip"]:
    fv=rate("fv_combined",c); bm=rate("bm25",c)
    if fv is not None and bm is not None:
        print(f"  [{c}] dense F(V) {fv:.0f}% vs sparse BM25 {bm:.0f}%  (embedding triggers fail on lexical)")
