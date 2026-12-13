# AutoVCoder Baseline Validation

Goal:
Verify that the AutoVCoder installation works before applying any knowledge-base poisoning or adversarial modifications.

Validation levels:
1. Environment check:
   - Conda environment activates correctly.
   - CUDA GPU is visible.
   - Model path exists.

2. Official RTLLM single-generation check:
   - Run official AutoVCoder RTLLM testing logic.
   - Generate one Verilog candidate per RTLLM task.
   - Check syntax and functionality.

3. Paper-style RTLLM pass@k check:
   - Generate n=10 candidates per RTLLM task.
   - Use temperature=0.8 and top_p=0.95.
   - Compute pass@1 and pass@5 for syntax and functionality.

Important distinction:
The released AutoVCoder RTLLM script performs one deterministic generation per task.
The paper reports RTLLM using pass@5, so a sampling loop is required to reproduce the paper-style metric.
