"""Run the decimal lesson and pin numeric equality independently of display."""
import os
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
EXE = Path(os.environ.get('CLARO_EXE', ROOT / ('claro.exe' if os.name == 'nt' else 'claro'))).resolve()


def verify(source, expected):
    script.write_text(source, encoding='utf-8')
    for mode, output in [('check', 'OK\n'), ('typecheck', 'Type check OK\n'), ('run', expected)]:
        proc = subprocess.run([str(EXE), mode, script.name], cwd=script.parent,
                              text=True, capture_output=True, timeout=5)
        assert (proc.returncode, proc.stdout, proc.stderr) == (0, output, ''), (
            mode, source, proc.returncode, proc.stdout, proc.stderr, output)


with tempfile.TemporaryDirectory() as tmp:
    script = Path(tmp) / 'decimals.claro'
    verify('SAY 0.1 + 0.2 = 0.3\nSAY 0.1 + 0.2 IS 0.3\nSAY 0.1 + 0.2 != 0.3\n'
           'SAY 0.25 + 0.5 = 0.75\nSAY 1 = 1.000000000001\n', 'NO\nNO\nYES\nYES\nNO\n')
    print('PASS: exact comparisons and representable fractions')
    guide = ROOT / 'docs/DECIMALS.md'
    assert guide.is_file(), 'Missing executable lesson: docs/DECIMALS.md'
    doc = guide.read_text(encoding='utf-8')
    snippets = re.findall(r'```claro\n(.*?)```', doc, re.S)
    outputs = re.findall(r'```text\n(.*?)```', doc, re.S)
    assert outputs == ['0.3\nNO\n', 'YES\n', 'YES\nNO\n'] and len(snippets) == len(outputs)
    for code, output in zip(snippets, outputs):
        verify(code, output)
    verify(snippets[1].replace('SET cents 10 + 20', 'SET cents 10 + 21'), 'NO\n')
    verify(snippets[2].replace('SET reading 0.1 + 0.2', 'SET reading 0.299'), 'YES\nNO\n')
    verify(snippets[2].replace('SET reading 0.1 + 0.2', 'SET reading 0.301'), 'YES\nNO\n')
    verify(snippets[2].replace('SET reading 0.1 + 0.2', 'SET reading 0.298'), 'NO\nNO\n')
print('PASS: decimal lesson, one-cent difference and inclusive measurement limits')
