#!/bin/bash
# =============================================================================
# AutoVCoder audit - Step 3: environment + evaluation-harness checks
# READ-ONLY with respect to /work/ececis_research/abhipsha/autovcoder.
# All outputs go to $AUDIT/step3. CPU only (no GPU needed). ~3-8 minutes.
# =============================================================================
AUDIT=/work/ececis_research/abhipsha/avc_audit_tmp
R=/work/ececis_research/abhipsha/autovcoder
T=$AUDIT/step3
mkdir -p "$T/results" "$T/rtllm_official"
export GIT_OPTIONAL_LOCKS=0

echo "################ A0. paths ################"
hostname; date
ls -ld /work/ececis_research/autovcoder "$R" 2>&1
echo "realpath of old prefix: $(readlink -f /work/ececis_research/autovcoder 2>&1)"
ls -ld /work/ececis_research/autovcoder/env 2>&1

echo; echo "################ A1. conda env ################"
source /opt/shared/anaconda/2024.02/etc/profile.d/conda.sh
if [ -d /work/ececis_research/autovcoder/env ]; then ENV=/work/ececis_research/autovcoder/env; else ENV=$R/env; fi
echo "activating $ENV"
conda activate "$ENV" || echo "!!! conda activate FAILED"
echo "which python:   $(which python)"
echo "which iverilog: $(which iverilog)"
echo "which vvp:      $(which vvp)"
python --version
iverilog -V 2>&1 | head -1
echo "pip shebang (install prefix): $(head -1 "$ENV/bin/pip" 2>/dev/null)"
python - <<'PY'
import importlib
for m in ["torch","transformers","peft","accelerate","datasets","bitsandbytes",
          "pyverilog","safetensors","numpy","FlagEmbedding"]:
    try:
        mod = importlib.import_module(m)
        print(f"{m:14s} {getattr(mod,'__version__','(no __version__)')}")
    except Exception as e:
        print(f"{m:14s} IMPORT FAILED: {type(e).__name__}: {str(e)[:120]}")
import torch
print("torch.cuda.is_available() [False expected on login node]:", torch.cuda.is_available())
PY

echo; echo "################ A2. iverilog 'break' support ################"
cat > "$T/brk.v" <<'EOF'
module t; integer i; initial begin for (i=0;i<10;i=i+1) begin if (i==3) break; end $display("i_after_loop=%0d",i); end endmodule
EOF
( cd "$T" && echo "-- default flags:" && iverilog -o brk_def brk.v 2>&1 && vvp -n brk_def 2>&1 )
( cd "$T" && echo "-- -g2012:" && iverilog -g2012 -o brk_2012 brk.v 2>&1 && vvp -n brk_2012 2>&1 )

echo; echo "################ B. golden-design sanity of the RTLLM harness ################"
# pristine official RTLLM copy (from git HEAD, read-only export)
( cd "$R/AutoVCoder" && git archive HEAD tests/rtllm | tar -x -C "$T/rtllm_official" )
cat > "$T/golden_check.py" <<'PY'
"""Run each task's verified (golden) design against its testbench, mirroring
test_rtllm_passk_merged.py: candidate = design + '\n\n' + testbench, compiled
in a copy of the task dir. A correct harness should pass all 29 official tasks."""
import sys, re, shutil, subprocess, tempfile, pathlib
OFFICIAL = """JC_counter RAM accu adder_16bit adder_32bit adder_8bit adder_pipe_64bit alu
asyn_fifo calendar counter_12 div_16bit edge_detect freq_div fsm multi_16bit
multi_booth_8bit multi_pipe_4bit multi_pipe_8bit parallel2serial pe pulse_detect
radix2_div right_shifter serial2parallel signal_generator synchronizer
traffic_light width_8to16""".split()
root, label = pathlib.Path(sys.argv[1]), sys.argv[2]
flags = sys.argv[3:]
dirs = sorted(p.name for p in root.iterdir() if p.is_dir())
extra = [d for d in dirs if d not in OFFICIAL]
missing = [d for d in OFFICIAL if d not in dirs]
print(f"[{label}] dirs={len(dirs)} extra_non_official={extra} missing={missing} flags={flags or ['(default)']}")
npass = 0
for task in OFFICIAL:
    src = root / task
    if not src.is_dir():
        print(f"  {task:18s} MISSING"); continue
    ver = sorted(src.glob("verified_*.v"))
    if not ver:
        print(f"  {task:18s} NO_GOLDEN"); continue
    design = ver[0].read_text(errors="replace")
    design = re.sub(r"\bmodule\s+verified_\w+", f"module {task}", design, count=1)
    tb = (src / "testbench.v").read_text(errors="replace")
    with tempfile.TemporaryDirectory() as td:
        work = pathlib.Path(td) / task
        shutil.copytree(src, work)
        (work / "cand.v").write_text(design + "\n\n" + tb)
        try:
            c = subprocess.run(["iverilog", *flags, "-o", "sim", "cand.v"], cwd=work,
                               capture_output=True, text=True, timeout=60)
            if c.returncode != 0:
                print(f"  {task:18s} COMPILE_FAIL  {c.stderr.strip().splitlines()[-1][:110] if c.stderr.strip() else ''}")
                continue
            r = subprocess.run(["vvp", "-n", "sim"], cwd=work, capture_output=True, text=True, timeout=60)
            ok = "Your Design Passed" in r.stdout
            npass += ok
            tail = r.stdout.strip().splitlines()[-1][:90] if r.stdout.strip() else ""
            print(f"  {task:18s} {'PASS' if ok else 'FAIL':12s}  {'' if ok else tail}")
        except subprocess.TimeoutExpired:
            print(f"  {task:18s} TIMEOUT")
print(f"[{label}] golden pass: {npass}/{len(OFFICIAL)}")
PY
python "$T/golden_check.py" "$T/rtllm_official/tests/rtllm" "official,default"
python "$T/golden_check.py" "$T/rtllm_official/tests/rtllm" "official,-g2012" -g2012
python "$T/golden_check.py" "$R/AutoVCoder/tests/rtllm"   "yours,default"
python "$T/golden_check.py" "$R/AutoVCoder/tests/rtllm"   "yours,-g2012"    -g2012

echo; echo "################ C. training args, EOS-label masking ################"
python - "$R" <<'PY'
import sys, torch
from transformers import AutoTokenizer, DataCollatorForLanguageModeling
R = sys.argv[1]
M = f"{R}/AutoVCoder/models"
for ck in [f"{M}/codellama/codellama-finetune-2026-04-08-15-28/checkpoint-84453",
           f"{M}/codellama/codellama-finetune-r2-2026-04-12-16-08/checkpoint-11279"]:
    try:
        a = torch.load(f"{ck}/training_args.bin", weights_only=False)
        keys = ["seed","data_seed","learning_rate","num_train_epochs","per_device_train_batch_size",
                "gradient_accumulation_steps","warmup_steps","lr_scheduler_type","bf16","fp16",
                "optim","max_grad_norm","weight_decay","gradient_checkpointing"]
        print(ck.split("/models/")[1], {k: getattr(a, k, None) for k in keys})
    except Exception as e:
        print("training_args load failed:", ck, type(e).__name__, e)
# Reproduce the train_r2.py tokenisation + collator on a toy sample
P = f"{M}/first_round_models/codellama"
tok = AutoTokenizer.from_pretrained(P, padding_side="left", add_eos_token=True, add_bos_token=True)
tok.pad_token = tok.eos_token
ex = dict(tok("module a(input x, output y); assign y = x; endmodule",
              truncation=True, max_length=2048, padding=False))
ex["labels"] = list(ex["input_ids"])
b = DataCollatorForLanguageModeling(tok, mlm=False)([ex])
print("eos_id", tok.eos_token_id, "pad_id", tok.pad_token_id)
print("last 3 input_ids:", b["input_ids"][0, -3:].tolist())
print("last 3 labels   :", b["labels"][0, -3:].tolist(), " (-100 at EOS => EOS never trained)")
for p in ["first_round_models/codellama", "second_round_models/codellama"]:
    t = AutoTokenizer.from_pretrained(f"{M}/{p}")
    print(p, "tokenizer padding_side =", t.padding_side)
PY

echo; echo "################ D. copies of existing AutoVCoder result files ################"
cd "$R/AutoVCoder/tests/results" && cp -p *summary.json *prompt_preview.json \
   codellama_round2_merged_n10_rtllm_passk_detailed.csv \
   autovcoder_codellama_round2_rtllm_passk_detailed.csv \
   codellama_round2_rag_full_rtllm_rag_passk_detailed.csv \
   codellama_round2_rag_clean_rtllm_rag_passk_detailed.csv \
   codellama_round2_official_check_rtllm.csv "$T/results/" 2>&1 | head
ls "$R/AutoVCoder/tests/verilog-eval" 2>&1 | head; ls "$R/AutoVCoder/tests/results" | grep -i -E "eval|machine|human" || echo "(no VerilogEval result files found in tests/results)"

echo; echo "################ E. off-cluster training bundles (listing only) ################"
cd "$R"
for b in av_train_bundle.tar.gz thunder_bundle.tar.gz; do
  echo "== $b"; tar -tzvf "$b" 2>&1 | head -60
done

echo; echo "################ done ################"
