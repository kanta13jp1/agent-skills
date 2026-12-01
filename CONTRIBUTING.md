# Contributing to `kanta13jp1/agent-skills`

Thank you for helping improve these Agent Skills! This repository follows the cross-agent `SKILL.md` convention so every skill works smoothly across Claude Code, OpenAI Codex, Google Antigravity, Gemini CLI, and Cursor.

## Skill Structure

Place each skill under `skills/<skill-name>/`:

```text
skills/<skill-name>/
├── SKILL.md          # Required: YAML frontmatter (`name`, `description`) + workflow
├── scripts/          # Deterministic, zero-dependency Python 3.10+ CLI helpers
└── references/       # Detailed checklists, cookbooks, and rubrics
```

### Authoring Rules

1. **Frontmatter**: `name` must be lowercase hyphenated and match the directory name (`skills/<name>`). `description` should clearly explain *what* the skill does and *when* an agent should trigger it.
2. **Zero external Python dependencies**: All bundled scripts must run using the Python 3.10+ standard library only (external system binaries such as `ffmpeg`/`ffprobe` are allowed when explicitly documented and checked at runtime).
3. **No secrets or personal paths**: Never commit API tokens, credentials, private repository references, or machine-specific paths (e.g., local home directories).
4. **Encoding hygiene**:
   - `.json`, `.py`, `.md`, `.yml`, `.yaml`, `.toml`, `.ts`, `.js`, `.sh` must be UTF-8 (no BOM) with LF (`\n`) line endings.
   - `.ps1` scripts (when checked with `--strict-ps1`) should use UTF-8 with BOM and CRLF for Windows PowerShell 5.1 compatibility.
5. **Tests required**: Add or update `unittest` coverage under `tests/` for any new skill or script behavior.

## Local Verification Before Opening a PR

```bash
python -B -m unittest discover -s tests -v
python -B skills/windows-powershell-guard/scripts/check_text_hygiene.py . --json
```

Both commands must pass with zero failures and zero hygiene findings.
