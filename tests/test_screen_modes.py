from __future__ import annotations

import json
import os

import pytest

from autovid.alignment import align_sections
from autovid.pipeline import run_sync_stage, run_transcription_stage
from autovid.planner import create_edit_plan
from autovid.project import discover_project
from autovid.screen import build_screen_report
from autovid.script_spec import parse_script
from tests.helpers import build_stub_plan_for_project, ffmpeg_available, generate_media_project


pytestmark = pytest.mark.skipif(not ffmpeg_available(), reason="ffmpeg is required for screen mode tests")


def _plan_for_mode(tmp_path, monkeypatch, screen_mode: str):
    placeholder_stub = tmp_path / "placeholder.json"
    placeholder_stub.write_text(json.dumps({"selections": []}), encoding="utf-8")
    generate_media_project(tmp_path, llm_stub_file=placeholder_stub, screen_mode=screen_mode)
    stub_path = build_stub_plan_for_project(tmp_path, sync_offset=0.0, screen_mode=screen_mode)
    monkeypatch.setenv("AUTOVID_LLM_STUB_FILE", str(stub_path))

    context = discover_project(tmp_path, video_only=False)
    parsed_script, sync_report = run_sync_stage(context, sync_offset=0.0, video_only=False)
    transcript_report = run_transcription_stage(context, sync_report)
    section_map = align_sections(parsed_script, transcript_report, context.config.section_match_threshold, context.config.max_candidates_per_section)
    screen_report = build_screen_report(parsed_script, section_map, context.screen_assets, context.config.screen)
    edit_plan = create_edit_plan(context, parsed_script, section_map, screen_report, sync_report, [])
    return parsed_script, screen_report, edit_plan


def test_explicit_screen_markers_apply_even_when_inference_is_off(tmp_path, monkeypatch):
    parsed_script, screen_report, edit_plan = _plan_for_mode(tmp_path, monkeypatch, "off")

    explicit_section_id = parsed_script.sections[0].section_id
    assert any(suggestion.source == "explicit_marker" for suggestion in screen_report.suggestions)
    assert any(clip.clip_kind == "screen" and clip.section_id == explicit_section_id for clip in edit_plan.timeline)


def test_inferred_screens_remain_suggestions_in_suggest_mode(tmp_path, monkeypatch):
    parsed_script, screen_report, edit_plan = _plan_for_mode(tmp_path, monkeypatch, "suggest")

    inferred_sections = {suggestion.section_id for suggestion in screen_report.suggestions if suggestion.source == "inferred"}
    explicit_section_id = parsed_script.sections[0].section_id
    second_section_id = parsed_script.sections[1].section_id

    assert second_section_id in inferred_sections
    assert any(clip.clip_kind == "screen" and clip.section_id == explicit_section_id for clip in edit_plan.timeline)
    assert not any(clip.clip_kind == "screen" and clip.section_id == second_section_id for clip in edit_plan.timeline)


def test_inferred_screens_apply_in_apply_mode(tmp_path, monkeypatch):
    parsed_script, screen_report, edit_plan = _plan_for_mode(tmp_path, monkeypatch, "apply")

    second_section_id = parsed_script.sections[1].section_id
    assert any(suggestion.section_id == second_section_id and suggestion.source == "inferred" for suggestion in screen_report.suggestions)
    assert any(clip.clip_kind == "screen" and clip.section_id == second_section_id for clip in edit_plan.timeline)
