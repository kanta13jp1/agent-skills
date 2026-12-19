"""Contract tests for .github/workflows/ci.yml and ffmpeg scope classification."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
WORKFLOW_PATH = REPO_ROOT / ".github" / "workflows" / "ci.yml"
SCRIPTS_DIR = REPO_ROOT / ".github" / "scripts"

sys.path.insert(0, str(SCRIPTS_DIR))
import classify_ffmpeg_scope  # noqa: E402


class TestCiWorkflowContract(unittest.TestCase):
    def setUp(self) -> None:
        self.workflow_text = WORKFLOW_PATH.read_text(encoding="utf-8")

    def test_least_privilege_concurrency_timeout_and_checkout_hardening(self) -> None:
        self.assertRegex(self.workflow_text, r"(?m)^  workflow_dispatch:\s*$")
        self.assertRegex(
            self.workflow_text,
            r"(?ms)^permissions:\n  contents: read\s*$",
        )
        self.assertNotIn(": write", self.workflow_text)
        self.assertRegex(
            self.workflow_text,
            r"(?ms)^concurrency:\n  group: ci-\$\{\{ github\.workflow \}\}-\$\{\{ github\.event\.pull_request\.number \|\| github\.ref \}\}\n  cancel-in-progress: \$\{\{ github\.event_name == 'pull_request' \}\}",
        )
        self.assertRegex(self.workflow_text, r"(?m)^    timeout-minutes: \d+\s*$")
        self.assertIn("fetch-depth: 2", self.workflow_text)
        self.assertIn("persist-credentials: false", self.workflow_text)
        self.assertIn("os: [ubuntu-latest, windows-latest]", self.workflow_text)

    def test_core_tests_and_hygiene_remain_unconditional_without_paths_ignore(self) -> None:
        # Documentation/template edits must still run schema/privacy and text hygiene tests.
        self.assertNotIn("paths-ignore:", self.workflow_text)
        self.assertIn("run: python -B -m unittest discover -s tests -v", self.workflow_text)
        self.assertIn(
            "run: python -B skills/windows-powershell-guard/scripts/check_text_hygiene.py . --json",
            self.workflow_text,
        )

    def test_ffmpeg_setup_steps_are_gated_by_classifier_and_env_inputs(self) -> None:
        self.assertIn("id: ffmpeg_scope", self.workflow_text)
        self.assertIn("GITHUB_EVENT_NAME: ${{ github.event_name }}", self.workflow_text)
        self.assertIn("GITHUB_EVENT_BEFORE: ${{ github.event.before }}", self.workflow_text)
        self.assertIn("run: python -B .github/scripts/classify_ffmpeg_scope.py", self.workflow_text)
        self.assertIn(
            "if: runner.os == 'Linux' && steps.ffmpeg_scope.outputs.should_install_ffmpeg == 'true'",
            self.workflow_text,
        )
        self.assertIn(
            "if: runner.os == 'Windows' && steps.ffmpeg_scope.outputs.should_install_ffmpeg == 'true'",
            self.workflow_text,
        )

    def test_classifier_triggers_ffmpeg_for_video_qc_and_ci_paths(self) -> None:
        watched_samples = [
            "skills/video-delivery-qc/scripts/video_qc.py",
            "skills/video-delivery-qc/SKILL.md",
            r"skills\video-delivery-qc\references\delivery-checklist.md",
            "tests/test_video_qc.py",
            ".github/workflows/ci.yml",
            ".github/scripts/classify_ffmpeg_scope.py",
            ".gitattributes",
        ]
        for sample in watched_samples:
            should_install, _ = classify_ffmpeg_scope.classify_changed_paths([sample])
            self.assertTrue(should_install, f"Expected ffmpeg setup for {sample!r}")

    def test_classifier_skips_ffmpeg_for_docs_templates_and_unrelated_skills(self) -> None:
        non_ffmpeg_batches = [
            ["CHANGELOG.md"],
            ["SUPPORT.md"],
            ["SECURITY.md"],
            ["CODE_OF_CONDUCT.md"],
            ["README.md", "README.ja.md"],
            [".github/ISSUE_TEMPLATE/bug_report.md"],
            [".github/PULL_REQUEST_TEMPLATE.md"],
            [
                "skills/windows-powershell-guard/scripts/check_text_hygiene.py",
                "tests/test_check_text_hygiene.py",
            ],
            [
                "skills/primary-source-oss-review/scripts/oss_repo_snapshot.py",
                "tests/test_oss_repo_snapshot.py",
            ],
        ]
        for batch in non_ffmpeg_batches:
            should_install, _ = classify_ffmpeg_scope.classify_changed_paths(batch)
            self.assertFalse(should_install, f"Expected ffmpeg skip for {batch!r}")

    def test_classifier_fails_closed_on_dispatch_missing_before_or_git_errors(self) -> None:
        for event_name in ("workflow_dispatch", "schedule", ""):
            decision = classify_ffmpeg_scope.decide_scope(
                event_name=event_name,
                before_sha="",
                repo_root=REPO_ROOT,
            )
            self.assertTrue(decision["should_install_ffmpeg"])

        zero_sha_decision = classify_ffmpeg_scope.decide_scope(
            event_name="push",
            before_sha="0" * 40,
            repo_root=REPO_ROOT,
        )
        self.assertTrue(zero_sha_decision["should_install_ffmpeg"])

        should_install, reason = classify_ffmpeg_scope.classify_changed_paths([])
        self.assertTrue(should_install)
        self.assertIn("fail_closed", reason)

        failed_proc = mock.Mock(returncode=128, stdout="", stderr="fatal: bad revision")
        with mock.patch.object(classify_ffmpeg_scope, "_run_git", return_value=failed_proc):
            pr_err = classify_ffmpeg_scope.decide_scope(
                event_name="pull_request",
                before_sha="",
                repo_root=REPO_ROOT,
            )
            self.assertTrue(pr_err["should_install_ffmpeg"])

            push_err = classify_ffmpeg_scope.decide_scope(
                event_name="push",
                before_sha="a" * 40,
                repo_root=REPO_ROOT,
            )
            self.assertTrue(push_err["should_install_ffmpeg"])

    def test_github_output_sanitizes_newlines(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_path = Path(tmp) / "github_output.txt"
            classify_ffmpeg_scope.write_github_output(
                out_path,
                should_install_ffmpeg=False,
                reason="ok\ninjected=true\r\n",
            )
            text = out_path.read_text(encoding="utf-8")
            lines = text.splitlines()
            self.assertEqual(len(lines), 2)
            self.assertEqual(lines[0], "should_install_ffmpeg=false")
            self.assertEqual(lines[1], "reason=ok injected=true")
            self.assertNotIn("\ninjected=true", text)


if __name__ == "__main__":
    unittest.main()
