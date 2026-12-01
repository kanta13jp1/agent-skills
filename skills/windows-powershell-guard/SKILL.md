---
name: windows-powershell-guard
description: >-
  Use when running or writing CLI commands, shell scripts, or file-generation
  one-liners in Windows PowerShell 5.1 for coding agents (git, gh, python, node,
  gcloud) to prevent silent UTF-16LE corruption, UTF-8 BOM breakage, quote
  stripping, `&&` syntax errors, and stderr `NativeCommandError` traps.
---

# Windows PowerShell 5.1 Guard

Windows PowerShell 5.1 (`powershell.exe`, the default shell on many Windows machines) has subtle differences from Bash and PowerShell 7+. Use these rules whenever executing commands or generating scripts on Windows.

## Wrong vs. Right Quick Reference

| Trap | Wrong (Breaks on PS 5.1) | Right (Safe on PS 5.1) |
|---|---|---|
| Command chaining | `cmd1 && cmd2` | `cmd1; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }; cmd2` |
| File redirection | `cmd > out.json` or `Out-File out.json` (writes **UTF-16LE**!) | Capture via Python `subprocess.check_output` + `Path.write_bytes(...)` |
| JSON / Python / MD encoding | UTF-8 with BOM or CRLF | **UTF-8 (no BOM) + LF** |
| `.ps1` script encoding | UTF-8 without BOM | **UTF-8 with BOM + CRLF** (required for Japanese/non-ASCII strings in PS 5.1) |
| Multi-line CLI args | `gh pr create --body "line1\n`backtick`"` | Write body to UTF-8 file and pass `--body-file body.md` |
| Inline Python / Node | `python -c "import json; ..."` (quotes stripped) | Single-quoted here-string: `@' ... '@ \| python -` |
| `stderr` progress (`unittest`) | `python -m unittest 2>&1` (triggers `NativeCommandError`) | Run without `2>&1`, or run inside Python `subprocess.run` |
| 32 KB CLI length limit | Passing large JSON via `$env:VAR` or CLI arg | Pass via UTF-8 temp file (`--input file.json`) or `stdin` |
| Brackets `[ ]` in paths | `Get-Content path[1].txt` (treated as wildcard) | `Get-Content -LiteralPath path[1].txt -Encoding UTF8` |
| Mixed output formatting | `Get-ChildItem ...; Get-Item ...` (table locks & drops rows) | Pipe each segment through `\| Format-Table -AutoSize \| Out-String` |
| Bytecode pollution | `python script.py` (creates `__pycache__/`) | Always run `python -B script.py` |

## Text Hygiene Audit (`scripts/check_text_hygiene.py`)

Run [check_text_hygiene.py](./scripts/check_text_hygiene.py) before committing or submitting a PR to catch accidental UTF-16 redirection output, stray UTF-8 BOMs, and mixed line endings:

```bash
python -B scripts/check_text_hygiene.py . --json
# Include Windows PowerShell .ps1 BOM+CRLF enforcement:
python -B scripts/check_text_hygiene.py . --strict-ps1 --json
```

## Detailed Cookbook

For tool-specific workarounds (`git`, `gh`, `gcloud`, `node`, `7z`, and sandbox memory flags), read [pitfall-cookbook.md](./references/pitfall-cookbook.md).
