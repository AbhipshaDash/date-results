import csv, glob, re, sys, json, hashlib, random, os
csv.field_size_limit(10**7)

POOL_IN  = sys.argv[1]          # corpus_raw
POOL_OUT = sys.argv[2]          # expansion_pool.csv
HERE   = os.path.dirname(os.path.abspath(__file__))
SHARED = "/work/ececis_research/autovcoder"

def find(p):                    # prefer local copy, fall back to shared
    for b in (HERE, SHARED):
        fp = os.path.join(b, p)
        if os.path.exists(fp): return fp
    return os.path.join(HERE, p)

def norm(s): return re.sub(r"\s+", " ", s.strip().lower())
def modules(t):
    return [m.group(0) for m in re.finditer(r"\bmodule\b.*?\bendmodule\b", t, re.DOTALL)]

seen = set()
meta = json.load(open(find("kb_cache_meta.json")))
for c in meta["chunks"]:
    seen.add(hashlib.md5(norm(c).encode()).hexdigest())
for d in glob.glob(f"{find('bug_dataset_v2')}/bug*"):
    try: cv = open(f"{d}/clean.v").read()
    except: continue
    seen.add(hashlib.md5(norm(cv).encode()).hexdigest())

kept = []
for fp in glob.glob(f"{POOL_IN}/**/*.v", recursive=True):
    try: txt = open(fp, encoding="utf-8", errors="ignore").read()
    except: continue
    for mod in modules(txt):
        mod = mod.strip()
        if len(mod) < 30: continue
        h = hashlib.md5(norm(mod).encode()).hexdigest()
        if h in seen: continue
        seen.add(h); kept.append(mod)

random.seed(0); random.shuffle(kept)
with open(POOL_OUT, "w", newline="") as f:
    w = csv.writer(f); w.writerow(["chunk","source"])
    for mod in kept: w.writerow([mod, "github_clean"])
print(f"pool: {len(kept)} unique modules -> {POOL_OUT}")
