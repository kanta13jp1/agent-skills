"""Repository-wide skill schema, link integrity, privacy, and text hygiene tests."""

from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SKILLS_DIR = REPO_ROOT / "skills"

sys.path.insert(0, str(SKILLS_DIR / "windows-powershell-guard" / "scripts"))
import check_text_hygiene  # noqa: E402

_FRONTMATTER_RE = re.compile(r"^---\n(.*?)\n---\n", re.DOTALL)
_NAME_RE = re.compile(r"^name:\s*([a-z0-9-]+)\s*$", re.MULTILINE)
_DESC_BLOCK_RE = re.compile(
    r"^description:\s*(?:>-\s*\n((?:\s{2,}.+\n?)+)|(.+))$",
    re.MULTILINE,
)
_MD_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")

_FORBIDDEN_PATTERNS = [
    "C:\\Users" + "\\",
    "C:/Users" + "/",
    "my_web" + "_app",
    "kanta" + "0930",
    "umezawakanta" + "13",
    "sk" + "-",
    "ghp" + "_",
]


class TestSkillsSchema(unittest.TestCase):
    def test_all_skills_have_valid_frontmatter_and_links(self) -> None:
        skill_dirs = sorted(p for p in SKILLS_DIR.iterdir() if p.is_dir())
        self.assertGreaterEqual(len(skill_dirs), 3)

        for skill_dir in skill_dirs:
            skill_md = skill_dir / "SKILL.md"
            self.assertTrue(skill_md.is_file(), f"Missing SKILL.md in {skill_dir}")
            text = skill_md.read_text(encoding="utf-8")

            fm_match = _FRONTMATTER_RE.match(text)
            self.assertIsNotNone(fm_match, f"Missing YAML frontmatter in {skill_md}")
            fm = fm_match.group(1)

            name_match = _NAME_RE.search(fm)
            self.assertIsNotNone(name_match, f"Missing valid lowercase name in {skill_md}")
            self.assertEqual(name_match.group(1), skill_dir.name)

            desc_match = _DESC_BLOCK_RE.search(fm)
            self.assertIsNotNone(desc_match, f"Missing description in {skill_md}")
            desc_text = (desc_match.group(1) or desc_match.group(2) or "").strip()
            self.assertGreater(len(desc_text), 10)

            for link in _MD_LINK_RE.findall(text):
                if link.startswith(("http://", "https://", "#")):
                    continue
                target_rel = link.split("#", 1)[0]
                resolved = (skill_dir / target_rel).resolve()
                self.assertTrue(
                    resolved.exists(),
                    f"Broken relative link {link!r} in {skill_md}",
                )

    def test_no_leaked_personal_paths_or_tokens(self) -> None:
        for file_path in sorted(REPO_ROOT.rglob("*")):
            if not file_path.is_file():
                continue
            if any(part in check_text_hygiene.SKIP_DIRS for part in file_path.parts):
                continue
            if file_path.suffix.lower() not in {".md", ".py", ".json", ".yml", ".yaml", ".txt"}:
                continue
            content = file_path.read_text(encoding="utf-8")
            for pattern in _FORBIDDEN_PATTERNS:
                self.assertNotIn(
                    pattern,
                    content,
                    f"Forbidden private/secret pattern {pattern!r} found in {file_path}",
                )

    def test_repo_text_hygiene_is_clean(self) -> None:
        report = check_text_hygiene.audit_paths([REPO_ROOT])
        self.assertEqual(report["status"], "pass", msg=f"Hygiene findings: {report['findings']}")
        self.assertEqual(report["findings"], [])


if __name__ == "__main__":
    unittest.main()
