from __future__ import annotations

from pathlib import Path

from autovid.alignment import align_sections
from autovid.models import ParsedScript, ScriptBeat, ScriptSection, TranscriptClip, TranscriptReport, TranscriptWord


def _parsed_script() -> ParsedScript:
    return ParsedScript(
        title="Title",
        source_path=Path("FINAL_SCRIPT.md"),
        sync_override_seconds=None,
        sections=[
            ScriptSection(
                section_id="section-1",
                heading="Hook",
                level=1,
                line_number=1,
                beats=[
                    ScriptBeat(
                        beat_id="beat-1",
                        heading="Beat",
                        level=2,
                        line_number=2,
                        spoken_lines=["this is the main point"],
                    )
                ],
            )
        ],
    )


def _transcript(words: list[str]) -> TranscriptReport:
    transcript_words = [
        TranscriptWord(word=word, start_seconds=index * 0.3, end_seconds=(index + 1) * 0.3, confidence=0.99)
        for index, word in enumerate(words)
    ]
    return TranscriptReport(
        provider="stub",
        model="stub",
        clips=[
            TranscriptClip(
                clip_id="clip-1",
                source_path=Path("clip.mp4"),
                audio_path=Path("clip.mp3"),
                text=" ".join(words),
                duration_seconds=len(words) * 0.3,
                words=transcript_words,
            )
        ],
    )


def test_alignment_handles_paraphrase_and_pickups():
    report = align_sections(
        _parsed_script(),
        _transcript(["um", "this", "really", "is", "the", "main", "point", "today"]),
        threshold=0.4,
        max_candidates=3,
    )

    assert report.entries[0].candidates
    assert report.entries[0].candidates[0].clip_id == "clip-1"


def test_alignment_reports_no_valid_match():
    report = align_sections(
        _parsed_script(),
        _transcript(["completely", "different", "words", "entirely"]),
        threshold=0.8,
        max_candidates=3,
    )

    assert not report.entries[0].candidates
    assert report.entries[0].warnings
