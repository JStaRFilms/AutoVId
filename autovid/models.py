from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal


@dataclass
class LLMConfig:
    provider: str = "groq"
    model: str = "llama-3.3-70b-versatile"
    temperature: float = 0.2
    timeout_seconds: int = 90
    stub_file: str | None = None


@dataclass
class TranscriptionConfig:
    provider: str = "groq"
    model: str = "whisper-large-v3-turbo"
    language: str = "en"
    prefer_cache: bool = True
    stub_dir: str | None = None


@dataclass
class ScreenConfig:
    mode: Literal["suggest", "apply", "off"] = "suggest"
    default_duration_seconds: float = 3.5
    min_match_score: float = 0.25


@dataclass
class OutputConfig:
    artifacts_dir: str = "output/autovid"
    resolution: str = "1920x1080"
    fps: float = 30.0
    codec: str = "libx264"
    crf: int = 23
    preset: str = "medium"
    audio_codec: str = "aac"
    audio_bitrate: str = "192k"


@dataclass
class AppConfig:
    llm: LLMConfig = field(default_factory=LLMConfig)
    transcription: TranscriptionConfig = field(default_factory=TranscriptionConfig)
    screen: ScreenConfig = field(default_factory=ScreenConfig)
    output: OutputConfig = field(default_factory=OutputConfig)
    section_match_threshold: float = 0.55
    max_candidates_per_section: int = 3


@dataclass
class MediaAsset:
    asset_id: str
    kind: Literal["a_roll", "audio", "screen"]
    path: Path
    stem: str
    extension: str
    duration_seconds: float | None = None


@dataclass
class ProjectContext:
    root: Path
    notes_dir: Path
    a_roll_dir: Path
    audio_dir: Path
    screen_dir: Path
    config_path: Path
    script_path: Path
    artifacts_dir: Path
    config: AppConfig
    a_roll_assets: list[MediaAsset] = field(default_factory=list)
    audio_assets: list[MediaAsset] = field(default_factory=list)
    screen_assets: list[MediaAsset] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


@dataclass
class ScriptTag:
    name: str
    raw: str
    value: str
    line_number: int
    runtime: bool
    payload: dict[str, Any] = field(default_factory=dict)


@dataclass
class ScreenMarker:
    marker_id: str
    section_id: str
    beat_id: str | None
    hint: str
    duration_seconds: float | None
    note: str | None
    line_number: int


@dataclass
class ScriptBeat:
    beat_id: str
    heading: str
    level: int
    line_number: int
    spoken_lines: list[str] = field(default_factory=list)
    tags: list[ScriptTag] = field(default_factory=list)


@dataclass
class ScriptSection:
    section_id: str
    heading: str
    level: int
    line_number: int
    label: str | None = None
    timing_hint: str | None = None
    beats: list[ScriptBeat] = field(default_factory=list)
    tags: list[ScriptTag] = field(default_factory=list)
    screen_markers: list[ScreenMarker] = field(default_factory=list)


@dataclass
class ParsedScript:
    title: str
    source_path: Path
    sync_override_seconds: float | None
    preamble_headings: list[str] = field(default_factory=list)
    sections: list[ScriptSection] = field(default_factory=list)
    tags: list[ScriptTag] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


@dataclass
class SyncEntry:
    clip_id: str
    video_path: Path
    audio_path: Path | None
    synced_video_path: Path
    transcription_audio_path: Path
    offset_seconds: float
    confidence: float
    method: str
    video_only: bool
    warnings: list[str] = field(default_factory=list)


@dataclass
class SyncReport:
    entries: list[SyncEntry] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


@dataclass
class TranscriptWord:
    word: str
    start_seconds: float
    end_seconds: float
    confidence: float = 1.0


@dataclass
class TranscriptClip:
    clip_id: str
    source_path: Path
    audio_path: Path
    text: str
    duration_seconds: float
    words: list[TranscriptWord] = field(default_factory=list)


@dataclass
class TranscriptReport:
    provider: str
    model: str
    clips: list[TranscriptClip] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


@dataclass
class CandidateSpan:
    candidate_id: str
    clip_id: str
    start_seconds: float
    end_seconds: float
    score: float
    text_excerpt: str
    matched_terms: list[str] = field(default_factory=list)


@dataclass
class SectionMapEntry:
    section_id: str
    heading: str
    spoken_text: str
    candidates: list[CandidateSpan] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


@dataclass
class SectionMapReport:
    entries: list[SectionMapEntry] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


@dataclass
class VoiceCommandHit:
    clip_id: str
    command: str
    start_seconds: float
    end_seconds: float
    transcript_text: str
    confidence: float


@dataclass
class ScreenSuggestion:
    suggestion_id: str
    section_id: str
    source: Literal["explicit_marker", "voice_command", "inferred"]
    reason: str
    hint: str
    duration_seconds: float
    confidence: float
    asset_id: str | None = None
    asset_path: Path | None = None
    resolved: bool = False


@dataclass
class ScreenInferenceReport:
    suggestions: list[ScreenSuggestion] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


@dataclass
class EditSectionSelection:
    section_id: str
    candidate_id: str
    action: str
    trim_start_seconds: float
    trim_end_seconds: float
    reason: str
    inferred_screen_suggestion_id: str | None = None


@dataclass
class TimelineSource:
    path: Path
    start_seconds: float
    asset_id: str | None = None
    media_type: Literal["video", "image", "audio"] = "video"


@dataclass
class TimelineClip:
    clip_id: str
    section_id: str
    clip_kind: Literal["a_roll", "screen"]
    timeline_start_seconds: float
    duration_seconds: float
    note: str
    video_source: TimelineSource
    audio_source: TimelineSource | None


@dataclass
class EditPlan:
    selections: list[EditSectionSelection] = field(default_factory=list)
    timeline: list[TimelineClip] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class RunReport:
    command: str
    success: bool
    stage: str
    artifacts: dict[str, Path | str] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    error: dict[str, Any] | None = None
