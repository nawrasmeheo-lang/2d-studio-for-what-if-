"""Per-shot technical review, preview generation, and assembly approval gate."""
from __future__ import annotations

import hashlib
import json
import math
import shutil
import subprocess
from pathlib import Path


def _probe(video: Path) -> dict:
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        raise RuntimeError("ffprobe is unavailable")
    result = subprocess.run(
        [ffprobe, "-v", "error", "-show_streams", "-show_format",
         "-of", "json", str(video)],
        check=True, capture_output=True, text=True,
    )
    return json.loads(result.stdout)


def _preview(video: Path, destination: Path, duration: float) -> bool:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return False
    destination.parent.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(
        [ffmpeg, "-y", "-loglevel", "error", "-ss", str(max(0.0, duration / 2)),
         "-i", str(video), "-frames:v", "1", str(destination)],
        capture_output=True,
    )
    return result.returncode == 0 and destination.is_file() and destination.stat().st_size > 0


def inspect_shot(video_path, expected_duration, viewport, report_dir) -> dict:
    """Probe a rendered shot and persist a preview plus machine-readable QA report.

    PASS means the video is readable and matches duration and requested dimensions.
    REVIEW means a recoverable tooling/preview limitation or a dimension mismatch.
    FAIL means the rendered artifact is missing, empty, or structurally invalid.
    """
    video = Path(video_path)
    report_root = Path(report_dir)
    report_root.mkdir(parents=True, exist_ok=True)
    stem = video.stem
    report_path = report_root / (stem + ".review.json")
    preview_path = report_root / (stem + ".preview.jpg")
    shot_sha256 = None
    if video.is_file():
        digest = hashlib.sha256()
        with video.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
        shot_sha256 = digest.hexdigest()
    previous_approval = False
    if report_path.is_file():
        try:
            previous = json.loads(report_path.read_text(encoding="utf-8"))
            previous_approval = (previous.get("approved") is True
                                 and previous.get("shot_sha256") == shot_sha256)
        except (OSError, ValueError, TypeError):
            previous_approval = False
    report = {
        "shot_sha256": shot_sha256,
        "approved": previous_approval,
        "shot": str(video),
        "preview": str(preview_path),
        "report": str(report_path),
        "status": "fail",
        "issues": [],
    }
    try:
        if not video.is_file() or video.stat().st_size <= 0:
            raise ValueError("rendered shot is missing or empty")
        if not math.isfinite(float(expected_duration)) or expected_duration <= 0:
            raise ValueError("expected shot duration must be positive and finite")
        data = _probe(video)
        streams = [item for item in data.get("streams", [])
                   if item.get("codec_type") == "video"]
        if not streams:
            raise ValueError("rendered shot has no video stream")
        stream = streams[0]
        duration = float(data.get("format", {}).get("duration", 0))
        width, height = int(stream.get("width", 0)), int(stream.get("height", 0))
        if not math.isfinite(duration) or duration <= 0 or width <= 0 or height <= 0:
            raise ValueError("rendered shot has invalid duration or dimensions")
        report.update({"duration_seconds": duration, "width": width, "height": height})
        if abs(duration - float(expected_duration)) > max(0.25, 2.0 / 24.0):
            report["issues"].append("duration_mismatch")
        if [width, height] != list(viewport):
            report["issues"].append("viewport_mismatch")
        if not _preview(video, preview_path, duration):
            report["issues"].append("preview_unavailable")
        report["status"] = "review" if report["issues"] else "pass"
    except (OSError, ValueError, TypeError, KeyError, json.JSONDecodeError,
            subprocess.SubprocessError, RuntimeError) as exc:
        report["issues"].append(str(exc))
        report["status"] = "fail"
    temporary = report_path.with_name(report_path.name + ".tmp")
    temporary.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                         encoding="utf-8")
    temporary.replace(report_path)
    return report


def require_approved_shots(reports) -> None:
    """Stop episode assembly unless every shot passed its technical review."""
    blocked = [item for item in reports
               if item.get("status") != "pass" and item.get("approved") is not True]
    if blocked:
        names = ", ".join(Path(item.get("shot", "unknown")).name for item in blocked)
        raise RuntimeError("shot review gate blocked episode assembly: " + names)
