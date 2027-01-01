"""Verify make selects only the host runtime and checks that exact executable."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def run(*args):
    return subprocess.check_output(args, cwd=work, text=True, timeout=90, env=env)


env = os.environ.copy()
env.pop('CLARO_EXE', None)
with tempfile.TemporaryDirectory(prefix='Claro native build ') as folder:
    work = Path(folder)
    (work / 'src').mkdir()
    for path in ('Makefile', 'src/claro.c'):
        shutil.copy2(ROOT / path, work / path)
    run('make', '-s', 'all')
    name, wrong = ('claro.exe', 'claro') if os.name == 'nt' else ('claro', 'claro.exe')
    assert not (work / wrong).exists(), f'Unexpected host build output: {wrong}'
    binary = work / name
    assert (binary.read_bytes()[:2] == b'MZ') == (os.name == 'nt'), 'Wrong host executable format'
    assert run(str(binary), '--version').startswith('Claro v')
    (work / 'tests').mkdir()
    (work / 'tests/probe.claro').write_bytes(b'SAY 42\r\n')
    (work / 'tests/probe.out').write_bytes(b'42\r\n')
    assert '1 passed, 0 failed, 0 skipped' in run('make', '-s', 'test')
    print('PASS: clean native make and CRLF fixture:', name)
