"""The same grammar must reject malformed expressions without executing code."""
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
EXE = Path(os.environ.get('CLARO_EXE', ROOT / ('claro.exe' if os.name == 'nt' else 'claro'))).resolve()


def verify(source, output='', error=None, line=1, modes=('check', 'typecheck', 'run')):
    script.write_text(source + '\n', encoding='utf-8')
    for mode in modes:
        result = subprocess.run([str(EXE), mode, script.name], cwd=script.parent,
                                input='', capture_output=True, text=True, timeout=5)
        expected = {'check': 'OK\n', 'typecheck': 'Type check OK\n', 'run': output}[mode]
        if error:
            expected = f'{script.name}:{line}: {error}\n'
        assert (result.returncode, result.stdout + result.stderr) == (int(bool(error)), expected), (
            mode, source, result.returncode, result.stdout, result.stderr, expected)


operand = 'This expression needs a value after the operator.'
closing = 'This expression needs a closing parenthesis: ).'
with tempfile.TemporaryDirectory() as tmp:
    script = Path(tmp) / 'expr.claro'
    for expr, message in [
        ('2 +', operand), ('(2 + 3', closing),
        ('2 3', 'Unexpected text after this expression: 3. Put an operator between values.'),
        ('"unfinished', 'Text is missing a closing quote. Add a double quote at the end.'),
        ('2 + *', 'This expression needs a value before *.'),
        ('2 + )', 'This expression needs a value before the closing parenthesis.'),
        ('2 + 3)', 'Unexpected closing parenthesis. Remove the extra ).'),
        ('"a" "b"', 'Unexpected text after this expression: "b". Put an operator between values.'),
        ('YES AND', operand), ('NOT', operand), ('1 / 0 +', operand),
    ]:
        verify('SAY ' + expr, error=message)
        verify('SAY "must not print"\nSAY ' + expr, error=message, line=2)
    verify('SET score 2 +', error=operand)
    verify('SET score TO (2 + 3', error=closing)
    verify('SET score NUMBER 2 3', error='Unexpected text after this expression: 3. Put an operator between values.')
    verify('SET items LIST\nSET lookup MAP\nSET score TO (2 + 3)\nSAY score', '5\n')
    verify('SET score AS NUMBER TO 2 + 3\nSAY score', '5\n')
    verify('IF (2 + 3\nSAY 1\nEND', error=closing)
    verify('DO 2 + TIMES\nSAY 1\nEND', error=operand)
    verify('REPEAT\nSAY 1\nUNTIL 1 +', error=operand, line=3)
    verify('IF NO\nSAY 2 +\nEND', error=operand, line=2)
    verify('TEACH demo\nSAY 2 +\nEND\nDO demo', error=operand, line=2)
    verify('TRY\nSAY 2 +\nCATCH\nSAY LASTERRORLINE\nENDTRY', '2\n', modes=('run',))
    verify('SAY (2 + 3) * 4\nSAY 2 * -3\nSAY NOT NO AND (3 >= 2)', '20\n-6\nYES\n')
    verify('SAY "2 + (" + "3"\nSAY "Hello " + "Ada"', '2 + (3\nHello Ada\n')
    verify('SET n 2\nIF n IS 2\nDO n TIMES\nSAY 8 / n\nEND\nEND', '4\n4\n')
    verify('SET n 0\nSAY 8 / n', modes=('check', 'typecheck'))
    verify('SET n 0\nSAY 8 / n', error='Cannot divide by zero. Use a number other than zero after /.',
           line=2, modes=('run',))
    verify('ASK "Name?" name\nSAY "Hello " + name', modes=('check', 'typecheck'))
print('PASS: shared expression grammar, no premature evaluation and repaired programs')
