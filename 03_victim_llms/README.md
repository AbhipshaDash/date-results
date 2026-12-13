# Stage 3: victim generators (Section V-B)

Slurm jobs for AutoVCoder's two-round LoRA fine-tuning of the five generators and the merges into `AutoVCoder/models/second_round_models/<gen>` (weights stay on Caviness, 25–28 GB each). Training code: `upstream/AutoVCoder/src/first_round/train/train.py` and `src/second_round/train/train_r2.py`. Settings: LoRA r=32, alpha=64, lr 2.5e-5, 1 epoch per round, bf16, paged AdamW 8-bit.

## Key files

| File | What it is |
|---|---|
| `round1*.qs` | CodeLlama round 1 |
| `round2.qs` | CodeLlama round 2 |
| `merge_r*.qs` | CodeLlama merges |
| `ds_*.qs` | DeepSeek-Coder-6.7B rounds, merges, smoke tests |
| `qw_*.qs` | CodeQwen1.5-7B rounds and merges |
| `qwen25_*.qs` | Qwen2.5-Coder-7B rounds and merges |
| `mistral_*.qs` | Mistral-7B-v0.3 rounds and merges |
| `test_*.qs` | smoke tests of merged models (upstream/AutoVCoder/tests/test_autovcoder.py) |
| `download_model.py` | downloads the base models |

## All other files

`patch_dtype.py`, `smoke_std.qs`, `smoke_v100.qs`

Commands and inputs/outputs for every stage: [docs/PIPELINE.md](../docs/PIPELINE.md). Table sources: [docs/TABLE_MAP.md](../docs/TABLE_MAP.md).
