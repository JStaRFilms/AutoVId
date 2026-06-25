from __future__ import annotations

import shutil
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np

from autovid.errors import AutoVidError
from autovid.models import MediaAsset, ParsedScript, ProjectContext, SyncEntry, SyncReport


def _run_command(command: list[str], stage: str) -> None:
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0:
        raise AutoVidError(stage, "External command failed", {"command": command, "stderr": result.stderr[-2000:]})


def probe_duration(path: Path) -> float | None:
    result = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        return None
    try:
        return float(result.stdout.strip())
    except ValueError:
        return None


def _extract_audio_to_wav(input_path: Path, output_path: Path) -> None:
    _run_command(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(input_path),
            "-vn",
            "-ac",
            "1",
            "-ar",
            "16000",
            "-c:a",
            "pcm_s16le",
            str(output_path),
        ],
        "sync",
    )


def _load_waveform(path: Path) -> tuple[np.ndarray, int]:
    with tempfile.TemporaryDirectory(prefix="autovid-sync-") as temp_dir:
        wav_path = Path(temp_dir) / f"{path.stem}.wav"
        _extract_audio_to_wav(path, wav_path)
        with wave.open(str(wav_path), "rb") as handle:
            sample_rate = handle.getframerate()
            frames = handle.readframes(handle.getnframes())
        waveform = np.frombuffer(frames, dtype=np.int16).astype(np.float32)
    return waveform, sample_rate


def _downsample(waveform: np.ndarray, factor: int) -> np.ndarray:
    if factor <= 1:
        return waveform
    trim = len(waveform) - (len(waveform) % factor)
    if trim <= 0:
        return waveform
    reshaped = waveform[:trim].reshape(-1, factor)
    return reshaped.mean(axis=1)


def _normalize_waveform(waveform: np.ndarray) -> np.ndarray:
    centered = waveform - float(np.mean(waveform))
    scale = float(np.std(centered))
    if scale == 0:
        return centered
    return centered / scale


def estimate_offset_seconds(video_waveform: np.ndarray, audio_waveform: np.ndarray, sample_rate: int) -> tuple[float, float]:
    factor = max(1, sample_rate // 80)
    video = _normalize_waveform(_downsample(video_waveform, factor))
    audio = _normalize_waveform(_downsample(audio_waveform, factor))

    if len(video) < 400 or len(audio) < 400:
        return 0.0, 0.0

    max_window = min(len(video), int(45 * sample_rate / factor))
    max_search = int(180 * sample_rate / factor)
    video_window = video[:max_window]
    audio_window = audio[: min(len(audio), max_window)]

    search_audio = audio[: min(len(audio), max_window + max_search)]
    search_video = video[: min(len(video), max_window + max_search)]

    positive_corr = np.correlate(search_audio, video_window, mode="valid")
    positive_index = int(np.argmax(np.abs(positive_corr)))
    positive_score = float(abs(positive_corr[positive_index])) / max(len(video_window), 1)
    positive_offset = positive_index * factor / sample_rate

    negative_corr = np.correlate(search_video, audio_window, mode="valid")
    negative_index = int(np.argmax(np.abs(negative_corr)))
    negative_score = float(abs(negative_corr[negative_index])) / max(len(audio_window), 1)
    negative_offset = -(negative_index * factor / sample_rate)

    if positive_score >= negative_score:
        return positive_offset, min(1.0, positive_score / 8.0)
    return negative_offset, min(1.0, negative_score / 8.0)


def _create_synced_video(video_path: Path, audio_path: Path, offset_seconds: float, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if offset_seconds >= 0:
        command = [
            "ffmpeg",
            "-y",
            "-i",
            str(video_path),
            "-ss",
            str(offset_seconds),
            "-i",
            str(audio_path),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-shortest",
            str(output_path),
        ]
    else:
        command = [
            "ffmpeg",
            "-y",
            "-i",
            str(video_path),
            "-itsoffset",
            str(abs(offset_seconds)),
            "-i",
            str(audio_path),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-shortest",
            str(output_path),
        ]
    _run_command(command, "sync")


def _create_transcription_audio(input_video: Path, output_audio: Path) -> None:
    output_audio.parent.mkdir(parents=True, exist_ok=True)
    _run_command(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(input_video),
            "-vn",
            "-ac",
            "1",
            "-ar",
            "16000",
            "-c:a",
            "mp3",
            "-b:a",
            "64k",
            str(output_audio),
        ],
        "sync",
    )


def _choose_audio(video_asset: MediaAsset, audio_assets: list[MediaAsset]) -> tuple[MediaAsset, float, float]:
    video_waveform, sample_rate = _load_waveform(video_asset.path)
    best_audio: MediaAsset | None = None
    best_offset = 0.0
    best_confidence = -1.0

    for audio_asset in audio_assets:
        audio_waveform, audio_sample_rate = _load_waveform(audio_asset.path)
        if audio_sample_rate != sample_rate:
            raise AutoVidError(
                "sync",
                "Mismatched sample rates while scoring audio sync",
                {"video": str(video_asset.path), "audio": str(audio_asset.path)},
            )
        offset, confidence = estimate_offset_seconds(video_waveform, audio_waveform, sample_rate)
        if confidence > best_confidence:
            best_audio = audio_asset
            best_offset = offset
            best_confidence = confidence

    if best_audio is None:
        raise AutoVidError("sync", "No matching audio candidate found", {"video": str(video_asset.path)})

    return best_audio, best_offset, best_confidence


def sync_project(
    context: ProjectContext,
    parsed_script: ParsedScript,
    *,
    sync_offset: float | None = None,
    video_only: bool = False,
) -> SyncReport:
    if shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None:
        raise AutoVidError("sync", "FFmpeg and ffprobe must be available on PATH")

    sync_entries: list[SyncEntry] = []
    warnings = list(context.warnings)
    synced_dir = context.artifacts_dir / "synced"
    transcription_dir = context.artifacts_dir / "transcription_audio"

    for video_asset in context.a_roll_assets:
        if video_only:
            synced_video_path = video_asset.path
            audio_path = None
            method = "video_only"
            confidence = 1.0
            offset_seconds = 0.0
        else:
            matched_audio, auto_offset, confidence = _choose_audio(video_asset, context.audio_assets)
            audio_path = matched_audio.path
            if sync_offset is not None:
                offset_seconds = sync_offset
                method = "cli_override"
            elif parsed_script.sync_override_seconds is not None:
                offset_seconds = parsed_script.sync_override_seconds
                method = "script_override"
            else:
                offset_seconds = auto_offset
                method = "auto"
            synced_video_path = synced_dir / f"{video_asset.asset_id}.mp4"
            _create_synced_video(video_asset.path, audio_path, offset_seconds, synced_video_path)

        transcription_audio_path = transcription_dir / f"{video_asset.asset_id}.mp3"
        _create_transcription_audio(synced_video_path, transcription_audio_path)

        sync_entries.append(
            SyncEntry(
                clip_id=video_asset.asset_id,
                video_path=video_asset.path,
                audio_path=audio_path,
                synced_video_path=synced_video_path,
                transcription_audio_path=transcription_audio_path,
                offset_seconds=offset_seconds,
                confidence=confidence,
                method=method,
                video_only=video_only,
                warnings=[],
            )
        )

    return SyncReport(entries=sync_entries, warnings=warnings)
