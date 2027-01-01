# Claro IDE Metadata

Claro includes a small editor-integration command:

```text
claro ide
```

It prints JSON that editor plugins and helper tools can read without scraping docs.

## VS Code starter extension

In VS Code run **Extensions: Install from VSIX...**, select the Claro VSIX,
then open a `.claro` file. Use **Snippets: Insert Snippet** or type `ask`,
`times` or `list` and press Ctrl+Space. Highlighting and snippets work without
running Claro. The extension does not run diagnostics automatically.

To rebuild: run `make`, refresh `support/vscode/claro.code-snippets` from the
`vscode-snippets` command below, then run `vsce package --no-dependencies`
from `support/vscode` with the VS Code extension packaging CLI installed.
Keep generated VSIX files outside the source tree. The extension version is
independent of the Claro build timestamp.

## Fields

- `language`: language display name.
- `version`: Claro version string.
- `file_extensions`: file extensions handled by Claro; currently `.claro`.
- `keywords`: beginner-facing language keywords and multi-word commands.
- `types`: supported static type names, including typed containers such as `LIST OF TEXT` and `MAP OF NUMBER`.
- `commands`: CLI commands useful to editors.
- `snippets`: starter snippets an editor may offer.
- `diagnostics`: diagnostic sources and message format.

## Validation

Run:

```text
python tools/validate_ide_metadata.py
python tools/validate_lsp_helper.py
```

The metadata validator checks that `claro ide` prints valid JSON and includes the required editor-support sections.

The LSP helper validator checks that `support/lsp/claro_lsp_stub.py` can return metadata, completions, and JSON diagnostics from `claro check` plus `claro typecheck`.

## Minimal LSP/helper commands

The helper is intentionally small and command-based so editor plugins can use it without implementing the full Language Server Protocol first:

```text
python support/lsp/claro_lsp_stub.py metadata
python support/lsp/claro_lsp_stub.py completions
python support/lsp/claro_lsp_stub.py diagnostics file.claro
python support/lsp/claro_lsp_stub.py diagnostics --stdin draft.claro < file.claro
python support/lsp/claro_lsp_stub.py vscode-snippets
```

Build Claro first. `CLARO_EXE` overrides the binary. Metadata and completions
come from that binary, not a second keyword list. Paths are relative to the
caller. `--stdin` checks a temporary copy of UTF-8 source and reports the
supplied filename without saving over it. Only `check` and `typecheck` run.
Exit 0 returns JSON on stdout (including errors in source); `[]` means no
reported problems. Exit 2 returns a JSON `error` on stderr for invocation or
file failures. Do not clear existing editor warnings on a failed invocation.

`diagnostics` returns a JSON list with:

- `source`: first checker reporting the issue
- `sources`: all reporting checkers; identical messages on the same line appear once
- `file`: normalized file path
- `line`: 1-based line number
- `severity`: currently `error`
- `message`: beginner-readable Claro diagnostic text

## Recommended editor flow

1. Run `claro ide` or `python support/lsp/claro_lsp_stub.py metadata` once to load keywords, snippets, and command metadata.
2. Use `python support/lsp/claro_lsp_stub.py completions` for simple keyword/type completions.
3. On save, run `python support/lsp/claro_lsp_stub.py diagnostics file.claro`.
4. Show diagnostics using the returned JSON objects.
