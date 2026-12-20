# Agent Skills by kanta13jp1

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
[![CI](https://github.com/kanta13jp1/agent-skills/actions/workflows/ci.yml/badge.svg)](https://github.com/kanta13jp1/agent-skills/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/kanta13jp1/agent-skills)](https://github.com/kanta13jp1/agent-skills/releases)
[![Standard: SKILL.md](https://img.shields.io/badge/Standard-SKILL.md-black.svg)](./CONTRIBUTING.md)
[![Python: 3.10+ Zero Deps](https://img.shields.io/badge/Python-3.10%2B%20Zero%20Deps-green.svg)](#quickstart)

[日本語ドキュメント (README.ja.md)](./README.ja.md)

Battle-tested, script-backed **Agent Skills (`SKILL.md`)** for **Claude Code**, **OpenAI Codex**, **Google Antigravity**, **Gemini CLI**, and **Cursor**.

Instead of vague prompt templates, each skill pairs concise agent instructions with **deterministic, zero-dependency Python CLI scripts** that catch real production failures before you ship.

## Why These Skills?

1. **Deterministic Shipping Gates**: Video generation skills focus on prompts—`video-delivery-qc` enforces stream integrity, ITU-R BS.1770 / EBU R128 loudness (`-14 LUFS`), file size budgets, and visual contact-sheet inspection before release.
2. **Real OS & Shell Survival**: `windows-powershell-guard` prevents the silent UTF-16LE corruption, BOM breakage, quote stripping, and `&&` syntax errors that break agents on Windows PowerShell 5.1.
3. **Evidence Over Guesswork**: `primary-source-oss-review` replaces search-summary hallucinations with primary-source GitHub metadata inspection and an OSS-first 3-option decision framework.

## Installation

### Option 1: `npx skills` (Recommended)

```bash
npx skills add kanta13jp1/agent-skills
```

### Option 2: Manual Clone / Copy

Clone this repository and copy any skill folder under `skills/<name>` into your project's `.agents/skills/` or global `~/.agents/skills/` (or `~/.claude/skills/`):

```bash
git clone https://github.com/kanta13jp1/agent-skills.git
cp -r agent-skills/skills/video-delivery-qc ~/.agents/skills/
```

## Skills Catalog

| Skill | What It Solves | Bundled Script |
|---|---|---|
| [`video-delivery-qc`](./skills/video-delivery-qc/SKILL.md) | Audits rendered AI / Remotion / Three.js / Blender / screen-recorded videos for resolution, AAC audio, EBU R128 loudness (`-14 LUFS`), file-size budget, and visual contact-sheet QA | [`video_qc.py`](./skills/video-delivery-qc/scripts/video_qc.py) |
| [`windows-powershell-guard`](./skills/windows-powershell-guard/SKILL.md) | Prevents Windows PowerShell 5.1 traps (`>` UTF-16LE, BOM corruption, `&&`, `2>&1` stderr errors, quote stripping) and audits text encoding hygiene | [`check_text_hygiene.py`](./skills/windows-powershell-guard/scripts/check_text_hygiene.py) |
| [`primary-source-oss-review`](./skills/primary-source-oss-review/SKILL.md) | Guides OSS-first 3-option evaluation (Direct Integration / Fork & Extend / Build from Scratch) using live GitHub REST API primary metrics | [`oss_repo_snapshot.py`](./skills/primary-source-oss-review/scripts/oss_repo_snapshot.py) |

## Quickstart

All bundled scripts require only **Python 3.10+** (standard library only; `video_qc.py` additionally uses `ffmpeg` / `ffprobe`).

### 1. Audit a Video & Generate a Visual Contact Sheet

```bash
python -B skills/video-delivery-qc/scripts/video_qc.py path/to/output.mp4 \
  --profile landscape_1080p \
  --max-size-mb 30 \
  --contact-sheet contact_sheet.png \
  --json
```

### 2. Audit Text Encoding & Line-Ending Hygiene

```bash
python -B skills/windows-powershell-guard/scripts/check_text_hygiene.py . --json
```

Add `--strict-ps1` to also verify `.ps1` scripts have UTF-8 BOM + CRLF for Windows PowerShell 5.1.

### 3. Fetch Primary GitHub Repository Metrics (Stars, True Watchers, Forks)

```bash
python -B skills/primary-source-oss-review/scripts/oss_repo_snapshot.py \
  anthropics/skills mattpocock/skills --markdown
```

*(Uses `subscribers_count` for Watchers rather than GitHub's legacy `watchers_count` alias which mirrors `stargazers_count`.)*

## Running Tests

Latest release: **`v0.2.0`** (see [CHANGELOG.md](./CHANGELOG.md)) — verified with **38 deterministic contract tests** across Ubuntu and Windows CI.

```bash
python -B -m unittest discover -s tests -v
```

## Roadmap & Contributions

This repository is actively maintained and expanded based on real-world agent workflow failures and community feedback. Contributions, bug reports, and new deterministic skill ideas are welcome—see [CONTRIBUTING.md](./CONTRIBUTING.md).
