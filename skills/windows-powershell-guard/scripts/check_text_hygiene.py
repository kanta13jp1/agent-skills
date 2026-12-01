#!/usr/bin/env python3
"""Audit files for UTF-16 corruption, unexpected UTF-8 BOMs, and CRLF line endings."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", ".pytest_cache"}
UTF8_NO_BOM_LF_EXTS = {
    ".json",
    ".py",
    ".md",
    ".yml",
    ".yaml",
    ".toml",
    ".ts",
    ".js",
    ".sh",
}

UTF8_BOM = b"\xef\xbb\xbf"
UTF16_LE_BOM = b"\xff\xfe"
UTF16_BE_BOM = b"\xfe\xff"


def _iter_target_files(paths: list[Path]) -> list[Path]:
    files: list[Path] = []
    for target in paths:
        if target.is_file():
            files.append(target)
        elif target.is_dir():
            for item in sorted(target.rglob("*")):
                if not item.is_file():
                    continue
                if any(part in SKIP_DIRS for part in item.parts):
                    continue
                files.append(item)
    return files


def audit_paths(
    paths: list[Path],
    *,
    strict_ps1: bool = False,
    allow_crlf: bool = False,
) -> dict[str, Any]:
    """Scan files and return a structured hygiene audit report."""
    findings: list[dict[str, str]] = []
    scanned = 0

    for file_path in _iter_target_files(paths):
        ext = file_path.suffix.lower()
        if ext not in UTF8_NO_BOM_LF_EXTS and not (strict_ps1 and ext == ".ps1"):
            continue

        scanned += 1
        raw = file_path.read_bytes()

        if raw.startswith(UTF16_LE_BOM):
            findings.append(
                {
                    "path": str(file_path),
                    "code": "utf16le_bom",
                    "severity": "error",
                    "message": "UTF-16LE BOM detected (likely PowerShell '>' or Out-File corruption).",
                }
            )
            continue
        if raw.startswith(UTF16_BE_BOM):
            findings.append(
                {
                    "path": str(file_path),
                    "code": "utf16be_bom",
                    "severity": "error",
                    "message": "UTF-16BE BOM detected.",
                }
            )
            continue

        if ext in UTF8_NO_BOM_LF_EXTS:
            if raw.startswith(UTF8_BOM):
                findings.append(
                    {
                        "path": str(file_path),
                        "code": "unexpected_utf8_bom",
                        "severity": "error",
                        "message": f"UTF-8 BOM is forbidden on {ext} files.",
                    }
                )
            if not allow_crlf and b"\r\n" in raw:
                findings.append(
                    {
                        "path": str(file_path),
                        "code": "crlf_line_ending",
                        "severity": "error",
                        "message": f"CRLF line endings detected on {ext} file (expected LF).",
                    }
                )
        elif strict_ps1 and ext == ".ps1":
            if not raw.startswith(UTF8_BOM):
                findings.append(
                    {
                        "path": str(file_path),
                        "code": "ps1_missing_utf8_bom",
                        "severity": "error",
                        "message": ".ps1 file requires UTF-8 BOM for PowerShell 5.1 compatibility.",
                    }
                )
            if b"\n" in raw and b"\r\n" not in raw:
                findings.append(
                    {
                        "path": str(file_path),
                        "code": "ps1_missing_crlf",
                        "severity": "error",
                        "message": ".ps1 file requires CRLF line endings for PowerShell 5.1 compatibility.",
                    }
                )

    return {
        "status": "pass" if not findings else "fail",
        "scanned_files": scanned,
        "findings": findings,
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Audit text encoding and line-ending hygiene.")
    parser.add_argument("paths", nargs="+", help="Files or directories to audit.")
    parser.add_argument("--strict-ps1", action="store_true", help="Enforce UTF-8 BOM + CRLF on .ps1 files.")
    parser.add_argument("--allow-crlf", action="store_true", help="Allow CRLF in non-.ps1 text files.")
    parser.add_argument("--json", action="store_true", help="Print JSON output.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    targets = [Path(p) for p in args.paths]
    missing = [str(p) for p in targets if not p.exists()]
    if missing:
        print(json.dumps({"status": "error", "error": f"paths not found: {missing}"}), file=sys.stderr)
        return 2

    report = audit_paths(targets, strict_ps1=args.strict_ps1, allow_crlf=args.allow_crlf)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"[{report['status'].upper()}] scanned={report['scanned_files']} findings={len(report['findings'])}")
        for item in report["findings"]:
            print(f"  - {item['path']} [{item['code']}]: {item['message']}")

    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
