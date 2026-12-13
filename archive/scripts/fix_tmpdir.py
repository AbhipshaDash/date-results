with open('run_rtllm_eval.py', 'r') as f:
    content = f.read()

old = 'with tempfile.NamedTemporaryFile(suffix=\'.v\', mode=\'w\', delete=False) as f:'
new = '''tmpdir = os.environ.get("TMPDIR", "/work/ececis_research/autovcoder/tmp")
        os.makedirs(tmpdir, exist_ok=True)
        with tempfile.NamedTemporaryFile(suffix=".v", mode="w", delete=False, dir=tmpdir) as f:'''

content = content.replace(old, new)
with open('run_rtllm_eval.py', 'w') as f:
    f.write(content)
print("Fixed tmpdir in run_rtllm_eval.py")
print("Verify fix:")
import subprocess
result = subprocess.run(['grep', '-n', 'tmpdir', 'run_rtllm_eval.py'], capture_output=True, text=True)
print(result.stdout)
