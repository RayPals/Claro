#!/usr/bin/env python3
"""Claro JSON editor bridge. Only inspect metadata or check source; never run it."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
EXE = Path(os.environ.get('CLARO_EXE', ROOT / ('claro.exe' if os.name == 'nt' else 'claro'))).resolve()
USAGE = 'Usage: claro_lsp_stub.py metadata | completions | vscode-snippets | diagnostics [--stdin] file.claro'


def invoke(*args):
    return subprocess.run([str(EXE), *args], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, encoding='utf-8', timeout=10)


def diagnostics(path, label):
    if not path.is_file():
        raise ValueError(f'Not a source file: {label}')
    found = {}
    for command, success in [('check', 'OK'), ('typecheck', 'Type check OK')]:
        result = invoke(command, str(path))
        lines = result.stdout.strip().splitlines()
        if result.returncode == 0 and lines == [success]:
            continue
        if result.returncode != 1 or not lines:
            raise ValueError(f'{command} failed ({result.returncode}): {result.stdout.strip()}')
        for line in lines:
            match = re.fullmatch(r'(.+?):(\d+):\s*(.+)', line)
            if not match:
                raise ValueError(f'{command}: {line}')
            filename, number, message = match.groups()
            if filename.replace('\\', '/') == path.as_posix():
                filename = label
            filename = filename.replace('\\', '/')
            key = filename, int(number), message
            source = 'claro ' + command
            item = found.setdefault(key, dict(source=source, file=filename, line=int(number),
                                              severity='error', message=message, sources=[]))
            if source not in item['sources']:
                item['sources'].append(source)
    return sorted(found.values(), key=lambda item: (item['file'], item['line']))


def request(args):
    if len(args) == 2 and args[0] == 'diagnostics' and args[1] != '--stdin':
        return diagnostics(Path(args[1]).absolute(), args[1])
    if len(args) == 3 and args[:2] == ['diagnostics', '--stdin']:
        with tempfile.TemporaryDirectory() as folder:
            draft = Path(folder) / 'buffer.claro'
            draft.write_bytes(sys.stdin.buffer.read())
            return diagnostics(draft, args[2])
    if len(args) != 1 or args[0] not in ('metadata', 'completions', 'vscode-snippets'):
        raise ValueError(USAGE)
    result = invoke('ide')
    if result.returncode:
        raise ValueError('claro ide failed: ' + result.stdout.strip())
    data = json.loads(result.stdout)
    if args[0] == 'metadata':
        return data
    if args[0] == 'completions':
        return {key: data[key] for key in ('keywords', 'types')}
    return {s['name']: dict(scope='claro', prefix=s['prefix'], body=s['body'].splitlines())
            for s in data['snippets']}


if __name__ == '__main__':
    if sys.argv[1:] in ([], ['--help'], ['help']):
        print(USAGE)
    else:
        try:
            print(json.dumps(request(sys.argv[1:]), indent=2))
        except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired) as exc:
            print(json.dumps({'error': str(exc)}), file=sys.stderr)
            sys.exit(2)
