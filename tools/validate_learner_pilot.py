#!/usr/bin/env python3
"""Exercise learner tasks, input timing and recovery; never simulate feedback."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
MODES = ('check', 'typecheck', 'run')


def exercise(exe, path, code, output, answer='', error=None, modes=MODES):
    path.write_text(code, encoding='utf-8')
    for mode in modes:
        result = subprocess.run([str(exe), mode, path.name], cwd=path.parent, input=answer,
                                text=True, capture_output=True, timeout=12)
        expected = error or {'check': 'OK\n', 'typecheck': 'Type check OK\n', 'run': output}[mode]
        actual = result.stdout + result.stderr
        assert (result.returncode, actual) == (int(bool(error)), expected), (mode, code, actual, expected)
        assert not re.search(r'[\x00-\x09\x0b-\x1f\x7f]', actual), repr(actual)


def prompt_before_input(exe, path, task):
    path.write_text(task['code'], encoding='utf-8')
    with ThreadPoolExecutor(1) as reader, subprocess.Popen(
            [str(exe), path.name], cwd=path.parent, stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) as child:
        try:
            prompt = reader.submit(child.stdout.readline).result(timeout=12)
            assert prompt == 'Name? \n' and child.poll() is None, repr(prompt)
            child.stdin.write(task['input'])
            child.stdin.close()
            assert child.wait(timeout=12) == 0
            assert prompt + child.stdout.read() == task['output']
        finally:
            if child.poll() is None:
                child.kill()
    print('PASS: prompt received before input')


def main():
    tasks = json.loads((ROOT/'tests/learner_pilot.json').read_text(encoding='utf-8'))
    guide = (ROOT/'docs/LEARNER_PILOT.md').read_text(encoding='utf-8')
    assert re.findall(r'```claro\n(.*?)```', guide, re.S) == [t['code'] for t in tasks]
    assert len(tasks) == 6
    with tempfile.TemporaryDirectory(prefix='Claro pilot ') as tmp:
        work = Path(tmp)
        override = os.environ.get('CLARO_EXE')
        exe = Path(override).resolve() if override else work / ('claro.exe' if os.name == 'nt' else 'claro')
        if not override:
            subprocess.run(shlex.split(os.environ.get('CLARO_CC', 'gcc')) +
                           ['-std=c89', '-pedantic-errors', str(ROOT/'src/claro.c'), '-o', str(exe), '-lm'], check=True)
        path = work/'practice.claro'
        pilot = ROOT / 'docs' / 'practice'
        guide_text = (pilot / 'START.txt').read_text(encoding='utf-8')
        assert max(map(len, guide_text.splitlines())) <= 72
        assert sorted(p.name for p in pilot.glob('*.claro')) == [f'{i}.claro' for i in range(1, 7)]
        for i, task in enumerate(tasks, 1):
            starter = pilot / f'{i}.claro'
            assert starter.name in guide_text and starter.read_text(encoding='utf-8') == task['code']
            exercise(exe, path, task['code'], task['output'], task['input'])
            print('PASS pilot code:', task['name'])
        assert (work/'practice.txt').read_text() == 'My first file'
        prompt_before_input(exe, path, tasks[1])
        exercise(exe, path, tasks[0]['code'].replace('Hello!', 'Hi!'), 'Hi!\n')
        exercise(exe, path, tasks[1]['code'], 'Name? \nHello Jo\n', 'Jo\n')
        exercise(exe, path, tasks[2]['code'].replace('2', '5'), '6\n')
        exercise(exe, path, tasks[3]['code'].replace('2', '0'), 'One or less\n')
        exercise(exe, path, tasks[4]['code'].replace('3', '2'), 'Again\nAgain\n')
        mistake = tasks[0]['code'].replace('SAY', 'PRNT')
        hint = 'I do not know the command "PRNT". Did you mean "SAY"?'
        exercise(exe, path, mistake, '', error=f'practice.claro:1: {hint}\n')
        exercise(exe, path, tasks[0]['code'], 'Hello!\n')
        exercise(exe, path, 'TRY\n' + mistake + 'CATCH\nSAY LASTERRORLINE\nENDTRY\n', '2\n', modes=('run',))
        exercise(exe, path, 'SDL OPEN 640 480 "Demo"\n', '',
                 error='practice.claro:1: SDL is not available in this build of Claro.\n')
        print('PASS: five edits, typo hint, repair and caught line')
    print('Human usability/accessibility: NOT TESTED')


if __name__ == '__main__':
    main()
