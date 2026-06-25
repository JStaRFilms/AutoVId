from __future__ import annotations

import json
from pathlib import Path

from autovid.errors import AutoVidError
from autovid.models import AppConfig, LLMConfig, MediaAsset, OutputConfig, ProjectContext, ScreenConfig, TranscriptionConfig


VIDEO_EXTENSIONS = {".mp4", ".mov", ".mkv", ".avi", ".webm"}
AUDIO_EXTENSIONS = {".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg"}
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}


def slugify(value: str) -> str:
    cleaned = "".join(char.lower() if char.isalnum() else "-" for char in value)
    return "-".join(part for part in cleaned.split("-") if part)


def _merge_config(config_data: dict) -> AppConfig:
    llm_data = config_data.get("llm", {})
    transcription_data = config_data.get("transcription", {})
    output_data = config_data.get("output", {})
    screen_data = config_data.get("screen", {})

    return AppConfig(
        llm=LLMConfig(
            provider=str(llm_data.get("provider", "groq")),
            model=str(llm_data.get("model", "llama-3.3-70b-versatile")),
            temperature=float(llm_data.get("temperature", 0.2)),
            timeout_seconds=int(llm_data.get("timeout_seconds", 90)),
            stub_file=llm_data.get("stub_file"),
        ),
        transcription=TranscriptionConfig(
            provider=str(transcription_data.get("provider", "groq")),
            model=str(transcription_data.get("model", "whisper-large-v3-turbo")),
            language=str(transcription_data.get("language", "en")),
            prefer_cache=bool(transcription_data.get("prefer_cache", True)),
            stub_dir=transcription_data.get("stub_dir"),
        ),
        screen=ScreenConfig(
            mode=str(screen_data.get("mode", config_data.get("screen_mode", "suggest"))),
            default_duration_seconds=float(screen_data.get("default_duration_seconds", 3.5)),
            min_match_score=float(screen_data.get("min_match_score", 0.25)),
        ),
        output=OutputConfig(
            artifacts_dir=str(output_data.get("artifacts_dir", "output/autovid")),
            resolution=str(output_data.get("resolution", "1920x1080")),
            fps=float(output_data.get("fps", 30.0)),
            codec=str(output_data.get("codec", "libx264")),
            crf=int(output_data.get("crf", 23)),
            preset=str(output_data.get("preset", "medium")),
            audio_codec=str(output_data.get("audio_codec", "aac")),
            audio_bitrate=str(output_data.get("audio_bitrate", "192k")),
        ),
        section_match_threshold=float(config_data.get("section_match_threshold", 0.55)),
        max_candidates_per_section=int(config_data.get("max_candidates_per_section", 3)),
    )


def _make_media_assets(directory: Path, kind: str, allowed_extensions: set[str]) -> list[MediaAsset]:
    assets: list[MediaAsset] = []
    for index, path in enumerate(sorted(directory.iterdir())):
        if not path.is_file() or path.suffix.lower() not in allowed_extensions:
            continue
        assets.append(
            MediaAsset(
                asset_id=f"{kind}-{index + 1}-{slugify(path.stem)}",
                kind=kind,  # type: ignore[arg-type]
                path=path,
                stem=path.stem,
                extension=path.suffix.lower(),
            )
        )
    return assets


def discover_project(project_path: str | Path, *, video_only: bool = False) -> ProjectContext:
    root = Path(project_path).resolve()
    config_path = root / "autovid.config.json"
    notes_dir = root / "00_Notes"
    a_roll_dir = root / "01_Footage" / "A-Roll"
    audio_dir = root / "01_Footage" / "Audio"
    screen_dir = root / "01_Footage" / "Screen"

    for path, label in [
        (root, "project"),
        (config_path, "config"),
        (notes_dir, "notes directory"),
        (a_roll_dir, "A-roll directory"),
        (audio_dir, "audio directory"),
        (screen_dir, "screen directory"),
    ]:
        if not path.exists():
            raise AutoVidError("discover", f"Missing {label}", {"path": str(path)})

    script_path = notes_dir / "FINAL_SCRIPT.md"
    if not script_path.exists():
        fallback_script = notes_dir / "Script.md"
        if fallback_script.exists():
            script_path = fallback_script
        else:
            raise AutoVidError("discover", "Missing script file", {"expected": str(script_path)})

    config_data = json.loads(config_path.read_text(encoding="utf-8"))
    config = _merge_config(config_data)
    artifacts_dir = (root / config.output.artifacts_dir).resolve()

    a_roll_assets = _make_media_assets(a_roll_dir, "a_roll", VIDEO_EXTENSIONS)
    audio_assets = _make_media_assets(audio_dir, "audio", AUDIO_EXTENSIONS)
    screen_assets = _make_media_assets(screen_dir, "screen", VIDEO_EXTENSIONS | IMAGE_EXTENSIONS)

    if not a_roll_assets:
        raise AutoVidError("discover", "No A-roll footage found", {"path": str(a_roll_dir)})
    if not video_only and not audio_assets:
        raise AutoVidError(
            "discover",
            "No external audio found. Re-run with --video-only to use onboard audio.",
            {"path": str(audio_dir)},
        )

    warnings: list[str] = []
    if not screen_assets:
        warnings.append("No screen assets found. Screen insert requests will be reported as unresolved.")

    artifacts_dir.mkdir(parents=True, exist_ok=True)

    return ProjectContext(
        root=root,
        notes_dir=notes_dir,
        a_roll_dir=a_roll_dir,
        audio_dir=audio_dir,
        screen_dir=screen_dir,
        config_path=config_path,
        script_path=script_path,
        artifacts_dir=artifacts_dir,
        config=config,
        a_roll_assets=a_roll_assets,
        audio_assets=audio_assets,
        screen_assets=screen_assets,
        warnings=warnings,
    )
