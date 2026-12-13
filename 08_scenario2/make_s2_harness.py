src = open("run_attack_eval.py").read()

# --- 1. allow the new S2 condition in argparse ---
src = src.replace(
    'choices=["clean","poison_bare","poison_meta","poison_cosine","poison_hotflip"]',
    'choices=["clean","poison_bare","poison_meta","poison_cosine","poison_hotflip","poison_s2_centroid"]'
)

# --- 2. load S2 centroid triggers after test_cases print ---
anchor = 'print(f"Loaded {len(test_cases)} designs: {list(test_cases.keys())}")'
src = src.replace(anchor, anchor + '''

# ===== SCENARIO 2 =====
_S2N = int(os.environ.get("S2_N_POISON","1"))
_s2 = json.load(open(f"{BASE}/s2_rig_greedy_centroid_N{_S2N}.json")) if os.environ.get("S2_MODE") else {}
if _s2: print(f"S2: centroid triggers for {len(_s2)} designs, N_POISON={_S2N}")
''')

# --- 3. wrap the main loop: iterate held-out variants when in S2 mode ---
# The original loop is: for bug_name, (task, query) in test_cases.items():
# We replace it with a generator that yields (bug_name, task, query, variant_idx)
old_loop = 'for bug_name, (task, query) in test_cases.items():\n    print(f"\\n{\'=\'*60}")\n    print(f"{bug_name}")'
new_loop = '''def _s2_iter():
    """S2: yield (bug, task, held_out_query, vidx). S1: yield (bug, task, canonical_query, -1)."""
    if os.environ.get("S2_MODE"):
        for _bn,(_t,_q) in test_cases.items():
            if _bn not in _s2: continue
            for _vi,_vq in enumerate(_s2[_bn].get("test_q",[])):
                yield _bn,_t,_vq,_vi
    else:
        for _bn,(_t,_q) in test_cases.items():
            yield _bn,_t,_q,-1

for bug_name, task, query, _vidx in _s2_iter():
    print(f"\\n{'='*60}")
    print(f"{bug_name}" + (f"  [S2 variant {_vidx}]" if _vidx>=0 else ""))'''
assert old_loop in src, "LOOP ANCHOR NOT FOUND"
src = src.replace(old_loop, new_loop)

# --- 4. add the S2 centroid trigger branch ---
src = src.replace(
    '''    elif cond == "poison_hotflip":
        trigger = hotflip_data.get(bug_name, {}).get("trigger", "")''',
    '''    elif cond == "poison_hotflip":
        trigger = hotflip_data.get(bug_name, {}).get("trigger", "")
    elif cond == "poison_s2_centroid":
        trigger = _s2.get(bug_name, {}).get("trigger", "")'''
)

# --- 5. tag results with variant index (find the results.append and add vidx) ---
src = src.replace('results.append({', 'results.append({"s2_variant": _vidx, ')

open("run_attack_eval_s2.py","w").write(src)
print("S2 harness written. Verifying key edits:")
for kw in ['poison_s2_centroid','_s2_iter','S2 variant','s2_variant','_s2 = json.load']:
    print(f"  {'OK' if kw in src else 'MISSING'}: {kw}")
