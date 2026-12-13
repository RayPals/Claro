"""Verify argument counts before entering a user function."""
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
EXE = Path(os.environ.get('CLARO_EXE', ROOT / ('claro.exe' if os.name == 'nt' else 'claro'))).resolve()


def verify(source, output='', error=None, line=4, modes=('run', 'check', 'typecheck')):
    script.write_text(source + '\n', encoding='utf-8')
    for mode in modes:
        result = subprocess.run([str(EXE), mode, script.name], cwd=script.parent,
                                capture_output=True, text=True, timeout=5)
        expected = {'check': 'OK\n', 'typecheck': 'Type check OK\n', 'run': output}[mode]
        if error:
            expected = f'{script.name}:{line}: {error}\n'
        assert (result.returncode, result.stdout + result.stderr) == (int(bool(error)), expected), (
            mode, source, result.returncode, result.stdout, result.stderr, expected)


with tempfile.TemporaryDirectory() as tmp:
    script = Path(tmp) / 'arity.claro'
    add = 'TEACH add a b\n    RETURN a + b\nEND\n'
    loud = 'TEACH add a b\n    SAY "entered"\nEND\n'
    missing = 'Function add needs 2 arguments, but this call gives 1. Add the missing argument.'
    extra = 'Function add only accepts 2 arguments, but this call gives 3. Remove the extra argument.'
    verify(add + 'DO add 2', error=missing)
    for call in ('DO add 2', 'CALL add WITH 2'):
        verify(loud + call, error=missing)
    for call in ('DO add 2 3 4', 'CALL add WITH 2, 3, 4'):
        verify(loud + call, error=extra)
    verify(loud + 'CALL add WITH', error='Function add needs 2 arguments, but this call gives 0. Add the missing arguments.')
    verify('TEACH greet name\nSAY name\nEND\nDO greet',
           error='Function greet needs 1 argument, but this call gives 0. Add the missing argument.')
    verify('TEACH hello\nSAY "Hi"\nEND\nDO hello 1',
           error='Function hello only accepts 0 arguments, but this call gives 1. Remove the extra argument.')
    verify('DO add 2\n' + loud, error=missing, line=1)
    verify(loud + 'TRY\nDO add 2\nCATCH\nSAY LASTERRORLINE\nSAY LASTERROR\nENDTRY',
           '5\n' + missing + '\n', modes=('run',))
    verify(add + 'DO add 2 3\nSAY RESULT', '5\n')
    verify(add + 'DO add 2, 3\nSAY RESULT', '5\n')
    verify('TEACH add TAKES a, b\nRETURN a + b\nLEARNED\nCALL add WITH 2, 3\nSAY RESULT', '5\n')
    verify('TEACH greet a b\nSAY a + b\nEND\nDO greet "Hello, " "Ada"', 'Hello, Ada\n')
    verify('TEACH hello\nSAY "Hi"\nEND\nDO hello\nCALL hello', 'Hi\nHi\n')
    verify(loud + 'DO add 2,', error='An argument is missing. Put a value on each side of the comma.')
    method = 'CLASS Box\nTEACH show item\nSAY item\nEND\nEND\nNEW Box box\n'
    verify(method + 'DO box.show', line=7, modes=('run', 'typecheck'),
           error='Method Box.show needs 1 argument, but this call gives 0. Add the missing argument.')
    verify(method + 'CALL box.show WITH 1, 2', line=7, modes=('run', 'typecheck'),
           error='Method Box.show only accepts 1 argument, but this call gives 2. Remove the extra argument.')
    verify(method + 'DO box.show 3', '3\n')
print('PASS: function argument counts, call locations, recovery and compatibility')
