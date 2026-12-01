# Windows PowerShell 5.1 CLI Pitfall Cookbook

## 1. `git` & Text Search

- **Double quotes stripped inside single quotes**: PowerShell 5.1 strips inner `"` before passing arguments to native `git.exe`, breaking `git grep '"foo"'`. Use `Select-String -Encoding UTF8` or Python `re` instead.
- **Unindexed UTF-8 search**: Always pass `-Encoding UTF8` to `Select-String` when scanning non-ASCII files in PowerShell 5.1 (defaults to system ANSI/CP932 otherwise).
- **Clean binary/UTF-8 extraction**: Never run `git show HEAD:file.json > file.json` in PowerShell 5.1 (`>` writes UTF-16LE BOM `FF FE` + CRLF). Use:
  ```powershell
  @'
  import subprocess
  from pathlib import Path
  data = subprocess.check_output(["git", "show", "HEAD:file.json"])
  Path("file.json").write_bytes(data)
  '@ | python -B -
  ```

## 2. `gh` (GitHub CLI)

- **Multi-line PR/Issue bodies**: Write Markdown to a UTF-8 (no BOM) file and pass `--body-file body.md`.
- **`--jq` quoting hazards**: Avoid complex `--jq` expressions with nested quotes; prefer `--json field1,field2 | ConvertFrom-Json` in PowerShell.
- **Large `gh api` payloads**: Pass `--input payload.json` rather than `-f key=@...` for large Base64 or JSON payloads.
- **Low-memory Go sandboxes**: If `gh` fails with `runtime: cannot allocate memory`, set `$env:GOMAXPROCS='1'; $env:GOGC='20'`.

## 3. `python` & `node`

- **Here-string execution**: Use `@' ... '@ | python -B -` or `@' ... '@ | node --input-type=module` instead of inline `-c "..."` / `-e '...'`.
- **Broken pipe with `Select-Object -First`**: Avoid piping noisy Python stdout directly into `Select-Object -First N` if Python doesn't handle `BrokenPipeError`; filter inside Python or redirect to a file first.
- **Charset-less HTTP JSON**: PowerShell 5.1 `Invoke-WebRequest` can mis-decode UTF-8 responses lacking `charset=utf-8` in `Content-Type`. Decode `RawContentStream` explicitly as UTF-8 or use Python `urllib.request`.

## 4. `gcloud` & `.cmd` Wrappers

- **Argument splitting on `.cmd` shims**: Passing queries with spaces and inner quotes (e.g. `gcloud logging read 'severity>=ERROR AND ...'`) through `gcloud.cmd` splits arguments unexpectedly. Use a whitespace-free filter plus `--freshness`, `--limit`, and `--format=json`, then filter in Python or PowerShell.

## 5. PowerShell 5.1 Syntax & Pipeline Quirks

- **No ternary operator**: `cond ? a : b` is a syntax error in PS 5.1 (added only in PS 7). Always write `if (cond) { a } else { b }`.
- **No `&&` / `||` operators**: Added only in PS 7. Always use `;` and check `$LASTEXITCODE`.
- **`Get-ChildItem -Filter`**: Accepts only a single string pattern, not an array. Use `Where-Object { $_.Name -match 'a|b' }` for multiple patterns.
