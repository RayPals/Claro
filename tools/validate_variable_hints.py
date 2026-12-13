"""Check exact typo hints, repairs, and nested error locations."""
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
EXE = Path(os.environ.get('CLARO_EXE', ROOT / ('claro.exe' if os.name == 'nt' else 'claro'))).resolve()


def verify(mode, source, stdout='', stderr='', status=0):
    path = work / 'variable.claro'
    path.write_text(source + '\n', encoding='utf-8')
    result = subprocess.run([str(EXE), mode, path.name], cwd=work, capture_output=True,
                            text=True, timeout=5)
    assert (result.returncode, result.stdout, result.stderr) == (status, stdout, stderr), (
        mode, source, result.returncode, result.stdout, result.stderr, stdout, stderr)


def mistake(source, line, word, suggestion=None):
    message = f'variable.claro:{line}: I do not know the variable "{word}" yet.'
    if suggestion:
        message += f' Did you mean "{suggestion}"?'
    verify('run', source, stderr=message + '\n', status=1)
    verify('check', source, stdout=message + '\n', status=1)


with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    mistake('SET score 5\nSAY scroe', 2, 'scroe', 'score')
    mistake('SET score 5\nSAY Score', 2, 'Score', 'score')
    mistake('SET score 5\nSAY temperature', 2, 'temperature')
    mistake('SET score NUMBER 5\nSAY a_type_score', 2, 'a_type_score')
    mistake('SET ' + 'x' * 255 + ' 1\nSAY ' + 'x' * 256, 2, 'x' * 256)
    mistake('SET cat 1\nSET cut 2\nSAY cot', 3, 'cot')
    mistake('SET score 1\nSET scores 2\nSAY scor', 3, 'scor', 'score')
    mistake('TEACH show points\nSAY pionts\nEND\nDO show 7', 2, 'pionts', 'points')
    for mode, expected in [('check', 'OK\n'), ('typecheck', 'Type check OK\n'), ('run', '5\n')]:
        verify(mode, 'SET score 5\nSAY score', expected)
    verify('run', 'SET score 5\nSAY "scroe"', 'scroe\n')
    verify('run', 'SET score 5\nSET scroe 9\nSAY scroe', '9\n')
    child = work / 'scores.claro'
    child.write_text('TEACH show points\nSAY pionts\nEND\n', encoding='utf-8')
    call = 'IMPORT "scores.claro" AS game\nDO game.show 7'
    hint = 'I do not know the variable "pionts" yet. Did you mean "points"?'
    verify('run', call, stderr='scores.claro:2: ' + hint + '\n', status=1)
    verify('run', 'IMPORT "scores.claro" AS game\nTRY\nDO game.show 7\nCATCH\n'
           'SAY LASTERRORFILE\nSAY LASTERRORLINE\nSAY LASTERROR\nENDTRY',
           'scores.claro\n2\n' + hint + '\n')
    child.write_text('TEACH show points\nSAY points\nEND\n', encoding='utf-8')
    verify('run', call, '7\n')
print('PASS: spelling hints, ambiguous names, repairs and imported error metadata')
