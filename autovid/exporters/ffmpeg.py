from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from autovid.errors import AutoVidError


def _run_command(command: list[str], stage: str) -> None:
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0:
        raise AutoVidError(stage, "FFmpeg command failed", {"command": command, "stderr": result.stderr[-2000:]})


def _resolution_parts(resolution: str) -> tuple[str, str]:
    width, height = resolution.split("x", 1)
    return width, height


def _render_clip(clip: dict, output_path: Path, output_config: dict) -> None:
    width, height = _resolution_parts(output_config["resolution"])
    fps = str(output_config["fps"])
    codec = output_config["codec"]
    crf = str(output_config["crf"])
    preset = output_config["preset"]
    audio_codec = output_config["audio_codec"]
    audio_bitrate = output_config["audio_bitrate"]

    if clip["clip_kind"] == "a_roll":
        command = [
            "ffmpeg",
            "-y",
            "-ss",
            str(clip["video_source"]["start_seconds"]),
            "-i",
            clip["video_source"]["path"],
            "-t",
            str(clip["duration_seconds"]),
            "-vf",
            f"scale={width}:{height},fps={fps}",
            "-c:v",
            codec,
            "-crf",
            crf,
            "-preset",
            preset,
            "-c:a",
            audio_codec,
            "-b:a",
            audio_bitrate,
            "-pix_fmt",
            "yuv420p",
            str(output_path),
        ]
        _run_command(command, "export")
        return

    video_source = clip["video_source"]
    audio_source = clip["audio_source"]
    if video_source["media_type"] == "image":
        command = [
            "ffmpeg",
            "-y",
            "-loop",
            "1",
            "-i",
            video_source["path"],
            "-ss",
            str(audio_source["start_seconds"]),
            "-i",
            audio_source["path"],
            "-t",
            str(clip["duration_seconds"]),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-vf",
            f"scale={width}:{height},fps={fps}",
            "-c:v",
            codec,
            "-crf",
            crf,
            "-preset",
            preset,
            "-c:a",
            audio_codec,
            "-b:a",
            audio_bitrate,
            "-pix_fmt",
            "yuv420p",
            "-shortest",
            str(output_path),
        ]
    else:
        command = [
            "ffmpeg",
            "-y",
            "-stream_loop",
            "-1",
            "-i",
            video_source["path"],
            "-ss",
            str(audio_source["start_seconds"]),
            "-i",
            audio_source["path"],
            "-t",
            str(clip["duration_seconds"]),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-vf",
            f"scale={width}:{height},fps={fps}",
            "-c:v",
            codec,
            "-crf",
            crf,
            "-preset",
            preset,
            "-c:a",
            audio_codec,
            "-b:a",
            audio_bitrate,
            "-pix_fmt",
            "yuv420p",
            "-shortest",
            str(output_path),
        ]
    _run_command(command, "export")


def export_mp4(edit_plan: dict, output_path: Path, output_config: dict, artifacts_dir: Path) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    render_dir = artifacts_dir / "rendered_clips"
    render_dir.mkdir(parents=True, exist_ok=True)

    rendered_clips: list[Path] = []
    for index, clip in enumerate(edit_plan["timeline"]):
        rendered_path = render_dir / f"{index:03d}-{clip['clip_id']}.mp4"
        _render_clip(clip, rendered_path, output_config)
        rendered_clips.append(rendered_path)

    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="utf-8") as handle:
        manifest_path = Path(handle.name)
        for clip_path in rendered_clips:
            handle.write(f"file '{clip_path.as_posix()}'\n")

    try:
        _run_command(
            [
                "ffmpeg",
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(manifest_path),
                "-c",
                "copy",
                str(output_path),
            ],
            "export",
        )
    except AutoVidError:
        _run_command(
            [
                "ffmpeg",
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(manifest_path),
                "-c:v",
                output_config["codec"],
                "-crf",
                str(output_config["crf"]),
                "-preset",
                output_config["preset"],
                "-c:a",
                output_config["audio_codec"],
                "-b:a",
                output_config["audio_bitrate"],
                str(output_path),
            ],
            "export",
        )
    finally:
        manifest_path.unlink(missing_ok=True)

    return output_path
