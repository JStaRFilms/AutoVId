"""Zero-cost talking-head video editor powered by local FFmpeg.

Features we can do for $0 today:
- Remove long silence gaps with FFmpeg's silencedetect.
- Keep a configurable padding around speech.
- Normalize/loudness-process audio locally.
- Apply a simple color grade locally.
- Optionally prepend a local teaser clip.

Notes:
- This intentionally does not call paid video APIs.
- "cut cut" bad-take removal needs word timestamps. Use --transcript-cuts with
  a JSON file if you have timestamps from a free transcription run.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path


class VideoEditError(RuntimeError):
    pass


@dataclass
class Interval:
    start: float
    end: float

    def clamp(self, lo: float, hi: float) -> "Interval":
        return Interval(max(lo, self.start), min(hi, self.end))


def require_ffmpeg() -> None:
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        raise VideoEditError("ffmpeg and ffprobe must be installed and on PATH.")


def run(cmd: list[str], *, capture: bool = False) -> subprocess.CompletedProcess[str]:
    proc = subprocess.run(cmd, text=True, stdout=subprocess.PIPE if capture else None, stderr=subprocess.PIPE if capture else None)
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip()[-2000:]
        raise VideoEditError(f"Command failed ({proc.returncode}): {' '.join(cmd)}\n{detail}")
    return proc


def duration_seconds(path: Path) -> float:
    proc = run([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(path)
    ], capture=True)
    return float((proc.stdout or "0").strip())


def detect_silences(path: Path, *, threshold_db: str = "-35dB", min_silence: float = 0.5) -> list[Interval]:
    proc = subprocess.run([
        "ffmpeg", "-hide_banner", "-i", str(path),
        "-af", f"silencedetect=noise={threshold_db}:d={min_silence}",
        "-f", "null", "-",
    ], text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    # FFmpeg returns 0 for this mode, but parse whatever it printed.
    text = (proc.stderr or "") + "\n" + (proc.stdout or "")
    starts = [float(x) for x in re.findall(r"silence_start: ([0-9.]+)", text)]
    ends = [float(x) for x in re.findall(r"silence_end: ([0-9.]+)", text)]
    silences: list[Interval] = []
    for i, start in enumerate(starts):
        end = ends[i] if i < len(ends) else duration_seconds(path)
        if end > start:
            silences.append(Interval(start, end))
    return silences


def speech_intervals(total: float, silences: list[Interval], *, padding: float = 0.12, min_clip: float = 0.25) -> list[Interval]:
    speech: list[Interval] = []
    cursor = 0.0
    for silence in sorted(silences, key=lambda x: x.start):
        if silence.start > cursor:
            keep = Interval(cursor - padding, silence.start + padding).clamp(0, total)
            if keep.end - keep.start >= min_clip:
                speech.append(keep)
        cursor = max(cursor, silence.end)
    if cursor < total:
        keep = Interval(cursor - padding, total).clamp(0, total)
        if keep.end - keep.start >= min_clip:
            speech.append(keep)
    return merge_intervals(speech)


def merge_intervals(intervals: list[Interval], gap: float = 0.08) -> list[Interval]:
    merged: list[Interval] = []
    for interval in sorted(intervals, key=lambda x: x.start):
        if not merged or interval.start > merged[-1].end + gap:
            merged.append(interval)
        else:
            merged[-1].end = max(merged[-1].end, interval.end)
    return merged


def load_cut_markers(path: Path) -> list[Interval]:
    """Load optional JSON bad-take markers: [{"start": 12.3, "end": 19.2}]."""
    data = json.loads(path.read_text(encoding="utf-8"))
    cuts = []
    for row in data:
        cuts.append(Interval(float(row["start"]), float(row["end"])))
    return cuts


def subtract_intervals(keeps: list[Interval], cuts: list[Interval]) -> list[Interval]:
    current = keeps
    for cut in cuts:
        next_intervals: list[Interval] = []
        for keep in current:
            if cut.end <= keep.start or cut.start >= keep.end:
                next_intervals.append(keep)
                continue
            if cut.start > keep.start:
                next_intervals.append(Interval(keep.start, min(cut.start, keep.end)))
            if cut.end < keep.end:
                next_intervals.append(Interval(max(cut.end, keep.start), keep.end))
        current = next_intervals
    return [i for i in current if i.end - i.start > 0.1]


def render_segments(input_path: Path, intervals: list[Interval], workdir: Path) -> list[Path]:
    segments: list[Path] = []
    for idx, interval in enumerate(intervals, 1):
        out = workdir / f"segment_{idx:04d}.mp4"
        run([
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-ss", f"{interval.start:.3f}", "-to", f"{interval.end:.3f}",
            "-i", str(input_path),
            "-vf", "eq=contrast=1.04:saturation=1.08:brightness=0.01",
            "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
            "-c:a", "aac", "-b:a", "160k",
            str(out),
        ])
        segments.append(out)
    return segments


def concat_segments(segments: list[Path], output_path: Path, teaser: Path | None = None) -> None:
    all_segments = ([teaser] if teaser else []) + segments
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f:
        concat_file = Path(f.name)
        for segment in all_segments:
            f.write(f"file '{segment.resolve().as_posix()}'\n")
    try:
        run([
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_file),
            "-c", "copy", str(output_path)
        ])
    finally:
        concat_file.unlink(missing_ok=True)


def edit_video(input_path: str | Path, output_path: str | Path, *, threshold_db: str = "-35dB", min_silence: float = 0.5, padding: float = 0.12, teaser: str | Path | None = None, transcript_cuts: str | Path | None = None) -> dict[str, object]:
    require_ffmpeg()
    input_path = Path(input_path)
    output_path = Path(output_path)
    if not input_path.exists():
        raise VideoEditError(f"Input video not found: {input_path}")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    total = duration_seconds(input_path)
    silences = detect_silences(input_path, threshold_db=threshold_db, min_silence=min_silence)
    keeps = speech_intervals(total, silences, padding=padding)
    cuts = load_cut_markers(Path(transcript_cuts)) if transcript_cuts else []
    if cuts:
        keeps = subtract_intervals(keeps, cuts)
    if not keeps:
        raise VideoEditError("No speech intervals detected; lower --threshold-db or --min-silence.")
    with tempfile.TemporaryDirectory(prefix="autovid_edit_") as tmp:
        tmpdir = Path(tmp)
        segments = render_segments(input_path, keeps, tmpdir)
        concat_segments(segments, output_path, Path(teaser) if teaser else None)
    kept = sum(i.end - i.start for i in keeps)
    return {
        "input": str(input_path),
        "output": str(output_path),
        "input_seconds": round(total, 2),
        "output_estimated_seconds": round(kept, 2),
        "removed_seconds": round(max(0, total - kept), 2),
        "silences_found": len(silences),
        "segments_rendered": len(keeps),
        "bad_take_cuts": len(cuts),
    }
