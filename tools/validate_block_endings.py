"""Check block endings before any statement runs, including in nested blocks."""
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
EXE = Path(os.environ.get('CLARO_EXE', ROOT / ('claro.exe' if os.name == 'nt' else 'claro'))).resolve()


def verify(source, output=None, error=None, line=1):
    script.write_text(source, encoding='utf-8')
    for mode in ('check', 'run', 'typecheck'):
        result = subprocess.run([str(EXE), mode, str(script)], cwd=script.parent,
                                capture_output=True, text=True, timeout=5)
        actual = result.stdout + result.stderr
        if error:
            location = script.as_posix() if mode == 'run' else str(script)
            expected = f'{location}:{line}: {error}\n'
        else:
            expected = {'check': 'OK\n', 'typecheck': 'Type check OK\n', 'run': output}[mode]
        assert (result.returncode, actual) == (int(bool(error)), expected), (
            source, mode, result.returncode, actual, expected)


with tempfile.TemporaryDirectory() as tmp:
    script = Path(tmp) / 'blocks.claro'
    for opener, closing, output in [
        ('DO 2 TIMES', 'END', 'Hi\nHi\n'), ('IF YES', 'END', 'Hi\n'),
        ('FOR i FROM 1 TO 2', 'END', 'Hi\nHi\n'), ('TEACH hello', 'END', ''),
        ('REPEAT', 'UNTIL YES', 'Hi\n'), ('TRY', 'ENDTRY', 'Hi\n'),
        ('COMMENT', 'ENDCOMMENT', ''), ('CLASS Box', 'ENDCLASS', ''),
        ('START TASK worker', 'ENDTASK', 'Hi\n'),
    ]:
        body = opener + '\n    SAY "Hi"\n'
        verify(body, error=f'{opener.split()[0]} block opened here needs {closing.split()[0]}')
        verify(body + closing + '\n', output)
    nested = 'SAY "before"\nDO 2 TIMES\nIF YES\nSAY "Hi"\nENDIF\n'
    verify(nested, error='DO block opened here needs END', line=2)
    verify(nested + 'DONE\n', 'before\nHi\nHi\n')
    verify('TEACH greet\nSAY "Hello"\nLEARNED\nDO greet\n', 'Hello\n')
    verify('IF NO\nDONE\n', error='unexpected DONE', line=2)
    verify('END\n', error='unexpected END')
    verify('IF YES\n    REPEAT\n        SAY "once"\n    UNTIL YES\nEND\n', 'once\n')
    verify('REPEAT\nEND\n', error='REPEAT block opened here needs UNTIL')
    verify('REPEAT\nUNTIL\n', error='UNTIL needs a stopping condition.', line=2)
    (script.parent / 'child.claro').write_text('IF YES\nSAY "unexpected"\n')
    script.write_text('IMPORT "child.claro"\n')
    result = subprocess.run([str(EXE), 'run', str(script)], cwd=script.parent,
                            capture_output=True, text=True, timeout=5)
    assert (result.returncode, result.stdout, result.stderr) == (
        1, '', 'child.claro:1: IF block opened here needs END\n'), result
print('PASS: block endings, nesting, compatibility syntax and imported file location')
