from __future__ import annotations

import string
from difflib import SequenceMatcher

try:
    from rapidfuzz import fuzz
except ImportError:  # pragma: no cover - exercised in environments without rapidfuzz
    class _FallbackFuzz:
        @staticmethod
        def _ratio(left: str, right: str) -> float:
            return SequenceMatcher(None, left, right).ratio() * 100.0

        @classmethod
        def token_set_ratio(cls, left: str, right: str) -> float:
            left_tokens = " ".join(sorted(set(left.split())))
            right_tokens = " ".join(sorted(set(right.split())))
            return cls._ratio(left_tokens, right_tokens)

        @classmethod
        def partial_ratio(cls, left: str, right: str) -> float:
            return cls._ratio(left, right)

        @classmethod
        def ratio(cls, left: str, right: str) -> float:
            return cls._ratio(left, right)

    fuzz = _FallbackFuzz()

from autovid.models import CandidateSpan, ParsedScript, SectionMapEntry, SectionMapReport, TranscriptClip, TranscriptReport
from autovid.script_spec import section_spoken_text


FILLER_TOKENS = {"uh", "um", "like", "you", "know", "actually"}


def _normalize_token(token: str) -> str:
    return token.strip(string.punctuation).lower()


def _tokenize(text: str) -> list[str]:
    return [token for token in (_normalize_token(item) for item in text.split()) if token and token not in FILLER_TOKENS]


def _clip_excerpt(words: list[str], start_index: int, end_index: int) -> str:
    return " ".join(words[start_index:end_index]).strip()


def _score_match(script_text: str, candidate_text: str) -> tuple[float, list[str]]:
    script_tokens = _tokenize(script_text)
    candidate_tokens = _tokenize(candidate_text)
    if not script_tokens or not candidate_tokens:
        return 0.0, []
    token_overlap = sorted(set(script_tokens) & set(candidate_tokens))
    coverage = len(token_overlap) / max(1, len(set(script_tokens)))
    score = (
        (fuzz.token_set_ratio(script_text, candidate_text) / 100.0) * 0.45
        + (fuzz.partial_ratio(script_text, candidate_text) / 100.0) * 0.35
        + (fuzz.ratio(" ".join(script_tokens), " ".join(candidate_tokens)) / 100.0) * 0.2
    )
    return min(1.0, (score * 0.8) + (coverage * 0.2)), token_overlap


def _section_candidates_for_clip(section_id: str, spoken_text: str, clip: TranscriptClip, max_candidates: int) -> list[CandidateSpan]:
    clip_words = [word.word for word in clip.words]
    target_tokens = _tokenize(spoken_text)
    if not clip_words or not target_tokens:
        return []

    min_window = max(4, int(len(target_tokens) * 0.55))
    max_window = min(len(clip_words), int(len(target_tokens) * 1.5) + 3)
    window_step = max(1, len(target_tokens) // 10)

    results: list[CandidateSpan] = []
    for start_index in range(0, max(1, len(clip_words) - min_window + 1)):
        for window_size in range(min_window, max_window + 1, window_step):
            end_index = start_index + window_size
            if end_index > len(clip_words):
                break
            excerpt = _clip_excerpt(clip_words, start_index, end_index)
            score, matched_terms = _score_match(spoken_text, excerpt)
            results.append(
                CandidateSpan(
                    candidate_id=f"{section_id}:{clip.clip_id}:{start_index}:{end_index}",
                    clip_id=clip.clip_id,
                    start_seconds=clip.words[start_index].start_seconds,
                    end_seconds=clip.words[end_index - 1].end_seconds,
                    score=score,
                    text_excerpt=excerpt,
                    matched_terms=matched_terms,
                )
            )

    results.sort(key=lambda item: item.score, reverse=True)
    deduped: list[CandidateSpan] = []
    seen_keys: set[tuple[str, int]] = set()
    for item in results:
        dedupe_key = (item.clip_id, int(item.start_seconds * 2))
        if dedupe_key in seen_keys:
            continue
        seen_keys.add(dedupe_key)
        deduped.append(item)
        if len(deduped) >= max_candidates:
            break
    return deduped


def align_sections(parsed_script: ParsedScript, transcript_report: TranscriptReport, threshold: float, max_candidates: int) -> SectionMapReport:
    entries: list[SectionMapEntry] = []
    warnings: list[str] = list(transcript_report.warnings)

    for section in parsed_script.sections:
        spoken_text = section_spoken_text(section)
        candidates: list[CandidateSpan] = []
        for clip in transcript_report.clips:
            candidates.extend(_section_candidates_for_clip(section.section_id, spoken_text, clip, max_candidates))
        candidates.sort(key=lambda item: item.score, reverse=True)
        selected_candidates = [item for item in candidates if item.score >= threshold][:max_candidates]
        entry = SectionMapEntry(
            section_id=section.section_id,
            heading=section.heading,
            spoken_text=spoken_text,
            candidates=selected_candidates,
            warnings=[],
        )
        if not selected_candidates:
            entry.warnings.append("No candidate met the minimum similarity threshold.")
            warnings.append(f"No valid transcript match found for section {section.section_id}.")
        entries.append(entry)

    return SectionMapReport(entries=entries, warnings=warnings)
