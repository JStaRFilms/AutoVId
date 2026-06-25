from __future__ import annotations

import string

from autovid.models import TranscriptReport, VoiceCommandHit


COMMAND_PATTERNS: dict[str, tuple[str, ...]] = {
    "remove_that": ("remove that", "cut that", "delete that"),
    "show_screen": ("show screen", "switch to screen", "go to screen"),
    "back_to_me": ("back to me", "back to camera", "switch back"),
    "cut": ("cut", "next"),
}


def _normalize_token(token: str) -> str:
    return token.strip(string.punctuation).lower()


def detect_voice_commands(transcript_report: TranscriptReport) -> list[VoiceCommandHit]:
    hits: list[VoiceCommandHit] = []

    for clip in transcript_report.clips:
        normalized_words = [_normalize_token(word.word) for word in clip.words]
        for command, phrases in COMMAND_PATTERNS.items():
            for phrase in phrases:
                phrase_tokens = [_normalize_token(item) for item in phrase.split()]
                size = len(phrase_tokens)
                for index in range(0, len(normalized_words) - size + 1):
                    if normalized_words[index : index + size] != phrase_tokens:
                        continue
                    start_word = clip.words[index]
                    end_word = clip.words[index + size - 1]
                    hits.append(
                        VoiceCommandHit(
                            clip_id=clip.clip_id,
                            command=command,
                            start_seconds=start_word.start_seconds,
                            end_seconds=end_word.end_seconds,
                            transcript_text=" ".join(word.word for word in clip.words[index : index + size]),
                            confidence=min(word.confidence for word in clip.words[index : index + size]),
                        )
                    )
    return hits
