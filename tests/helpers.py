from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from autovid.alignment import align_sections
from autovid.pipeline import run_sync_stage, run_transcription_stage
from autovid.project import discover_project
from autovid.screen import build_screen_report
from autovid.script_spec import parse_script


def ffmpeg_available() -> bool:
    return shutil.which("ffmpeg") is not None and shutil.which("ffprobe") is not None


def make_word_timestamps(text: str, *, start: float = 0.0, step: float = 0.35) -> dict:
    words = []
    cursor = start
    for token in text.split():
        end = cursor + step
        words.append({"word": token, "start": round(cursor, 3), "end": round(end, 3), "confidence": 0.99})
        cursor = end
    return {"text": text, "duration": round(cursor, 3), "words": words}


def write_base_project(project_dir: Path, *, script_text: str, llm_stub_file: Path | None = None, screen_mode: str = "suggest") -> None:
    (project_dir / "00_Notes" / "stubs" / "transcripts").mkdir(parents=True, exist_ok=True)
    (project_dir / "01_Footage" / "A-Roll").mkdir(parents=True, exist_ok=True)
    (project_dir / "01_Footage" / "Audio").mkdir(parents=True, exist_ok=True)
    (project_dir / "01_Footage" / "Screen").mkdir(parents=True, exist_ok=True)

    (project_dir / "00_Notes" / "FINAL_SCRIPT.md").write_text(script_text, encoding="utf-8")

    config = {
        "llm": {
            "provider": "stub",
            "model": "test-model",
            "temperature": 0.0,
            "stub_file": str(llm_stub_file) if llm_stub_file else None,
        },
        "transcription": {
            "provider": "stub",
            "model": "stub-whisper",
            "stub_dir": "00_Notes/stubs/transcripts",
        },
        "screen": {
            "mode": screen_mode,
            "default_duration_seconds": 1.0,
            "min_match_score": 0.2,
        },
        "output": {
            "artifacts_dir": "output/autovid",
            "resolution": "640x360",
            "fps": 30,
            "codec": "libx264",
            "crf": 23,
            "preset": "veryfast",
            "audio_codec": "aac",
            "audio_bitrate": "96k",
        },
        "section_match_threshold": 0.45,
        "max_candidates_per_section": 3,
    }
    (project_dir / "autovid.config.json").write_text(json.dumps(config, indent=2), encoding="utf-8")


def make_dummy_project(project_dir: Path, *, script_text: str) -> None:
    write_base_project(project_dir, script_text=script_text)
    (project_dir / "01_Footage" / "A-Roll" / "clip-one.mp4").write_text("dummy", encoding="utf-8")
    (project_dir / "01_Footage" / "Audio" / "clip-one.m4a").write_text("dummy", encoding="utf-8")


def generate_media_project(project_dir: Path, *, llm_stub_file: Path, screen_mode: str = "suggest") -> None:
    script_text = """# AutoVid Test Script

# [HOOK]
## First Frame
> hello there this is the hook
[SCREEN: dashboard]

# [POINT 1]
## Main Point
> now we explain the product quickly
"""
    write_base_project(project_dir, script_text=script_text, llm_stub_file=llm_stub_file, screen_mode=screen_mode)

    clip_path = project_dir / "01_Footage" / "A-Roll" / "clip-one.mp4"
    audio_path = project_dir / "01_Footage" / "Audio" / "clip-one.m4a"
    screen_path = project_dir / "01_Footage" / "Screen" / "dashboard.png"
    screen_extra_path = project_dir / "01_Footage" / "Screen" / "product-dashboard.mp4"

    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "color=c=blue:s=640x360:d=4",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440:sample_rate=48000:duration=4",
            "-shortest",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            str(clip_path),
        ],
        check=True,
        capture_output=True,
    )
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(clip_path),
            "-vn",
            "-c:a",
            "aac",
            str(audio_path),
        ],
        check=True,
        capture_output=True,
    )
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "color=c=green:s=640x360",
            "-frames:v",
            "1",
            str(screen_path),
        ],
        check=True,
        capture_output=True,
    )
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "color=c=red:s=640x360:d=2",
            "-f",
            "lavfi",
            "-i",
            "anullsrc=r=48000:cl=stereo",
            "-shortest",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            str(screen_extra_path),
        ],
        check=True,
        capture_output=True,
    )

    transcript_dir = project_dir / "00_Notes" / "stubs" / "transcripts"
    transcript = make_word_timestamps("hello there this is the hook now we explain the product quickly", step=0.3)
    (transcript_dir / "clip-one.json").write_text(json.dumps(transcript, indent=2), encoding="utf-8")


def build_stub_plan_for_project(project_dir: Path, *, sync_offset: float = 0.0, video_only: bool = False, screen_mode: str = "suggest") -> Path:
    context = discover_project(project_dir, video_only=video_only)
    parsed_script, sync_report = run_sync_stage(context, sync_offset=sync_offset, video_only=video_only)
    transcript_report = run_transcription_stage(context, sync_report)
    section_map = align_sections(parsed_script, transcript_report, context.config.section_match_threshold, context.config.max_candidates_per_section)
    screen_report = build_screen_report(parsed_script, section_map, context.screen_assets, context.config.screen)

    selections = []
    for entry in section_map.entries:
        if not entry.candidates:
            raise AssertionError(f"No candidates found for {entry.section_id}")
        inferred = None
        if screen_mode == "apply":
            inferred = next(
                (
                    suggestion.suggestion_id
                    for suggestion in screen_report.suggestions
                    if suggestion.section_id == entry.section_id and suggestion.source == "inferred" and suggestion.resolved
                ),
                None,
            )
        selections.append(
            {
                "section_id": entry.section_id,
                "candidate_id": entry.candidates[0].candidate_id,
                "action": "keep",
                "trim_start_seconds": 0.0,
                "trim_end_seconds": 0.0,
                "reason": "Select the highest-scoring candidate.",
                "inferred_screen_suggestion_id": inferred,
            }
        )

    stub_path = project_dir / "00_Notes" / "stubs" / "llm_plan.json"
    stub_path.write_text(json.dumps({"selections": selections}, indent=2), encoding="utf-8")
    return stub_path


def run_cli(command: list[str], *, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    merged_env = os.environ.copy()
    if env:
        merged_env.update(env)
    return subprocess.run(
        [sys.executable, "-m", "autovid", *command],
        capture_output=True,
        text=True,
        env=merged_env,
        check=False,
    )
