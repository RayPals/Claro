#!/usr/bin/env python3
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HELPER = ROOT / "support" / "lsp" / "claro_lsp_stub.py"
EXE = Path(os.environ.get("CLARO_EXE", ROOT / ("claro.exe" if os.name == "nt" else "claro"))).resolve()


def fail(message):
    raise SystemExit(message)


def run_helper(*args):
    result = subprocess.run([sys.executable, str(HELPER), *args], cwd=ROOT, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if result.returncode != 0:
        fail(result.stdout)
    return result.stdout


def main():
    if not HELPER.exists():
        fail(f"Missing LSP helper: {HELPER}")
    if not EXE.exists():
        fail(f"Missing Claro executable: {EXE}")

    metadata = json.loads(run_helper("metadata"))
    if metadata.get("language") != "Claro":
        fail("metadata must describe Claro")
    if ".claro" not in metadata.get("file_extensions", []):
        fail("metadata must include .claro")
    if not any(cmd.get("name") == "typecheck" for cmd in metadata.get("commands", [])):
        fail("metadata must include typecheck command")

    completions = json.loads(run_helper("completions"))
    if "SAY" not in completions.get("keywords", []):
        fail("completions must include SAY")
    if "LIST OF TEXT" not in completions.get("types", []):
        fail("completions must include typed containers")

    with tempfile.TemporaryDirectory() as td:
        bad = Path(td) / "bad_lsp.claro"
        bad.write_text("SET score AS NUMBER TO 1\nSET score TO \"oops\"\n", encoding="utf-8")
        diagnostics = json.loads(run_helper("diagnostics", str(bad)))
    if not diagnostics:
        fail("diagnostics must report type errors")
    first = diagnostics[0]
    for key in ["source", "file", "line", "severity", "message"]:
        if key not in first:
            fail(f"diagnostic is missing {key}")
    if first["source"] != "claro typecheck":
        fail("type mismatch should come from claro typecheck")
    if first["line"] != 2:
        fail(f"expected type diagnostic on line 2, got {first['line']}")
    if "NUMBER" not in first["message"] or "TEXT" not in first["message"]:
        fail(f"diagnostic should preserve type mismatch message: {first['message']}")

    native = json.loads(subprocess.check_output([str(EXE), 'ide'], text=True, timeout=10))
    assert metadata == native, ('metadata drift', metadata['version'], native['version'])
    assert completions == {k: native[k] for k in ('keywords', 'types')}
    assert {'ADD', 'FOR EACH', 'READ FILE', 'WRITE FILE', 'DRAW TEXT', 'RETURNS'} <= set(completions['keywords'])
    exported = json.loads(run_helper('vscode-snippets'))
    assert len(exported) == len(native['snippets'])
    extension = ROOT / 'support' / 'vscode'
    package = json.loads((extension/'package.json').read_text())
    assert not {'main', 'browser', 'scripts', 'dependencies'}.intersection(package)
    contributions = package['contributes']
    language, = contributions['languages']
    assert language['id'] == 'claro' and language['extensions'] == ['.claro']
    grammar, = contributions['grammars']
    assert grammar['language'] == 'claro' and grammar['scopeName'] == json.loads(
        (extension/grammar['path']).read_text())['scopeName']
    snippet, = contributions['snippets']
    assert snippet['language'] == 'claro'
    assert json.loads((extension/snippet['path']).read_text()) == exported
    with tempfile.TemporaryDirectory() as td:
        work = Path(td)
        script = work / 'my program.claro'
        for item in native['snippets']:
            entry = exported[item['name']]
            assert entry['prefix'] == item['prefix'] and entry['scope'] == 'claro'
            assert '\n'.join(entry['body']) == item['body']
        for name, expected, stdin in [('ask_name', 'Name? \nHello Ada\n', 'Ada\n'),
                                      ('repeat_times', 'Hi\nHi\nHi\n', ''), ('shopping_list', 'milk\n', '')]:
            script.write_text('\n'.join(exported[name]['body']) + '\n', encoding='utf-8')
            for mode in ('check', 'typecheck', 'run'):
                r = subprocess.run([str(EXE), mode, script.name], input=stdin, cwd=work,
                                   capture_output=True, text=True, timeout=5)
                assert r.returncode == 0 and (mode != 'run' or r.stdout == expected), (name, mode, r)

        def invoke(*args, text='', status=0, env=None):
            r = subprocess.run([sys.executable, str(HELPER), *args], cwd=work, input=text,
                               capture_output=True, text=True, timeout=25, env=env)
            assert r.returncode == status, (args, r)
            if status:
                assert not r.stdout and json.loads(r.stderr)['error'], r
                return
            return json.loads(r.stdout)

        original = 'SAY 1\nSAY 2 +\n'
        script.write_text(original, encoding='utf-8')
        issues = invoke('diagnostics', script.name)
        assert len(issues) == 1 and issues[0]['file'] == script.name and issues[0]['line'] == 2, issues
        assert issues[0]['sources'] == ['claro check', 'claro typecheck']
        assert invoke('diagnostics', '--stdin', script.name, text='SAY 1\n') == []
        assert invoke('diagnostics', '--stdin', script.name, text=original) == issues
        assert script.read_text() == original
        assert invoke('diagnostics', '--stdin', 'draft.claro', text='WRITE FILE "marker" WITH "bad"\n') == []
        assert not (work/'marker').exists() and not (work/'draft.claro').exists()
        invoke('diagnostics', 'missing.claro', status=2)
        invoke('metadata', status=2, env=dict(os.environ, CLARO_EXE=str(work/'missing-exe')))
        invoke('diagnostics', status=2)
    print("LSP helper validation OK")


if __name__ == "__main__":
    main()
