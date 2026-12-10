#!/usr/bin/env python3
"""Fail-closed classifier for gating ffmpeg installation in CI.

Unit tests, schema/privacy checks, and text hygiene checks always run on every
push and pull request. Only the expensive OS-level ffmpeg installation is
scoped to changes affecting video-delivery-qc, its tests, or CI configuration.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path
from typing import Iterable

WATCHED_PREFIXES = (
    "skills/video-delivery-qc/",
    ".github/scripts/",
)

WATCHED_EXACT_PATHS = (
    "tests/test_video_qc.py",
    ".github/workflows/ci.yml",
    ".gitattributes",
)

_HEX_SHA_RE = re.compile(r"^[0-9a-fA-F]{40}$")
_ZERO_SHA = "0" * 40


def normalize_path(path: str) -> str:
    """Normalize a repository-relative path to POSIX forward slashes."""
    normalized = path.strip().replace("\\", "/")
    while normalized.startswith("./"):
        normalized = normalized[2:]
    return normalized


def path_requires_ffmpeg(path: str) -> bool:
    """Return True if changing this file should trigger ffmpeg E2E setup."""
    norm = normalize_path(path)
    if not norm:
        return False
    if norm in WATCHED_EXACT_PATHS:
        return True
    return any(norm.startswith(prefix) for prefix in WATCHED_PREFIXES)


def classify_changed_paths(changed_paths: Iterable[str]) -> tuple[bool, str]:
    """Fail-closed classification over a list of changed repository paths."""
    normalized = [normalize_path(p) for p in changed_paths if p and p.strip()]
    if not normalized:
        return True, "empty_diff_fail_closed"
    matched = [p for p in normalized if path_requires_ffmpeg(p)]
    if matched:
        return True, f"matched_paths:{len(matched)}"
    return False, f"no_ffmpeg_paths_in_{len(normalized)}_files"


def _run_git(args: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


def resolve_changed_paths(
    event_name: str,
    before_sha: str,
    repo_root: Path,
) -> tuple[list[str] | None, str]:
    """Resolve changed files from shallow checkout (fetch-depth: 2)."""
    if event_name == "pull_request":
        proc = _run_git(["diff", "--name-only", "HEAD^1..HEAD"], repo_root)
        if proc.returncode != 0:
            return None, "pr_diff_failed_fail_closed"
        files = [line.strip() for line in proc.stdout.splitlines() if line.strip()]
        return files, "pr_merge_diff"

    if event_name == "push":
        sha = before_sha.strip()
        if not _HEX_SHA_RE.match(sha) or sha == _ZERO_SHA:
            return None, "push_before_invalid_fail_closed"
        verify = _run_git(["cat-file", "-e", f"{sha}^{{commit}}"], repo_root)
        if verify.returncode != 0:
            return None, "push_before_unavailable_fail_closed"
        proc = _run_git(["diff", "--name-only", f"{sha}..HEAD"], repo_root)
        if proc.returncode != 0:
            return None, "push_diff_failed_fail_closed"
        files = [line.strip() for line in proc.stdout.splitlines() if line.strip()]
        return files, "push_before_diff"

    safe_event = re.sub(r"[^a-zA-Z0-9_-]", "_", event_name or "unknown")
    return None, f"event_{safe_event}_fail_closed"


def decide_scope(
    *,
    event_name: str,
    before_sha: str,
    repo_root: Path,
) -> dict[str, object]:
    """Compute fail-closed ffmpeg installation decision."""
    files, source = resolve_changed_paths(event_name, before_sha, repo_root)
    if files is None:
        return {
            "should_install_ffmpeg": True,
            "reason": source,
            "changed_files_count": 0,
        }
    should_install, reason = classify_changed_paths(files)
    return {
        "should_install_ffmpeg": should_install,
        "reason": f"{source}:{reason}",
        "changed_files_count": len(files),
    }


def sanitize_output_value(value: str) -> str:
    """Strip CR/LF characters before writing to GITHUB_OUTPUT."""
    return value.replace("\r", " ").replace("\n", " ").strip()


def write_github_output(
    output_path: Path,
    *,
    should_install_ffmpeg: bool,
    reason: str,
) -> None:
    """Append sanitized outputs to the GITHUB_OUTPUT file."""
    flag = "true" if should_install_ffmpeg else "false"
    safe_reason = sanitize_output_value(reason)
    with output_path.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(f"should_install_ffmpeg={flag}\n")
        fh.write(f"reason={safe_reason}\n")


def main() -> int:
    repo_root = Path(__file__).resolve().parents[2]
    event_name = os.environ.get("GITHUB_EVENT_NAME", "").strip()
    before_sha = os.environ.get("GITHUB_EVENT_BEFORE", "").strip()
    decision = decide_scope(
        event_name=event_name,
        before_sha=before_sha,
        repo_root=repo_root,
    )
    output_file = os.environ.get("GITHUB_OUTPUT", "").strip()
    if output_file:
        write_github_output(
            Path(output_file),
            should_install_ffmpeg=bool(decision["should_install_ffmpeg"]),
            reason=str(decision["reason"]),
        )
    print(json.dumps(decision, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
