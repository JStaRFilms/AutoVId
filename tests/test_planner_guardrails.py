from __future__ import annotations

import pytest

from autovid.errors import AutoVidError
from autovid.models import CandidateSpan, ScreenInferenceReport, ScreenSuggestion, SectionMapEntry, SectionMapReport
from autovid.planner import _validate_proposal


def _section_map() -> SectionMapReport:
    return SectionMapReport(
        entries=[
            SectionMapEntry(
                section_id="section-1",
                heading="Hook",
                spoken_text="hello world",
                candidates=[
                    CandidateSpan(
                        candidate_id="candidate-1",
                        clip_id="clip-1",
                        start_seconds=0.0,
                        end_seconds=2.0,
                        score=0.9,
                        text_excerpt="hello world",
                    )
                ],
            )
        ]
    )


def test_planner_rejects_unknown_actions():
    with pytest.raises(AutoVidError):
        _validate_proposal(
            {
                "selections": [
                    {
                        "section_id": "section-1",
                        "candidate_id": "candidate-1",
                        "action": "drop",
                        "trim_start_seconds": 0.0,
                        "trim_end_seconds": 0.0,
                        "reason": "bad action",
                    }
                ]
            },
            _section_map(),
            ScreenInferenceReport(),
        )


def test_planner_rejects_invalid_trim_ranges():
    with pytest.raises(AutoVidError):
        _validate_proposal(
            {
                "selections": [
                    {
                        "section_id": "section-1",
                        "candidate_id": "candidate-1",
                        "action": "keep",
                        "trim_start_seconds": 1.5,
                        "trim_end_seconds": 0.6,
                        "reason": "too much trim",
                    }
                ]
            },
            _section_map(),
            ScreenInferenceReport(),
        )


def test_planner_rejects_unknown_screen_suggestions():
    screen_report = ScreenInferenceReport(
        suggestions=[
            ScreenSuggestion(
                suggestion_id="known-suggestion",
                section_id="section-1",
                source="inferred",
                reason="known",
                hint="dashboard",
                duration_seconds=1.0,
                confidence=0.8,
                asset_id="screen-1",
                asset_path=None,
                resolved=True,
            )
        ]
    )
    with pytest.raises(AutoVidError):
        _validate_proposal(
            {
                "selections": [
                    {
                        "section_id": "section-1",
                        "candidate_id": "candidate-1",
                        "action": "keep",
                        "trim_start_seconds": 0.0,
                        "trim_end_seconds": 0.0,
                        "reason": "bad screen",
                        "inferred_screen_suggestion_id": "missing-suggestion",
                    }
                ]
            },
            _section_map(),
            screen_report,
        )
