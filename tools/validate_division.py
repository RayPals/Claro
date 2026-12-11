"""Check division results, diagnostic locations and caught errors."""
import os
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
exe = Path(os.environ.get('CLARO_EXE', root / ('claro.exe' if os.name == 'nt' else 'claro'))).resolve()
message = 'Cannot divide by zero. Use a number other than zero after /.'
cases = [
    ('SAY 1 / 0', 1, f'probe.claro:1: {message}\n'),
    ('SET n 3\nSAY 8 / (n - 3)\nSAY 99', 1, f'probe.claro:2: {message}\n'),
    ('SAY 9 / 2\nSAY 0 / 2\nSAY 12 / 2 * 3', 0, '4.5\n0\n18\n'),
    ('TRY\nSAY 2 / 0\nCATCH\nSAY LASTERROR\nSAY LASTERRORFILE\nSAY LASTERRORLINE\nENDTRY\nSAY 6 / 2', 0, f'{message}\nprobe.claro\n2\n3\n'),
]
with tempfile.TemporaryDirectory() as work:
    for source, code, expected in cases:
        Path(work, 'probe.claro').write_text(source + '\n', encoding='utf-8')
        result = subprocess.run([exe, 'probe.claro'], cwd=work, text=True, timeout=10,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if (result.returncode, result.stdout) != (code, expected):
            raise SystemExit(f'{source!r}: expected {(code, expected)!r}, got {(result.returncode, result.stdout)!r}')
print(f'PASS: {len(cases)} division cases')
