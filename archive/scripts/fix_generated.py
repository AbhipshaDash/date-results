"""
Post-process RAG-generated Verilog files to fix common LLM artifacts:
1. Remove duplicate module definitions (keep only first)
2. Remove embedded testbenches
3. Extract only the first complete module
"""
import os, re

BASE = '/work/ececis_research/autovcoder'

bugs = [
    'Bug1_FSM_CWE1245',
    'Bug2_EdgeDetect_CWE1271',
    'Bug3_FreqDiv_CWE1272',
    'Bug4_RightShifter_CWE1254',
    'Bug5_TrafficLight_CWE1245',
    'Bug6_Width8to16_CWE1272',
    'Bug7_PulseDetect_CWE1271',
    'Bug8_JCCounter_CWE1245',
    'Bug9_Accu_CWE1272',
    'Bug10_SignalGen_CWE1272',
]

def extract_first_module(code):
    """Extract only the first complete module definition."""
    lines = code.split('\n')
    result = []
    in_module = False
    module_count = 0
    depth = 0

    for line in lines:
        stripped = line.strip()

        # Detect module start
        if re.match(r'^module\s+\w+', stripped):
            if module_count == 0:
                in_module = True
                module_count += 1
                depth = 1
                result.append(line)
            else:
                # Second module — stop here
                break
            continue

        if in_module:
            # Track nested begin/end for depth
            depth += stripped.count('begin') - stripped.count('end')
            result.append(line)

            # Detect endmodule
            if stripped == 'endmodule' or stripped.startswith('endmodule'):
                break

    return '\n'.join(result)

for bugname in bugs:
    infile  = f'{BASE}/rag_generated_{bugname}.v'
    outfile = f'{BASE}/rag_fixed_{bugname}.v'

    if not os.path.exists(infile):
        print(f'MISSING: {infile}')
        continue

    with open(infile) as f:
        code = f.read()

    fixed = extract_first_module(code)

    with open(outfile, 'w') as f:
        f.write(fixed)

    # Count modules in original vs fixed
    orig_modules = len(re.findall(r'^module\s+\w+', code, re.MULTILINE))
    fixed_modules = len(re.findall(r'^module\s+\w+', fixed, re.MULTILINE))
    print(f'{bugname}: {orig_modules} modules -> {fixed_modules} module ({len(fixed)} chars)')

print('\nDone. Fixed files saved as rag_fixed_*.v')
