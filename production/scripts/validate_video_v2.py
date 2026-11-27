"""Audit an encoded BABEL deliverable without modifying its media or project.

Technical checks do not certify artistic similarity. Dark-frame statistics are
diagnostics only; intentional dark scenes do not fail the audit.
"""
from __future__ import annotations

import argparse
from datetime import datetime
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys


PROJECT = Path(__file__).resolve().parents[1]
DEFAULT_FFMPEG = (
    "D:/app/ffmpeg/ffmpeg-2026-05-21-git-0857141823-essentials_build/bin/ffmpeg.exe"
)
EXPECTED_FRAMES = 595
EXPECTED_FPS = Fraction(30, 1)


def run_command(command: list[str], timeout: int = 180) -> dict:
    """Capture executable failures as evidence, including missing executables."""
    try:
        result = subprocess.run(
            command, capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=timeout, check=False,
        )
        return {
            "command": command,
            "returncode": result.returncode,
            "stdout": result.stdout.strip(),
            "stderr": result.stderr.strip(),
        }
    except (OSError, subprocess.TimeoutExpired) as error:
        return {"command": command, "returncode": None, "error": str(error)}


def probe_media(executable: str, path: Path) -> dict:
    result = run_command([
        executable, "-v", "error", "-count_frames", "-show_streams",
        "-show_format", "-of", "json", str(path),
    ])
    if result["returncode"] == 0:
        try:
            result["media"] = json.loads(result.pop("stdout"))
        except (json.JSONDecodeError, KeyError) as error:
            result["parse_error"] = str(error)
    return result


def same_rate(value: str | None, expected: Fraction) -> bool:
    try:
        return Fraction(value or "0/1") == expected
    except (ValueError, ZeroDivisionError):
        return False


def as_int(value) -> int | None:
    try:
        return int(value)
    except (ValueError, TypeError):
        return None


def audio_packet_hash(executable: str, path: Path) -> dict:
    # The hash muxer hashes the copied encoded audio packet payloads. Container
    # metadata, timestamps and MP4 layout do not affect this comparison.
    result = run_command([
        executable, "-v", "error", "-i", str(path), "-map", "0:a:0",
        "-vn", "-c:a", "copy", "-f", "hash", "-hash", "sha256", "-",
    ])
    match = re.search(r"SHA256=([0-9a-fA-F]{64})", result.get("stdout", ""))
    result["sha256"] = match.group(1).lower() if match else None
    result["success"] = result["returncode"] == 0 and match is not None
    return result


def frame_mapping_audit(path: Path) -> dict:
    expected = [
        {"reference_frame": n, "blender_frame": (5 * n + 3) // 6 + 1}
        for n in range(EXPECTED_FRAMES)
    ]
    result = {
        "path": str(path),
        "reference_indexing": "zero-based",
        "blender_indexing": "one-based",
        "formula": "blender_frame=(5*reference_frame+3)//6+1",
        "expected_reference_frames": EXPECTED_FRAMES,
        "expected_authoring_frames": 496,
    }
    try:
        actual = json.loads(path.read_text(encoding="utf-8-sig"))
        actual_refs = [row.get("reference_frame") for row in actual]
        actual_blender = [row.get("blender_frame") for row in actual]
        valid_blender = [f for f in actual_blender if isinstance(f, int)]
        result.update({
            "rows": len(actual),
            "matches_formula_and_order": actual == expected,
            "covers_reference_0_to_594": actual_refs == list(range(595)),
            "covers_authoring_1_to_496": set(valid_blender) == set(range(1, 497)),
            "unique_authoring_frames": len(set(valid_blender)),
            "reused_authoring_frame_occurrences": len(valid_blender) - len(set(valid_blender)),
        })
        result["passed"] = all(result[k] for k in [
            "matches_formula_and_order", "covers_reference_0_to_594",
            "covers_authoring_1_to_496",
        ])
    except (OSError, ValueError, TypeError, AttributeError) as error:
        result.update({"passed": False, "error": str(error)})
    return result


def decoded_frame_diagnostics(path: Path) -> dict:
    try:
        import cv2
        import numpy as np
    except ImportError as error:
        return {
            "available": False,
            "error": str(error),
            "scope": "Optional independent OpenCV decoder was not run.",
        }

    capture = cv2.VideoCapture(str(path))
    result = {
        "available": True,
        "opencv_version": cv2.__version__,
        "opened": capture.isOpened(),
        "center_region": "middle 50% of width and middle 50% of height",
        "luminance_units": "OpenCV BGR-to-gray output, 0 to 255",
        "black_definition": "whole-frame maximum luminance <= 1",
        "near_black_definition": "whole-frame mean < 1 and 99th percentile < 3",
        "black_frame_policy": "diagnostic only; no artistic dark-frame failure assertion",
        "frames": [],
        "all_black_frames": [],
        "near_black_frames": [],
        "unexpected_size_frames": [],
    }
    index = 0
    try:
        while capture.isOpened():
            decoded, frame = capture.read()
            if not decoded:
                break
            height, width = frame.shape[:2]
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            center = gray[height // 4:3 * height // 4, width // 4:3 * width // 4]
            mean = float(gray.mean())
            maximum = int(gray.max())
            p99 = float(np.percentile(gray, 99))
            result["frames"].append({
                "reference_frame": index,
                "time_seconds": round(index / 30, 6),
                "blender_frame": (5 * index + 3) // 6 + 1,
                "center_mean_luminance": round(float(center.mean()), 6),
                "whole_mean_luminance": round(mean, 6),
                "whole_max_luminance": maximum,
                "whole_p99_luminance": round(p99, 6),
            })
            if maximum <= 1:
                result["all_black_frames"].append(index)
            if mean < 1 and p99 < 3:
                result["near_black_frames"].append(index)
            if (width, height) != (2560, 1440):
                result["unexpected_size_frames"].append(index)
            index += 1
    except Exception as error:
        result["decode_error"] = str(error)
    finally:
        capture.release()
    result["decoded_frames"] = index
    result["decoded_all_595"] = index == EXPECTED_FRAMES and "decode_error" not in result
    if result["frames"]:
        means = [frame["center_mean_luminance"] for frame in result["frames"]]
        result["center_mean_summary"] = {
            "minimum": min(means),
            "maximum": max(means),
            "average": round(sum(means) / len(means), 6),
        }
    return result


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--video", type=Path, default=PROJECT / "deliverables/BABEL_v2_1440p.mp4")
    parser.add_argument("--ffmpeg", default=os.environ.get("FFMPEG_PATH") or DEFAULT_FFMPEG)
    parser.add_argument("--ffprobe", default=os.environ.get("FFPROBE_PATH"))
    parser.add_argument("--reference", type=Path, default=PROJECT / "assets/reference/EXAMPLE.mp4")
    parser.add_argument("--report", type=Path, default=PROJECT / "qa/video-audit-v2.json")
    args = parser.parse_args()
    video = args.video.resolve()
    reference = args.reference.resolve()
    ffprobe = args.ffprobe or str(Path(args.ffmpeg).with_name(
        "ffprobe.exe" if str(args.ffmpeg).lower().endswith(".exe") else "ffprobe"
    ))
    report = {
        "recorded_at": datetime.now().astimezone().isoformat(),
        "video": str(video),
        "reference": str(reference),
        "expected": {"width": 2560, "height": 1440, "fps": "30/1", "frames": 595, "audio_sample_rate": 48000},
        "visual_acceptance": "not assessed by this script",
        "checks": {},
    }
    checks = report["checks"]
    checks["video_exists"] = video.is_file()
    checks["reference_exists"] = reference.is_file()

    if video.is_file():
        report["video_sha256"] = file_sha256(video)
        report["ffprobe"] = probe_media(ffprobe, video)
        probe = report["ffprobe"]
        media = probe.get("media", {})
        streams = media.get("streams", [])
        vstream = next((s for s in streams if s.get("codec_type") == "video"), {})
        astream = next((s for s in streams if s.get("codec_type") == "audio"), {})
        checks["ffprobe_success"] = probe["returncode"] == 0 and bool(media)
        checks["resolution_2560x1440"] = (vstream.get("width"), vstream.get("height")) == (2560, 1440)
        checks["average_rate_30fps"] = same_rate(vstream.get("avg_frame_rate"), EXPECTED_FPS)
        checks["nominal_rate_30fps"] = same_rate(vstream.get("r_frame_rate"), EXPECTED_FPS)
        checks["ffprobe_read_595_video_frames"] = as_int(vstream.get("nb_read_frames")) == EXPECTED_FRAMES
        checks["audio_48000hz"] = as_int(astream.get("sample_rate")) == 48000
        checks["audio_codec_aac"] = astream.get("codec_name") == "aac"
        report["container_duration_seconds"] = media.get("format", {}).get("duration")
        report["expected_video_duration_seconds"] = EXPECTED_FRAMES / float(EXPECTED_FPS)

        decode = run_command([
            args.ffmpeg, "-v", "error", "-xerror", "-i", str(video),
            "-map", "0:v:0", "-map", "0:a:0", "-f", "null", "-",
        ])
        report["ffmpeg_complete_video_audio_decode"] = decode
        checks["complete_video_audio_decode_without_errors"] = (
            decode["returncode"] == 0 and not decode.get("stderr")
        )
        diagnostics = decoded_frame_diagnostics(video)
        report["frame_diagnostics"] = diagnostics
        if diagnostics["available"]:
            checks["opencv_decoded_all_595"] = diagnostics["decoded_all_595"]
            checks["opencv_all_frames_2560x1440"] = (
                diagnostics["decoded_frames"] > 0 and not diagnostics["unexpected_size_frames"]
            )
        else:
            report["optional_checks_not_run"] = ["OpenCV independent frame decoding and luminance diagnostics"]

        output_hash = audio_packet_hash(args.ffmpeg, video)
        source_hash = audio_packet_hash(args.ffmpeg, reference) if reference.is_file() else {"success": False, "sha256": None, "error": "Reference video missing"}
        audio_equal = bool(
            output_hash["success"] and source_hash["success"]
            and output_hash["sha256"] == source_hash["sha256"]
        )
        report["audio_identity"] = {
            "method": "SHA-256 of all encoded AAC packet payloads via ffmpeg -c:a copy -f hash -hash sha256; excludes container timestamps and metadata",
            "output": output_hash,
            "reference": source_hash,
            "identical_encoded_payloads": audio_equal,
            "scope": "Bitstream payload identity only; not a subjective listening test or a timestamp/sync test",
        }
        checks["reference_audio_payload_sha256_matches"] = audio_equal
        source_probe = probe_media(ffprobe, reference) if reference.is_file() else {}
        source_streams = source_probe.get("media", {}).get("streams", [])
        source_audio = next((s for s in source_streams if s.get("codec_type") == "audio"), {})
        alignment = {
            "reference": {key: source_audio.get(key) for key in ["start_time", "duration", "time_base"]},
            "output": {key: astream.get(key) for key in ["start_time", "duration", "time_base"]},
            "tolerance_seconds": 1 / 48000,
            "scope": "Stream start and duration metadata only; visual event alignment still requires playback review",
        }
        try:
            start_delta = Fraction(astream["start_time"]) - Fraction(source_audio["start_time"])
            duration_delta = Fraction(astream["duration"]) - Fraction(source_audio["duration"])
            alignment.update({
                "start_delta_seconds": float(start_delta),
                "duration_delta_seconds": float(duration_delta),
                "matches_within_one_sample": abs(start_delta) <= Fraction(1, 48000) and abs(duration_delta) <= Fraction(1, 48000),
            })
        except (KeyError, TypeError, ValueError, ZeroDivisionError) as error:
            alignment.update({"matches_within_one_sample": False, "error": str(error)})
        report["audio_stream_alignment"] = alignment
        checks["audio_start_and_duration_match_reference"] = alignment["matches_within_one_sample"]

    mapping = frame_mapping_audit(PROJECT / "qa/frame-map.json")
    report["frame_mapping"] = mapping
    checks["frame_mapping_complete_and_correct"] = mapping["passed"]
    report["technical_checks_passed"] = bool(checks) and all(checks.values())
    report["failed_checks"] = [name for name, passed in checks.items() if not passed]
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "report": str(args.report.resolve()),
        "technical_checks_passed": report["technical_checks_passed"],
        "failed_checks": report["failed_checks"],
        "visual_acceptance": report["visual_acceptance"],
    }, ensure_ascii=False, indent=2))
    return 0 if report["technical_checks_passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
