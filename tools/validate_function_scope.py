"""Check call frames, including error unwinding and recursive calls."""
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
EXE = Path(os.environ.get('CLARO_EXE', ROOT / ('claro.exe' if os.name == 'nt' else 'claro'))).resolve()


def verify(source, expected, modes=('run', 'check', 'typecheck'), error=False):
    script.write_text(source + '\n', encoding='utf-8')
    for mode in modes:
        result = subprocess.run([str(EXE), mode, script.name], cwd=script.parent,
                                text=True, capture_output=True, timeout=8)
        output = expected if error or mode == 'run' else {'check': 'OK\n', 'typecheck': 'Type check OK\n'}[mode]
        assert (result.returncode, result.stdout + result.stderr) == (int(error), output), (
            mode, source, result.returncode, result.stdout, result.stderr, output)


with tempfile.TemporaryDirectory() as tmp:
    script = Path(tmp) / 'scope.claro'
    verify('SET score 99\nTEACH show score\nSAY score\nEND\nDO show 5\nSAY score', '5\n99\n')
    verify('TEACH add a b\nRETURN a + b\nEND\nDO add 2 3\nSAY a',
           'scope.claro:5: I do not know the variable "a" yet.\n', ('run', 'check'), True)
    verify('TEACH demo\nSET scratch 9\nEND\nDO demo\nSAY scratch',
           'scope.claro:5: I do not know the variable "scratch" yet.\n', ('run', 'check'), True)
    verify('SET count 0\nTEACH bump\nSET count count + 1\nEND\nDO bump\nSAY count', '1\n')
    verify('SET n 88\nTEACH walk n\nIF n > 0\nSET next n - 1\nDO walk next\nEND\nSAY n\nEND\nDO walk 3\nSAY n',
           '0\n1\n2\n3\n88\n')
    verify('SET n 42\nTEACH inner n\nRETURN n + 1\nEND\nTEACH outer n\nDO inner 4\nRETURN RESULT + n\nEND\nDO outer 7\nSAY RESULT\nSAY n', '12\n42\n')
    verify('SET label "outer"\nTEACH greet TAKES label\nSET label label + "!"\nRETURN label\nLEARNED\nCALL greet WITH "Ada"\nSAY RESULT\nCALL greet WITH "Lin"\nSAY RESULT\nSAY label', 'Ada!\nLin!\nouter\n')
    verify('SET n NUMBER 42\nTEACH show n\nSET n "inner"\nSAY n\nEND\nDO show 5\nSAY n', 'inner\n42\n')
    verify('SET n 42\nTEACH fail n\nSET temp "temporary"\nSAY 1 / 0\nEND\nTRY\nDO fail 5\nCATCH\nSAY LASTERRORLINE\nSAY n\nENDTRY', '4\n42\n')
    verify('SET n NUMBER 42\nTEACH change n\nSET n TEXT "inside"\nEND\nDO change 5\nSET n 64\nSAY n', '64\n')
    verify('SET score 99\nCLASS Box\nHAS score NUMBER\nTEACH put x\nSET score x\nEND\nEND\nNEW Box box\nDO box.put 7\nSAY score\nSAY box.score', '99\n7\n', ('run', 'typecheck'))
print('PASS: parameter shadowing, local lifetime, nested calls, recursion, returns and errors')
