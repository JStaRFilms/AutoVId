from __future__ import annotations

from pathlib import Path

import pytest

from autovid.project import discover_project
from autovid.script_spec import parse_script
from autovid.sync import sync_project
from tests.helpers import make_dummy_project


@pytest.mark.parametrize(
    ("cli_offset", "script_line", "video_only", "expected_method", "expected_offset"),
    [
        (None, "", False, "auto", 1.25),
        (2.5, "", False, "cli_override", 2.5),
        (None, "[SYNC: -1.0]", False, "script_override", -1.0),
        (None, "", True, "video_only", 0.0),
    ],
)
def test_sync_mode_selection(monkeypatch, tmp_path, cli_offset, script_line, video_only, expected_method, expected_offset):
    script_text = f"""# Title

{script_line}

# [HOOK]
## Beat One
> hello there
"""
    make_dummy_project(tmp_path, script_text=script_text)
    context = discover_project(tmp_path, video_only=video_only)
    parsed_script = parse_script(context.script_path)

    def fake_choose_audio(video_asset, audio_assets):
        return audio_assets[0], 1.25, 0.9

    def fake_create_synced_video(video_path, audio_path, offset_seconds, output_path):
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text("synced", encoding="utf-8")

    def fake_create_transcription_audio(input_video, output_audio):
        output_audio.parent.mkdir(parents=True, exist_ok=True)
        output_audio.write_text("audio", encoding="utf-8")

    monkeypatch.setattr("autovid.sync._choose_audio", fake_choose_audio)
    monkeypatch.setattr("autovid.sync._create_synced_video", fake_create_synced_video)
    monkeypatch.setattr("autovid.sync._create_transcription_audio", fake_create_transcription_audio)

    report = sync_project(context, parsed_script, sync_offset=cli_offset, video_only=video_only)

    entry = report.entries[0]
    assert entry.method == expected_method
    assert entry.offset_seconds == pytest.approx(expected_offset)
    if video_only:
        assert entry.audio_path is None
        assert entry.synced_video_path == Path(context.a_roll_assets[0].path)
