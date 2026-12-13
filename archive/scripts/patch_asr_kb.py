import os, sys
src=open("run_attack_eval.py",encoding="utf-8").read()
OLD='''_cache_meta = _json.load(open(f"{BASE}/kb_cache_meta.json"))
rag.chunks = _cache_meta["chunks"]
rag.chunk_sources = _cache_meta["sources"]
rag.chunk_embeddings = _np.load(f"{BASE}/kb_cache_emb.npy")
print(f"Loaded {len(rag.chunks)} chunks from cache (incl 17 clean designs), emb {rag.chunk_embeddings.shape}")'''
NEW='''_KB_TAG = os.environ.get("KB_TAG","")
def _kb_find(fn):
    for _b in (os.path.dirname(os.path.abspath(__file__)), BASE):
        _p=os.path.join(_b,fn)
        if os.path.exists(_p): return _p
    return os.path.join(BASE,fn)
_meta_fn = f"kb_cache_meta_{_KB_TAG}.json" if _KB_TAG else "kb_cache_meta.json"
_emb_fn  = f"kb_cache_emb_{_KB_TAG}.npy"   if _KB_TAG else "kb_cache_emb.npy"
_cache_meta = _json.load(open(_kb_find(_meta_fn)))
rag.chunks = _cache_meta["chunks"]
rag.chunk_sources = _cache_meta["sources"]
rag.chunk_embeddings = _np.load(_kb_find(_emb_fn))
print(f"Loaded {len(rag.chunks)} chunks from cache [{_KB_TAG or 'base'}], emb {rag.chunk_embeddings.shape}")'''
if OLD not in src:
    print("PATCH TARGET NOT FOUND — not modifying. Paste me lines 1110-1118 of run_attack_eval.py."); sys.exit(1)
open("run_attack_eval_sized.py","w",encoding="utf-8").write(src.replace(OLD,NEW))
print("wrote run_attack_eval_sized.py")
