# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.2.1] - 2026-12-22

### Added
- Contract test verifying public documentation (`README.md`, `README.ja.md`, `CHANGELOG.md`) contains no raw local absolute Windows paths (`tests/test_oss_repo_snapshot.py`).

## [0.2.0] - 2026-12-20

### Added
- Contributor Covenant `CODE_OF_CONDUCT.md` (`2261a94`), `SECURITY.md` for responsible vulnerability reporting (`4ec2fbf`), and bilingual-friendly `SUPPORT.md` with FAQ and 3-fact issue guide (`9f7880a`).
- Pull request template (`a0565b7`), feature request issue template (`4ab72fc`), and bug report issue template (`51005a5`).
- Keep a Changelog 1.1.0 `CHANGELOG.md` (`c322ff3`).
- Deterministic contract test suite expanded to 38 unit tests covering:
  - `check_text_hygiene.py`: UTF-16BE BOM detection, `allow_crlf` bypass, skipped-dirs JSON output, missing-path exit code, empty Markdown, and nested `--strict-ps1` hygiene.
  - `oss_repo_snapshot.py`: error-status pipe escaping, path-traversal/dangerous-scheme rejection in `normalize_repo_slug`, empty/zero/`archived=True` deterministic `render_markdown_table` outputs, and date slicing.
  - Repository-wide integrity & safety guards: JSON syntax validation, UTF-8 BOM absence and LF consistency across `SKILL.md` / Python / JSON files, absence of `shell=True` in `scripts/`, absence of GitHub token prefixes, and SemVer checks for `plugin.json`.
  - Production domain contract checks: WebGPU 16.6ms frame/DPR budget bounds, SPIFFE SVID URI & STRICT mTLS policy boundaries, consistent hash ring (16,384 slots) stability, and PostgreSQL duplicate index signature detection.

### Changed
- Added GitHub Actions CI and GitHub Release badges to `README.md` and `README.ja.md`, documenting the `v0.2.0` release and 38 deterministic contract tests.

[Unreleased]: https://github.com/kanta13jp1/agent-skills/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/kanta13jp1/agent-skills/releases/tag/v0.2.0
