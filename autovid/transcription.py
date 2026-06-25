from __future__ import annotations

import hashlib
import os
from pathlib import Path

import requests
from dotenv import load_dotenv

from autovid.errors import AutoVidError
from autovid.jsonio import read_json, write_json
from autovid.models import ProjectContext, SyncEntry, SyncReport, TranscriptClip, TranscriptReport, TranscriptWord


load_dotenv()


def _cache_key(entry: SyncEntry, provider: str, model: str) -> str:
    stat = entry.transcription_audio_path.stat()
    raw = f"{entry.clip_id}|{provider}|{model}|{stat.st_mtime_ns}|{stat.st_size}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def _stub_candidates(context: ProjectContext, entry: SyncEntry) -> list[Path]:
    candidates: list[Path] = []
    stub_dir = context.config.transcription.stub_dir
    if stub_dir:
        base_dir = (context.root / stub_dir).resolve()
        candidates.extend(
            [
                base_dir / f"{entry.clip_id}.json",
                base_dir / f"{entry.video_path.stem}.json",
                base_dir / f"{entry.transcription_audio_path.stem}.json",
            ]
        )
    candidates.extend(
        [
            entry.video_path.with_suffix(".transcript.json"),
            entry.transcription_audio_path.with_suffix(".json"),
        ]
    )
    return candidates


def _load_stub_transcript(context: ProjectContext, entry: SyncEntry) -> TranscriptClip:
    for candidate in _stub_candidates(context, entry):
        if candidate.exists():
            data = read_json(candidate)
            return TranscriptClip(
                clip_id=entry.clip_id,
                source_path=entry.synced_video_path,
                audio_path=entry.transcription_audio_path,
                text=str(data.get("text", "")),
                duration_seconds=float(data.get("duration", 0.0)),
                words=[
                    TranscriptWord(
                        word=str(item.get("word", "")),
                        start_seconds=float(item.get("start_seconds", item.get("start", 0.0))),
                        end_seconds=float(item.get("end_seconds", item.get("end", 0.0))),
                        confidence=float(item.get("confidence", item.get("probability", 1.0))),
                    )
                    for item in data.get("words", [])
                ],
            )
    raise AutoVidError("transcribe", "Stub transcription file not found", {"clip_id": entry.clip_id})


def _transcribe_with_groq(context: ProjectContext, entry: SyncEntry) -> TranscriptClip:
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise AutoVidError("transcribe", "GROQ_API_KEY is required for Groq transcription")

    with entry.transcription_audio_path.open("rb") as audio_handle:
        response = requests.post(
            "https://api.groq.com/openai/v1/audio/transcriptions",
            headers={"Authorization": f"Bearer {api_key}"},
            files={"file": (entry.transcription_audio_path.name, audio_handle, "audio/mpeg")},
            data={
                "model": context.config.transcription.model,
                "language": context.config.transcription.language,
                "response_format": "verbose_json",
                "timestamp_granularities[]": "word",
            },
            timeout=context.config.llm.timeout_seconds,
        )

    if response.status_code != 200:
        raise AutoVidError(
            "transcribe",
            "Groq transcription request failed",
            {"status_code": response.status_code, "body": response.text[:1000]},
        )

    data = response.json()
    return TranscriptClip(
        clip_id=entry.clip_id,
        source_path=entry.synced_video_path,
        audio_path=entry.transcription_audio_path,
        text=str(data.get("text", "")),
        duration_seconds=float(data.get("duration", 0.0)),
        words=[
            TranscriptWord(
                word=str(item.get("word", "")),
                start_seconds=float(item.get("start", 0.0)),
                end_seconds=float(item.get("end", 0.0)),
                confidence=float(item.get("probability", 1.0)),
            )
            for item in data.get("words", [])
        ],
    )


def _transcribe_entry(context: ProjectContext, entry: SyncEntry) -> TranscriptClip:
    provider = context.config.transcription.provider.lower()
    if provider == "stub":
        return _load_stub_transcript(context, entry)
    if provider == "groq":
        return _transcribe_with_groq(context, entry)
    raise AutoVidError("transcribe", "Unsupported transcription provider", {"provider": provider})


def transcribe_sync_report(context: ProjectContext, sync_report: SyncReport) -> TranscriptReport:
    cache_dir = context.artifacts_dir / "cache"
    cache_dir.mkdir(parents=True, exist_ok=True)

    clips: list[TranscriptClip] = []

    for entry in sync_report.entries:
        cache_path = cache_dir / f"transcript-{_cache_key(entry, context.config.transcription.provider, context.config.transcription.model)}.json"
        if context.config.transcription.prefer_cache and cache_path.exists():
            data = read_json(cache_path)
            clips.append(
                TranscriptClip(
                    clip_id=entry.clip_id,
                    source_path=Path(data["source_path"]),
                    audio_path=Path(data["audio_path"]),
                    text=str(data["text"]),
                    duration_seconds=float(data["duration_seconds"]),
                    words=[
                        TranscriptWord(
                            word=str(item["word"]),
                            start_seconds=float(item["start_seconds"]),
                            end_seconds=float(item["end_seconds"]),
                            confidence=float(item["confidence"]),
                        )
                        for item in data["words"]
                    ],
                )
            )
            continue

        clip = _transcribe_entry(context, entry)
        write_json(cache_path, clip)
        clips.append(clip)

    return TranscriptReport(
        provider=context.config.transcription.provider,
        model=context.config.transcription.model,
        clips=clips,
        warnings=list(sync_report.warnings),
    )
