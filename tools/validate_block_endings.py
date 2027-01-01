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
    verify('IF NO\n    SAY 1\nELSE\n    SAY 2\nELSE\n    SAY 3\nEND\n', error='This IF already has an ELSE on line 3. Remove the second ELSE or start a new IF.', line=5)
    verify('TRY\nSAY 1\nCATCH\nSAY 2\nCATCH\nSAY 3\nENDTRY\n', error='This TRY already has a CATCH on line 3. Keep just one CATCH.', line=5)
    verify('ELSE\n', error='ELSE needs an IF. Put ELSE before the END of your IF.', line=1)
    verify('CATCH\n', error='CATCH needs a TRY. Put CATCH before ENDTRY.', line=1)
    verify('IF NO\nDONE\n', error='DONE cannot close the IF on line 1. Use END instead.', line=2)
    verify('END\n', error='There is no open block for END. Remove this extra END.', line=1)
    verify('IF NO\n    SAY 1\nELSE\n    SAY 2\nEND\n', '2\n')
    verify('TRY\nSAY 1\nCATCH\nSAY 2\nENDTRY\n', '1\n')
    verify('IF NO\n    SAY 1\nELSE\n    SAY 2\nEND\n', '2\n')
    verify('TRY\n    SAY 1\nCATCH\n    SAY 2\nENDTRY\n', '1\n')
    verify('IF NO\nEND\n', '')
    verify('SAY 1\n', '1\n')
    verify('IF NO\nELSE\n  IF NO\n  ELSE\n    SAY 4\n  END\nEND\n', '4\n')
    verify('IF NO\nELSE\nEND\nIF NO\nELSE\nSAY 5\nEND\n', '5\n')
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