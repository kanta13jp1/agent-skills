"""Unit and real ffmpeg/ffprobe E2E tests for video_qc.py."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "skills" / "video-delivery-qc" / "scripts"))
import video_qc  # noqa: E402

HAS_FFMPEG = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))

SAMPLE_EBUR128_STDERR = """\
[Parsed_ebur128_0 @ 000001] t: 0.1  M: -14.2 S: -14.2 I: -14.2 LUFS LRA: 0.0 LU
[Parsed_ebur128_0 @ 000001] t: 1.9  M: -13.8 S: -13.9 I: -14.0 LUFS LRA: 0.4 LU
[Parsed_ebur128_0 @ 000001] Summary:

  Integrated loudness:
    I:         -14.1 LUFS
    Threshold: -24.1 LUFS

  Loudness range:
    LRA:         1.2 LU
    Threshold: -34.1 LUFS
    LRA low:   -14.9 LUFS
    LRA high:  -13.7 LUFS

  True peak:
    Peak:       -1.5 dBFS
"""


class TestVideoQcParser(unittest.TestCase):
    def test_parse_ebur128_summary_extracts_final_block(self) -> None:
        parsed = video_qc.parse_ebur128_summary(SAMPLE_EBUR128_STDERR)
        self.assertEqual(parsed["integrated_lufs"], -14.1)
        self.assertEqual(parsed["lra_lu"], 1.2)
        self.assertEqual(parsed["true_peak_dbtp"], -1.5)

    def test_parse_ebur128_summary_handles_missing_summary(self) -> None:
        parsed = video_qc.parse_ebur128_summary("no summary here")
        self.assertIsNone(parsed["integrated_lufs"])
        self.assertIsNone(parsed["lra_lu"])
        self.assertIsNone(parsed["true_peak_dbtp"])


@unittest.skipUnless(HAS_FFMPEG, "ffmpeg and ffprobe are required for E2E video QC tests")
class TestVideoQcE2E(unittest.TestCase):
    def test_landscape_1080p_pass_and_contact_sheet_png(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            video_path = tmp_dir / "sample_1080p.mp4"
            cs_path = tmp_dir / "contact_sheet.png"

            cmd = [
                "ffmpeg",
                "-y",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                "testsrc2=size=1920x1080:rate=30:duration=2",
                "-f",
                "lavfi",
                "-i",
                "sine=frequency=440:sample_rate=48000:duration=2",
                "-af",
                "loudnorm=I=-14:TP=-1.5:LRA=1",
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-ar",
                "48000",
                "-b:a",
                "128k",
                str(video_path),
            ]
            subprocess.run(cmd, check=True)

            stdout_capture: list[str] = []
            orig_stdout = sys.stdout
            try:
                from io import StringIO

                buf = StringIO()
                sys.stdout = buf
                rc = video_qc.main(
                    [
                        str(video_path),
                        "--profile",
                        "landscape_1080p",
                        "--contact-sheet",
                        str(cs_path),
                        "--json",
                    ]
                )
                stdout_capture.append(buf.getvalue())
            finally:
                sys.stdout = orig_stdout

            report = json.loads(stdout_capture[0])
            self.assertEqual(rc, 0, msg=f"QC failed unexpectedly: {report}")
            self.assertEqual(report["status"], "pass")
            self.assertEqual(report["video"]["width"], 1920)
            self.assertEqual(report["video"]["height"], 1080)
            self.assertIsInstance(report["audio"]["loudness"]["integrated_lufs"], float)
            self.assertTrue(cs_path.is_file())
            self.assertTrue(cs_path.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))

            # Exceeding tight max-size-mb budget must fail with exit code 1.
            rc_size = video_qc.main([str(video_path), "--max-size-mb", "0.0001"])
            self.assertEqual(rc_size, 1)

    def test_silent_video_fails_by_default_and_passes_with_allow_silent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            video_path = Path(tmp) / "silent.mp4"
            cmd = [
                "ffmpeg",
                "-y",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                "testsrc2=size=640x360:rate=24:duration=1",
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                str(video_path),
            ]
            subprocess.run(cmd, check=True)

            self.assertEqual(video_qc.main([str(video_path)]), 1)
            self.assertEqual(video_qc.main([str(video_path), "--allow-silent"]), 0)


if __name__ == "__main__":
    unittest.main()
