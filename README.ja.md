# Agent Skills by kanta13jp1（日本語ガイド）

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
[![CI](https://github.com/kanta13jp1/agent-skills/actions/workflows/ci.yml/badge.svg)](https://github.com/kanta13jp1/agent-skills/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/kanta13jp1/agent-skills)](https://github.com/kanta13jp1/agent-skills/releases)

[English README (README.md)](./README.md) | [MIT License](./LICENSE) | [Contributing](./CONTRIBUTING.md) | [Changelog](./CHANGELOG.md)

**Claude Code**・**OpenAI Codex**・**Google Antigravity**・**Gemini CLI**・**Cursor** など主要なコーディングエージェントでそのまま使える、**実行可能な決定論スクリプト付き Agent Skills（`SKILL.md`）集**です。

抽象的なプロンプト集ではなく、「出荷前の動画検品」「Windows PowerShell 5.1 特有の文字化け・構文罠」「一次情報に基づく OSS 選定」といった**実務で実際に踏む失敗をスクリプトで確実に防ぐ**ことに焦点を当てています。

## 収録スキル一覧

| スキル | 解決する課題 | 同梱 CLI スクリプト（Python 標準ライブラリのみ） |
|---|---|---|
| [`video-delivery-qc`](./skills/video-delivery-qc/SKILL.md) | AI 動画・Remotion・Three.js・Blender 等の書き出し動画に対し、解像度・AAC 音声・EBU R128 ラウドネス（`-14 LUFS`）・容量上限・コンタクトシート生成を自動検品 | [`video_qc.py`](./skills/video-delivery-qc/scripts/video_qc.py) |
| [`windows-powershell-guard`](./skills/windows-powershell-guard/SKILL.md) | Windows PowerShell 5.1 環境で頻発する `>` の UTF-16LE 破損、BOM 混入、`&&` エラー、`2>&1` 誤検知、クォート剥離を防止し、テキスト衛生を自動検査 | [`check_text_hygiene.py`](./skills/windows-powershell-guard/scripts/check_text_hygiene.py) |
| [`primary-source-oss-review`](./skills/primary-source-oss-review/SKILL.md) | 車輪の再発明と検索要約の思い込みを防ぎ、GitHub 一次 API の実測値をもとに 3 択（そのまま利用 / 改変 / 自作）を評価 | [`oss_repo_snapshot.py`](./skills/primary-source-oss-review/scripts/oss_repo_snapshot.py) |

## 導入方法

### `npx skills` で一括導入（推奨）

```bash
npx skills add kanta13jp1/agent-skills
```

### 手動コピー

リポジトリを clone し、`skills/<スキル名>` フォルダを利用中のエージェントのスキルディレクトリ（例: `.agents/skills/` や `~/.agents/skills/`）へコピーします。

## クイックスタート

```bash
# 1. 動画の放送・SNS基準 QC ＆ コンタクトシート生成（要 ffmpeg / ffprobe）
python -B skills/video-delivery-qc/scripts/video_qc.py path/to/output.mp4 \
  --profile landscape_1080p \
  --max-size-mb 30 \
  --contact-sheet contact_sheet.png \
  --json

# 2. リポジトリ内の BOM / UTF-16 / 改行コード衛生チェック
python -B skills/windows-powershell-guard/scripts/check_text_hygiene.py . --json

# 3. GitHub リポジトリの一次情報取得（Star / 実 Watch 数 subscribers_count / Fork）
python -B skills/primary-source-oss-review/scripts/oss_repo_snapshot.py \
  anthropics/skills mattpocock/skills --markdown
```

## テスト実行

最新リリース: **`v0.2.0`**（詳細は [CHANGELOG.md](./CHANGELOG.md)）— Ubuntu / Windows CI にて **38 件の決定論的契約テスト**が全通過しています。

```bash
python -B -m unittest discover -s tests -v
```
