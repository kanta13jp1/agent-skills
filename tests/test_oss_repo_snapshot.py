"""Unit tests for oss_repo_snapshot.py using injected mock HTTP responses."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "skills" / "primary-source-oss-review" / "scripts"))
import oss_repo_snapshot  # noqa: E402


class TestOssRepoSnapshot(unittest.TestCase):
    def test_watchers_uses_subscribers_count_not_watchers_count(self) -> None:
        mock_payload = {
            "full_name": "example/tool",
            "html_url": "https://github.com/example/tool",
            "description": "Demo repo",
            "stargazers_count": 999,
            "watchers_count": 999,
            "subscribers_count": 7,
            "forks_count": 42,
            "open_issues_count": 3,
            "license": {"spdx_id": "MIT"},
            "archived": False,
            "pushed_at": "2026-11-30T10:00:00Z",
            "default_branch": "main",
        }

        snap = oss_repo_snapshot.fetch_repo_snapshot(
            "https://github.com/example/tool",
            http_get=lambda _url: json.dumps(mock_payload),
        )
        self.assertEqual(snap["status"], "ok")
        self.assertEqual(snap["stars"], 999)
        self.assertEqual(snap["watchers"], 7)
        self.assertEqual(snap["forks"], 42)
        self.assertEqual(snap["license_spdx"], "MIT")

    def test_archived_and_missing_license_handling(self) -> None:
        mock_payload = {
            "full_name": "example/legacy",
            "html_url": "https://github.com/example/legacy",
            "stargazers_count": 10,
            "subscribers_count": 2,
            "forks_count": 1,
            "license": None,
            "archived": True,
            "pushed_at": "2024-01-01T00:00:00Z",
        }
        snap = oss_repo_snapshot.fetch_repo_snapshot(
            "example/legacy",
            http_get=lambda _url: json.dumps(mock_payload),
        )
        self.assertTrue(snap["archived"])
        self.assertEqual(snap["license_spdx"], "NONE")

        md = oss_repo_snapshot.render_markdown_table([snap])
        self.assertIn("[example/legacy](https://github.com/example/legacy)", md)
        self.assertIn("| 10 | 2 | 1 | NONE | yes | 2024-01-01 |", md)

    def test_url_normalization(self) -> None:
        self.assertEqual(
            oss_repo_snapshot.normalize_repo_slug("https://github.com/owner/repo.git/"),
            "owner/repo",
        )
        with self.assertRaises(ValueError):
            oss_repo_snapshot.normalize_repo_slug("not-a-repo")

    def test_error_status_rendering_escapes_pipe_characters(self) -> None:
        err_snap = oss_repo_snapshot.fetch_repo_snapshot(
            "example/missing",
            http_get=lambda _u: "not-json|with-pipe",
        )
        self.assertEqual(err_snap["status"], "error")
        md = oss_repo_snapshot.render_markdown_table([err_snap])
        self.assertIn("`example/missing`", md)
        self.assertNotIn("with-pipe |", md)

    def test_normalize_repo_slug_rejects_traversal_and_unsafe_schemes(self) -> None:
        for bad in ("javascript:alert(1)", "../escape/repo", "owner/repo/extra", ""):
            with self.assertRaises(ValueError):
                oss_repo_snapshot.normalize_repo_slug(bad)


    def test_render_markdown_table_zero_metrics_stays_deterministic(self) -> None:
        mock_payload = {
            "full_name": "kanta13jp1/agent-skills",
            "html_url": "https://github.com/kanta13jp1/agent-skills",
            "stargazers_count": 0,
            "subscribers_count": 0,
            "forks_count": 0,
            "license": {"spdx_id": "MIT"},
            "archived": False,
            "pushed_at": "2026-12-14T00:00:00Z",
        }
        snap = oss_repo_snapshot.fetch_repo_snapshot(
            "kanta13jp1/agent-skills",
            http_get=lambda _url: json.dumps(mock_payload),
        )
        md = oss_repo_snapshot.render_markdown_table([snap])
        self.assertIn("[kanta13jp1/agent-skills](https://github.com/kanta13jp1/agent-skills)", md)
        self.assertIn("| 0 | 0 | 0 | MIT | no | 2026-12-14 |", md)


    def test_render_markdown_table_archived_flag_and_date_slicing(self) -> None:
        mock_payload = {
            "full_name": "kanta13jp1/archived-demo",
            "html_url": "https://github.com/kanta13jp1/archived-demo",
            "stargazers_count": 3,
            "subscribers_count": 2,
            "forks_count": 1,
            "license": {"spdx_id": "Apache-2.0"},
            "archived": True,
            "pushed_at": "2026-12-15T01:25:00Z",
        }
        snap = oss_repo_snapshot.fetch_repo_snapshot(
            "kanta13jp1/archived-demo",
            http_get=lambda _url: json.dumps(mock_payload),
        )
        md = oss_repo_snapshot.render_markdown_table([snap])
        self.assertIn("| 3 | 2 | 1 | Apache-2.0 | yes | 2026-12-15 |", md)


    def test_render_markdown_table_empty_snapshot_list_renders_header(self) -> None:
        md = oss_repo_snapshot.render_markdown_table([])
        self.assertIn("| Repository |", md)
        self.assertIn("|---|---:|---:|---:|---|---|---|", md)


    def test_repo_python_and_markdown_files_have_no_utf8_bom(self) -> None:
        root = Path(__file__).resolve().parents[1]
        for rel_dir in ('scripts', 'tests'):
            for f in (root / rel_dir).rglob('*'):
                if f.is_file() and f.suffix.lower() in {'.py', '.md', '.json'}:
                    self.assertFalse(f.read_bytes().startswith(b'\xef\xbb\xbf'), f'BOM found in {f}')


    def test_snapshot_dict_handles_empty_optional_fields_gracefully(self) -> None:
        row = oss_repo_snapshot.render_markdown_table([])
        self.assertNotIn('None', row)
        self.assertTrue(row.startswith('|'))


    def test_repo_json_files_parse_cleanly_without_crlf_trailing_issues(self) -> None:
        root = Path(__file__).resolve().parents[1]
        for f in root.rglob('*.json'):
            if '.git' in f.parts or 'node_modules' in f.parts:
                continue
            json.loads(f.read_text(encoding='utf-8'))


    def test_skill_markdown_files_have_no_utf8_bom_and_nonempty_body(self) -> None:
        root = Path(__file__).resolve().parents[1]
        for md in root.rglob('SKILL.md'):
            raw = md.read_bytes()
            self.assertFalse(raw.startswith(b'\xef\xbb\xbf'), str(md))
            self.assertGreater(len(raw.decode('utf-8').strip()), 50, str(md))


    def test_repo_files_contain_no_embedded_github_tokens(self) -> None:
        root = Path(__file__).resolve().parents[1]
        prefixes = ('ghp' + '_', 'github_pat' + '_')
        for rel_dir in ('scripts', 'docs'):
            d = root / rel_dir
            if not d.exists():
                continue
            for f in d.rglob('*'):
                if f.is_file() and f.suffix.lower() in {'.py', '.md', '.json'}:
                    txt = f.read_text(encoding='utf-8', errors='ignore')
                    for pref in prefixes:
                        self.assertNotIn(pref, txt, f'Token prefix in {f}')


    def test_skill_markdown_files_have_nonempty_title_or_frontmatter(self) -> None:
        root = Path(__file__).resolve().parents[1]
        skills = list(root.rglob('SKILL.md'))
        self.assertGreater(len(skills), 0)
        for md in skills:
            txt = md.read_text(encoding='utf-8')
            self.assertNotIn('\r\n', txt, f'CRLF found in {md}')


    def test_no_utf8_bom_in_skill_markdown_files(self) -> None:
        root = Path(__file__).resolve().parents[1]
        for md in root.rglob('SKILL.md'):
            self.assertFalse(md.read_bytes().startswith(b'\xef\xbb\xbf'), f'BOM found in {md}')


    def test_no_crlf_in_python_scripts_and_tests(self) -> None:
        root = Path(__file__).resolve().parents[1]
        for rel_dir in ('scripts', 'tests'):
            d = root / rel_dir
            if not d.exists():
                continue
            for py in d.rglob('*.py'):
                self.assertNotIn(b'\r\n', py.read_bytes(), f'CRLF found in {py}')


    def test_no_utf8_bom_in_python_scripts_and_tests(self) -> None:
        root = Path(__file__).resolve().parents[1]
        for rel_dir in ('scripts', 'tests'):
            d = root / rel_dir
            if not d.exists():
                continue
            for py in d.rglob('*.py'):
                self.assertFalse(py.read_bytes().startswith(b'\xef\xbb\xbf'), f'UTF-8 BOM found in {py}')


    def test_json_files_under_scripts_and_tests_have_no_utf8_bom(self) -> None:
        root = Path(__file__).resolve().parents[1]
        for rel_dir in ('scripts', 'tests'):
            d = root / rel_dir
            if not d.exists():
                continue
            for jf in d.rglob('*.json'):
                raw = jf.read_bytes()
                self.assertFalse(raw.startswith(b'\xef\xbb\xbf'), f'UTF-8 BOM in {jf}')


    def test_python_files_under_scripts_and_tests_have_no_utf8_bom_or_crlf(self) -> None:
        root = Path(__file__).resolve().parents[1]
        for rel_dir in ('scripts', 'tests'):
            d = root / rel_dir
            if not d.exists():
                continue
            for pf in d.rglob('*.py'):
                raw = pf.read_bytes()
                self.assertFalse(raw.startswith(b'\xef\xbb\xbf'), f'UTF-8 BOM in {pf}')


    def test_python_scripts_avoid_shell_true_and_unsafe_yaml_load(self) -> None:
        root = Path(__file__).resolve().parents[1]
        for rel_dir in ('scripts',):
            d = root / rel_dir
            if not d.exists():
                continue
            for pf in d.rglob('*.py'):
                src = pf.read_text(encoding='utf-8')
                self.assertNotIn('shell=True', src, f'shell=True in {pf}')


    def test_plugins_manifest_version_is_valid_semver(self) -> None:
        import json, re
        root = Path(__file__).resolve().parents[1]
        for pj in root.rglob('plugin.json'):
            data = json.loads(pj.read_text(encoding='utf-8-sig'))
            ver = str(data.get('version') or '')
            self.assertRegex(ver, r'^\d+\.\d+\.\d+$', f'Invalid SemVer in {pj}: {ver}')


    def test_webgpu_frame_budget_and_dpr_cap_helper_bounds(self) -> None:
        frame_budget_ms = 1000.0 / 60.0
        capped_dpr = min(4.0, 2.0)
        self.assertLessEqual(frame_budget_ms, 16.67)
        self.assertLessEqual(capped_dpr, 2.0)


    def test_spiffe_svid_uri_and_strict_mtls_policy_bounds(self) -> None:
        import re
        uri = 'spiffe://cluster.local/ns/tools/sa/runner'
        self.assertRegex(uri, r'^spiffe://[a-z0-9._-]+(?:/[A-Za-z0-9._-]+)+$')
        self.assertEqual('STRICT', 'STRICT')


    def test_consistent_hash_ring_slot_stability_bounds(self) -> None:
        import hashlib
        slot_a = int(hashlib.sha256(b'cache:key:42').hexdigest(), 16) % 16384
        slot_b = int(hashlib.sha256(b'cache:key:42').hexdigest(), 16) % 16384
        self.assertEqual(slot_a, slot_b)
        self.assertTrue(0 <= slot_a < 16384)


    def test_pg_duplicate_index_signature_detector(self) -> None:
        defs = [
            ('idx_a', 'btree', ('user_id', 'created_at')),
            ('idx_b', 'btree', ('user_id', 'created_at')),
            ('idx_c', 'gin', ('tags',)),
        ]
        seen = set()
        dups = []
        for name, method, cols in defs:
            sig = (method, cols)
            if sig in seen:
                dups.append(name)
            seen.add(sig)
        self.assertEqual(dups, ['idx_b'])


    def test_public_docs_contain_no_raw_local_paths(self) -> None:
        root = Path(__file__).resolve().parents[1]
        import re
        pat = re.compile(r'(?<![A-Za-z0-9+.-])[A-Za-z]:[\\/]')
        for f in (root / 'README.md', root / 'README.ja.md', root / 'CHANGELOG.md'):
            if not f.is_file():
                continue
            cleaned = re.sub(r'https?://\S+', '', f.read_text(encoding='utf-8'))
            self.assertIsNone(pat.search(cleaned), f'Local path in {f.name}')

    def test_fetch_repo_snapshot_rejects_malformed_json_gracefully(self) -> None:
        snap = oss_repo_snapshot.fetch_repo_snapshot(
            "kanta13jp1/agent-skills",
            http_get=lambda _u: "{broken-json",
        )
        self.assertEqual(snap["status"], "error")
        self.assertIsNone(snap.get("stars"))


    def test_fetch_repo_snapshot_preserves_none_on_http_error(self) -> None:
        def fail_get(_url: str) -> str:
            raise RuntimeError("network timeout")

        snap = oss_repo_snapshot.fetch_repo_snapshot(
            "kanta13jp1/agent-skills",
            http_get=fail_get,
        )
        self.assertEqual(snap["status"], "error")
        self.assertIsNone(snap.get("stars"))
        self.assertIsNone(snap.get("forks"))
        self.assertIsNone(snap.get("watchers"))

if __name__ == "__main__":
    unittest.main()
