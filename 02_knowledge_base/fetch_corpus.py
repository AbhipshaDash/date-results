import os, sys
from datasets import load_dataset

OUT = sys.argv[1] if len(sys.argv) > 1 else "corpus_raw"
os.makedirs(OUT, exist_ok=True)

# (hf_id, config, split). VERIFY each resolves; comment out any that 404.
SPECS = [
    ("shailja/Verilog_GitHub", None, "train"),
]
CAP = 20000

def text_fields(row):
    for v in row.values():
        if isinstance(v, str) and "module" in v and "endmodule" in v:
            yield v

n = 0
for hid, cfg, split in SPECS:
    try:
        ds = load_dataset(hid, cfg, split=split, streaming=True)
    except Exception as e:
        print(f"SKIP {hid}: {e}"); continue
    tag = hid.replace("/", "_"); c = 0
    for row in ds:
        for t in text_fields(row):
            open(f"{OUT}/{tag}_{c}.v", "w", encoding="utf-8").write(t)
            c += 1; n += 1; break
        if c >= CAP: break
    print(f"{hid}: wrote {c} files")
print(f"TOTAL files: {n} in {OUT}/")
