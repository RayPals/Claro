"""Exercise the real CLI against isolated suites and audit shipped golden pairs."""
from pathlib import Path
import argparse
import os
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
EXE = Path(os.environ.get('CLARO_EXE', ROOT / ('claro.exe' if os.name == 'nt' else 'claro'))).resolve()


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--sanitize', action='store_true', help='also isolate every golden test under Linux sanitizers')
args = parser.parse_args()


def run(work, *args):
    result = subprocess.run([str(EXE), 'test', *args], cwd=work, input='',
                            text=True, capture_output=True, timeout=30)
    output = result.stdout + result.stderr
    assert not any(s in output for s in ('Sanitizer', 'runtime error:')), output
    return result.returncode, output


def suite(files, counts, status, *messages):
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        tests = work / 'tests'
        tests.mkdir()
        for name, data in files.items():
            path = tests / name
            if data is None:
                path.mkdir()
            else:
                path.write_bytes(data)
        rc, out = run(work, '--verbose')
        assert rc == status and counts in out, (files, rc, out)
        assert all(m in out for m in messages), out
        assert 'backup' not in out and 'folder.claro' not in out, out


pair = {'a.claro': b'SAY "yes"\n', 'a.out': b'yes\r\n'}
suite({**pair, 'skip.claro': b'SAY 9', 'backup.claro.bak': b'SAY 1', 'folder.claro': None},
      '1 passed, 0 failed, 1 skipped', 0, 'SKIP tests/skip.claro', 'PASS: 0 failure(s)')
suite({}, '0 passed, 0 failed, 0 skipped', 1, 'No golden tests ran')
suite({'skip.claro': b'SAY 1'}, '0 passed, 0 failed, 1 skipped', 1, 'No golden tests ran')
suite({**pair, 'a.out': b'no\n'}, '0 passed, 1 failed, 0 skipped', 1, 'FAIL tests/a.claro')
suite({**pair, 'a.out': None}, '0 passed, 1 failed, 0 skipped', 1, 'tests/a.out')
suite({'blank.claro': b'SET n 1\n', 'blank.out': b''}, '1 passed, 0 failed, 0 skipped', 0)
suite({'bad.claro': b'SAY 1 / 0\n', 'bad.out': b''}, '0 passed, 1 failed, 0 skipped', 1)

fixtures = ROOT / 'tests'
expected = set((fixtures / 'golden.txt').read_text().splitlines())
outputs = {p.stem for p in fixtures.glob('*.out') if p.is_file()}
scripts = {p.stem for p in fixtures.glob('*.claro') if p.is_file()}
assert expected and outputs == expected, ('golden.txt differs from .out files', sorted(expected ^ outputs))
assert not outputs - scripts, ('missing .claro files', sorted(outputs - scripts))
rc, out = run(ROOT, '--verbose')
assert rc == 0, out
for tag, names in [('PASS', expected), ('SKIP', scripts - expected)]:
    paths = [line[len(tag) + 1:].split(' (no .out file)')[0] for line in out.splitlines() if line.startswith(tag + ' ')]
    assert sorted(paths) == sorted('tests/' + name + '.claro' for name in names), (tag, paths)
assert f'{len(expected)} passed, 0 failed, {len(scripts - expected)} skipped' in out, out
print(f'PASS: runner edge cases and {len(expected)} golden pairs among {len(scripts)} top-level scripts')

if args.sanitize:
    failures = []
    logs = Path(tempfile.mkdtemp(prefix='claro-golden-logs-'))
    with tempfile.TemporaryDirectory() as tmp:
        binary = Path(tmp) / 'claro-asan'
        subprocess.run(['gcc', '-std=c89', '-pedantic-errors', '-g', '-no-pie',
                        '-fsanitize=address,undefined', str(ROOT / 'src/claro.c'),
                        '-o', str(binary), '-lm'], check=True)
        for name in sorted(expected):
            with tempfile.TemporaryDirectory(dir=tmp) as directory:
                work = Path(directory)
                for folder in ('lib', 'tests'):
                    shutil.copytree(ROOT / folder, work / folder, ignore=shutil.ignore_patterns('*.out'))
                shutil.copy(fixtures / (name + '.out'), work / 'tests')
                result = subprocess.run([str(binary), 'test'], cwd=work, capture_output=True,
                                        text=True, input='', timeout=30, env=dict(os.environ,
                                        ASAN_OPTIONS='detect_leaks=1', UBSAN_OPTIONS='halt_on_error=1'))
                output = result.stdout + result.stderr
                if (result.returncode or 'Sanitizer' in output or 'runtime error:' in output
                        or f'PASS tests/{name}.claro\n' not in output):
                    failures.append(name)
                    (logs / (name + '.log')).write_text(output)
                    print('FAIL:', name)
    print(f'{len(failures)} failures among {len(expected)} sanitized fixtures. Logs: {logs}')
    raise SystemExit(int(bool(failures)))
