from __future__ import annotations

import json
import xml.etree.ElementTree as ET

import pytest

from tests.helpers import build_stub_plan_for_project, ffmpeg_available, generate_media_project, run_cli


pytestmark = pytest.mark.skipif(not ffmpeg_available(), reason="ffmpeg is required for integration tests")


def test_run_generates_shared_mp4_and_xml_from_one_edit_plan(tmp_path):
    placeholder_stub = tmp_path / "placeholder.json"
    placeholder_stub.write_text(json.dumps({"selections": []}), encoding="utf-8")
    generate_media_project(tmp_path, llm_stub_file=placeholder_stub, screen_mode="apply")
    stub_path = build_stub_plan_for_project(tmp_path, sync_offset=0.0, screen_mode="apply")

    result = run_cli(
        ["run", "--project", str(tmp_path), "--sync-offset", "0", "--export", "both", "--json"],
        env={"AUTOVID_LLM_STUB_FILE": str(stub_path)},
    )

    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["success"] is True

    edit_plan_path = tmp_path / "output" / "autovid" / "edit_plan.json"
    xml_path = tmp_path / "output" / "autovid" / "resolve_timeline.xml"
    mp4_path = tmp_path / "output" / "autovid" / "final.mp4"

    assert edit_plan_path.exists()
    assert xml_path.exists()
    assert mp4_path.exists()
    assert mp4_path.stat().st_size > 0

    edit_plan = json.loads(edit_plan_path.read_text(encoding="utf-8"))
    expected_boundaries = [
        (
            clip["clip_id"],
            int(round(clip["timeline_start_seconds"] * edit_plan["metadata"]["fps"])),
            int(round((clip["timeline_start_seconds"] + clip["duration_seconds"]) * edit_plan["metadata"]["fps"])),
        )
        for clip in edit_plan["timeline"]
    ]

    tree = ET.parse(xml_path)
    xml_boundaries = [
        (
            item.findtext("name"),
            int(item.findtext("start")),
            int(item.findtext("end")),
        )
        for item in tree.findall(".//video/track/clipitem")
    ]

    assert xml_boundaries == expected_boundaries
