#!/usr/bin/env python3
"""Fetch primary-source GitHub repository metrics (stars, true watchers, forks, license)."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from typing import Any, Callable

HttpGet = Callable[[str], str]

_GITHUB_URL_RE = re.compile(r"^https?://github\.com/([^/]+)/([^/#?]+?)(?:\.git)?/?$")
_OWNER_REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")


def normalize_repo_slug(raw: str) -> str:
    """Normalize 'owner/repo' or GitHub URL into 'owner/repo'."""
    text = raw.strip()
    match = _GITHUB_URL_RE.match(text)
    if match:
        return f"{match.group(1)}/{match.group(2)}"
    if _OWNER_REPO_RE.match(text):
        return text
    raise ValueError(f"invalid GitHub repository identifier: {raw!r}")


def _reject_constant(token: str) -> Any:
    raise ValueError(f"non-finite JSON constant: {token}")


def default_http_get(url: str, timeout: int = 15) -> str:
    """Fetch JSON text from GitHub REST API with optional GITHUB_TOKEN."""
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "kanta13jp1-agent-skills/1.0",
    }
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 - fixed https api.github.com
        return resp.read().decode("utf-8", "replace")


def fetch_repo_snapshot(raw_repo: str, http_get: HttpGet = default_http_get) -> dict[str, Any]:
    """Fetch verified primary metrics for a single GitHub repository."""
    slug = normalize_repo_slug(raw_repo)
    url = f"https://api.github.com/repos/{slug}"
    try:
        payload = json.loads(http_get(url), parse_constant=_reject_constant)
    except urllib.error.HTTPError as exc:
        return {"repo": slug, "status": "error", "error": f"HTTP {exc.code}: {exc.reason}"}
    except Exception as exc:
        return {"repo": slug, "status": "error", "error": str(exc)}

    if not isinstance(payload, dict):
        return {"repo": slug, "status": "error", "error": "unexpected_non_object_payload"}

    license_obj = payload.get("license")
    if isinstance(license_obj, dict) and license_obj.get("spdx_id"):
        license_spdx = str(license_obj["spdx_id"])
    else:
        license_spdx = "NONE"

    # GitHub REST API v3: watchers_count mirrors stargazers_count; subscribers_count is true watchers.
    return {
        "status": "ok",
        "full_name": payload.get("full_name") or slug,
        "html_url": payload.get("html_url") or f"https://github.com/{slug}",
        "description": payload.get("description") or "",
        "stars": payload.get("stargazers_count"),
        "watchers": payload.get("subscribers_count"),
        "forks": payload.get("forks_count"),
        "open_issues_count": payload.get("open_issues_count"),
        "license_spdx": license_spdx,
        "archived": bool(payload.get("archived", False)),
        "pushed_at": payload.get("pushed_at"),
        "default_branch": payload.get("default_branch"),
    }


def render_markdown_table(snapshots: list[dict[str, Any]]) -> str:
    """Render snapshots as a clean GitHub-flavored Markdown comparison table."""
    lines = [
        "| Repository | Stars | Watchers | Forks | License | Archived | Pushed At |",
        "|---|---:|---:|---:|---|---|---|",
    ]
    for item in snapshots:
        if item.get("status") != "ok":
            repo = item.get("repo", "unknown")
            err = str(item.get("error", "error")).replace("|", "/")
            lines.append(f"| `{repo}` | err | err | err | err | err | {err} |")
            continue
        name = item["full_name"]
        url = item["html_url"]
        archived = "yes" if item["archived"] else "no"
        pushed = (item.get("pushed_at") or "unknown")[:10]
        lines.append(
            f"| [{name}]({url}) | {item['stars']} | {item['watchers']} | {item['forks']} "
            f"| {item['license_spdx']} | {archived} | {pushed} |"
        )
    return "\n".join(lines)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Fetch primary GitHub repo metrics (uses subscribers_count for watchers).")
    parser.add_argument("repos", nargs="+", help="GitHub repositories (owner/repo or URL).")
    parser.add_argument("--json", action="store_true", help="Output JSON.")
    parser.add_argument("--markdown", action="store_true", help="Output Markdown table.")
    return parser


def main(argv: list[str] | None = None, http_get: HttpGet = default_http_get) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    results: list[dict[str, Any]] = []
    has_error = False
    for raw in args.repos:
        try:
            snap = fetch_repo_snapshot(raw, http_get=http_get)
        except ValueError as exc:
            snap = {"repo": raw, "status": "error", "error": str(exc)}
        if snap.get("status") != "ok":
            has_error = True
        results.append(snap)

    if args.markdown:
        print(render_markdown_table(results))
    elif args.json or not args.markdown:
        print(json.dumps(results if len(results) > 1 else results[0], indent=2))

    return 1 if has_error else 0


if __name__ == "__main__":
    raise SystemExit(main())
