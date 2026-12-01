#!/usr/bin/env python3
"""Deterministic video delivery QC CLI using ffprobe and ffmpeg (EBU R128)."""

from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

PROFILES: dict[str, tuple[int, int] | None] = {
    "any": None,
    "landscape_1080p": (1920, 1080),
    "vertical_shorts": (1080, 1920),
}

_SUMMARY_HEADER_RE = re.compile(r"(?:^|\]\s*)Summary:\s*$", re.MULTILINE)
_INTEGRATED_RE = re.compile(r"^\s*I:\s*(-?\d+(?:\.\d+)?)\s*LUFS\b", re.MULTILINE)
_LRA_RE = re.compile(r"^\s*LRA:\s*(-?\d+(?:\.\d+)?)\s*LU\b", re.MULTILINE)
_TRUE_PEAK_RE = re.compile(
    r"True peak:\s*(?:\r?\n)+\s*Peak:\s*(-?\d+(?:\.\d+)?)\s*dBFS\b",
    re.MULTILINE,
)


def parse_ebur128_summary(stderr_text: str) -> dict[str, float | None]:
    """Parse integrated LUFS, LRA, and true peak from ffmpeg ebur128 Summary block."""
    matches = list(_SUMMARY_HEADER_RE.finditer(stderr_text))
    if not matches:
        return {"integrated_lufs": None, "lra_lu": None, "true_peak_dbtp": None}

    summary_block = stderr_text[matches[-1].end() :]
    i_match = _INTEGRATED_RE.search(summary_block)
    lra_match = _LRA_RE.search(summary_block)
    tp_match = _TRUE_PEAK_RE.search(summary_block)

    return {
        "integrated_lufs": float(i_match.group(1)) if i_match else None,
        "lra_lu": float(lra_match.group(1)) if lra_match else None,
        "true_peak_dbtp": float(tp_match.group(1)) if tp_match else None,
    }


def _safe_float(value: Any) -> float | None:
    if value is None:
        return None
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return None
    return parsed if math.isfinite(parsed) else None


def _safe_int(value: Any) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def probe_media(video_path: Path) -> dict[str, Any]:
    """Run ffprobe and return parsed format and streams JSON."""
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(video_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or f"ffprobe exited with {proc.returncode}")
    return json.loads(proc.stdout)


def measure_loudness(video_path: Path) -> dict[str, float | None]:
    """Measure ITU-R BS.1770 / EBU R128 loudness using ffmpeg."""
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-nostats",
        "-i",
        str(video_path),
        "-filter_complex",
        "ebur128=peak=true",
        "-f",
        "null",
        "-",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or f"ffmpeg ebur128 exited with {proc.returncode}")
    return parse_ebur128_summary(proc.stderr)


def generate_contact_sheet(
    video_path: Path,
    output_path: Path,
    *,
    duration_sec: float,
    fps: float,
    cols: int,
    tile_width: int,
    max_rows: int = 10,
) -> dict[str, Any]:
    """Generate a PNG contact sheet grid without fontconfig/drawtext dependencies."""
    effective_fps = fps
    max_frames = cols * max_rows
    estimated_frames = max(1, math.ceil(max(duration_sec, 0.1) * effective_fps))
    if estimated_frames > max_frames and duration_sec > 0:
        effective_fps = max_frames / duration_sec
        estimated_frames = max_frames
    rows = max(1, min(max_rows, math.ceil(estimated_frames / cols)))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    vf = f"fps={effective_fps:.6g},scale={tile_width}:-1,tile={cols}x{rows}"
    cmd = [
        "ffmpeg",
        "-y",
        "-v",
        "error",
        "-i",
        str(video_path),
        "-vf",
        vf,
        "-frames:v",
        "1",
        str(output_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0 or not output_path.is_file():
        raise RuntimeError(proc.stderr.strip() or f"contact sheet generation failed ({proc.returncode})")
    return {
        "path": str(output_path),
        "cols": cols,
        "rows": rows,
        "effective_fps": round(effective_fps, 4),
        "tile_width": tile_width,
        "bytes": output_path.stat().st_size,
    }


def evaluate_video(
    video_path: Path,
    *,
    profile: str = "any",
    target_lufs: float = -14.0,
    lufs_tolerance: float = 2.5,
    max_true_peak: float = -1.0,
    max_size_mb: float | None = None,
    min_duration: float = 0.5,
    max_duration: float | None = None,
    allow_silent: bool = False,
    contact_sheet: Path | None = None,
    cs_fps: float = 1.0,
    cs_cols: int = 4,
    cs_tile_width: int = 320,
) -> dict[str, Any]:
    """Run all deterministic QC checks and return a structured report dict."""
    probe = probe_media(video_path)
    fmt = probe.get("format") or {}
    streams = probe.get("streams") or []

    video_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)

    size_bytes = video_path.stat().st_size
    size_mb = round(size_bytes / (1024 * 1024), 4)
    duration_sec = _safe_float(fmt.get("duration"))
    if duration_sec is None and video_stream is not None:
        duration_sec = _safe_float(video_stream.get("duration"))

    failures: list[str] = []

    if video_stream is None:
        failures.append("missing_video_stream")
        width = None
        height = None
        vcodec = None
    else:
        width = _safe_int(video_stream.get("width"))
        height = _safe_int(video_stream.get("height"))
        vcodec = video_stream.get("codec_name")
        expected_dims = PROFILES[profile]
        if expected_dims is not None and (width, height) != expected_dims:
            failures.append(
                f"resolution_mismatch: expected {expected_dims[0]}x{expected_dims[1]}, got {width}x{height}"
            )
        elif not width or not height or width <= 0 or height <= 0:
            failures.append(f"invalid_resolution: {width}x{height}")

    if duration_sec is None or duration_sec < min_duration:
        failures.append(f"duration_below_min: {duration_sec}s < {min_duration}s")
    if max_duration is not None and duration_sec is not None and duration_sec > max_duration:
        failures.append(f"duration_above_max: {duration_sec}s > {max_duration}s")

    if max_size_mb is not None and size_mb > max_size_mb:
        failures.append(f"file_size_exceeded: {size_mb} MB > {max_size_mb} MB")

    loudness: dict[str, float | None] | None = None
    acodec: str | None = None
    sample_rate: int | None = None

    if audio_stream is None:
        if not allow_silent:
            failures.append("missing_audio_stream")
    else:
        acodec = audio_stream.get("codec_name")
        sample_rate = _safe_int(audio_stream.get("sample_rate"))
        if acodec != "aac":
            failures.append(f"audio_codec_not_aac: got {acodec}")
        if sample_rate is None or sample_rate < 44100:
            failures.append(f"audio_sample_rate_low: got {sample_rate}")
        loudness = measure_loudness(video_path)
        i_lufs = loudness.get("integrated_lufs")
        tp_dbtp = loudness.get("true_peak_dbtp")
        if i_lufs is None:
            failures.append("loudness_unmeasurable")
        elif abs(i_lufs - target_lufs) > lufs_tolerance:
            failures.append(
                f"loudness_out_of_range: {i_lufs} LUFS (target {target_lufs} ± {lufs_tolerance})"
            )
        if tp_dbtp is not None and tp_dbtp > max_true_peak:
            failures.append(f"true_peak_exceeded: {tp_dbtp} dBTP > {max_true_peak} dBTP")

    cs_info: dict[str, Any] | None = None
    if contact_sheet is not None and video_stream is not None:
        cs_info = generate_contact_sheet(
            video_path,
            contact_sheet,
            duration_sec=duration_sec or 1.0,
            fps=cs_fps,
            cols=cs_cols,
            tile_width=cs_tile_width,
        )

    return {
        "status": "pass" if not failures else "fail",
        "file": str(video_path),
        "profile": profile,
        "size_bytes": size_bytes,
        "size_mb": size_mb,
        "duration_sec": round(duration_sec, 3) if duration_sec is not None else None,
        "video": {"codec": vcodec, "width": width, "height": height},
        "audio": {
            "present": audio_stream is not None,
            "codec": acodec,
            "sample_rate": sample_rate,
            "loudness": loudness,
        },
        "contact_sheet": cs_info,
        "failures": failures,
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Deterministic video delivery QC gate.")
    parser.add_argument("input_video", help="Path to the rendered video file.")
    parser.add_argument("--profile", choices=sorted(PROFILES.keys()), default="any")
    parser.add_argument("--target-lufs", type=float, default=-14.0)
    parser.add_argument("--lufs-tolerance", type=float, default=2.5)
    parser.add_argument("--max-true-peak", type=float, default=-1.0)
    parser.add_argument("--max-size-mb", type=float, default=None)
    parser.add_argument("--min-duration", type=float, default=0.5)
    parser.add_argument("--max-duration", type=float, default=None)
    parser.add_argument("--allow-silent", action="store_true")
    parser.add_argument("--contact-sheet", default=None, help="Output PNG path for contact sheet.")
    parser.add_argument("--cs-fps", type=float, default=1.0)
    parser.add_argument("--cs-cols", type=int, default=4)
    parser.add_argument("--cs-tile-width", type=int, default=320)
    parser.add_argument("--json", action="store_true", help="Print JSON output.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        print(json.dumps({"status": "error", "error": "ffmpeg and ffprobe must be on PATH"}), file=sys.stderr)
        return 2

    video_path = Path(args.input_video)
    if not video_path.is_file():
        print(json.dumps({"status": "error", "error": f"input file not found: {video_path}"}), file=sys.stderr)
        return 2

    try:
        report = evaluate_video(
            video_path,
            profile=args.profile,
            target_lufs=args.target_lufs,
            lufs_tolerance=args.lufs_tolerance,
            max_true_peak=args.max_true_peak,
            max_size_mb=args.max_size_mb,
            min_duration=args.min_duration,
            max_duration=args.max_duration,
            allow_silent=args.allow_silent,
            contact_sheet=Path(args.contact_sheet) if args.contact_sheet else None,
            cs_fps=args.cs_fps,
            cs_cols=args.cs_cols,
            cs_tile_width=args.cs_tile_width,
        )
    except Exception as exc:
        print(json.dumps({"status": "error", "error": str(exc)}), file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"[{report['status'].upper()}] {report['file']} ({report['size_mb']} MB, {report['duration_sec']}s)")
        for failure in report["failures"]:
            print(f"  - {failure}")

    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
