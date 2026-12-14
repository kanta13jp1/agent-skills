"""Tests for check_text_hygiene.py encoding and line-ending checks."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "skills" / "windows-powershell-guard" / "scripts"))
import check_text_hygiene  # noqa: E402


class TestCheckTextHygiene(unittest.TestCase):
    def test_detects_utf16le_bom_and_utf8_bom_and_crlf(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "corrupt.json").write_bytes(b"\xff\xfe{\x00}\x00")
            (root / "bom.py").write_bytes(b"\xef\xbb\xbfprint('hi')\n")
            (root / "crlf.md").write_bytes(b"# Title\r\nBody\r\n")

            report = check_text_hygiene.audit_paths([root])
            self.assertEqual(report["status"], "fail")
            codes = {f["code"] for f in report["findings"]}
            self.assertEqual(codes, {"utf16le_bom", "unexpected_utf8_bom", "crlf_line_ending"})
            self.assertEqual(check_text_hygiene.main([str(root)]), 1)

    def test_strict_ps1_enforces_bom_and_crlf(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            good_ps1 = root / "good.ps1"
            bad_ps1 = root / "bad.ps1"
            good_ps1.write_bytes(b"\xef\xbb\xbfWrite-Output 'ok'\r\n")
            bad_ps1.write_bytes(b"Write-Output 'missing bom and crlf'\n")

            self.assertEqual(check_text_hygiene.main([str(good_ps1), "--strict-ps1"]), 0)
            report_bad = check_text_hygiene.audit_paths([bad_ps1], strict_ps1=True)
            self.assertEqual(report_bad["status"], "fail")
            codes = {f["code"] for f in report_bad["findings"]}
            self.assertEqual(codes, {"ps1_missing_utf8_bom", "ps1_missing_crlf"})

    def test_clean_directory_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "clean.json").write_bytes(b'{"ok": true}\n')
            (root / "clean.py").write_bytes(b"print('ok')\n")
            self.assertEqual(check_text_hygiene.main([str(root)]), 0)

    def test_detects_utf16be_bom_and_respects_allow_crlf(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            be_file = root / "be.md"
            crlf_md = root / "win.md"
            be_file.write_bytes(b"\xfe\xff\x00#\x00 \x00O\x00K")
            crlf_md.write_bytes(b"# Note\r\nLine\r\n")

            be_report = check_text_hygiene.audit_paths([be_file])
            self.assertEqual(be_report["status"], "fail")
            self.assertEqual([f["code"] for f in be_report["findings"]], ["utf16be_bom"])

            crlf_allowed = check_text_hygiene.audit_paths([crlf_md], allow_crlf=True)
            self.assertEqual(crlf_allowed["status"], "pass")
            self.assertEqual(crlf_allowed["findings"], [])

    def test_skips_ignored_dirs_and_handles_missing_paths_json(self) -> None:
        import json
        from io import StringIO
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            nm = root / "node_modules" / "pkg"
            nm.mkdir(parents=True)
            (nm / "ignored.json").write_bytes(b"\xef\xbb\xbf{}")
            (root / "valid.ts").write_bytes(b"export const x = 1;\n")

            buf = StringIO()
            orig = sys.stdout
            try:
                sys.stdout = buf
                rc = check_text_hygiene.main([str(root), "--json"])
            finally:
                sys.stdout = orig
            self.assertEqual(rc, 0)
            parsed = json.loads(buf.getvalue())
            self.assertEqual(parsed["status"], "pass")
            self.assertEqual(parsed["scanned_files"], 1)

            err_buf = StringIO()
            orig_err = sys.stderr
            try:
                sys.stderr = err_buf
                rc_missing = check_text_hygiene.main([str(root / "does_not_exist")])
            finally:
                sys.stderr = orig_err
            self.assertEqual(rc_missing, 2)

    def test_empty_file_and_nested_clean_json_with_strict_ps1(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            empty_md = root / "empty.md"
            empty_md.write_bytes(b"")
            nested = root / "sub" / "ok.ps1"
            nested.parent.mkdir(parents=True)
            nested.write_bytes(b"\xef\xbb\xbf$ErrorActionPreference = 'Stop'\r\n")

            rep = check_text_hygiene.audit_paths([root], strict_ps1=True)
            self.assertEqual(rep["status"], "pass")
            self.assertEqual(rep["scanned_files"], 2)
            self.assertEqual(rep["findings"], [])


if __name__ == "__main__":
    unittest.main()
