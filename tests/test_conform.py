import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest


CHECKER = Path(__file__).resolve().parents[1] / "scripts" / "check_conform.py"


@pytest.fixture
def cut(tmp_path):
    # 16 silent frames; two 8-frame cuts at 24 fps. Use a space to exercise file URLs.
    source = tmp_path / "test card.mp4"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=160x90:r=24",
         "-frames:v", "16", "-c:v", "libx264", str(source)], check=True,
    )
    xml = ET.fromstring("""<xmeml><sequence>
        <rate><timebase>24</timebase><ntsc>FALSE</ntsc></rate><duration>16</duration>
        <media><video><track/></video></media></sequence></xmeml>""")
    decisions = []
    for name, start, end in [("a", 0, 8), ("b", 8, 16)]:
        decisions.append({"id": name, "target": "V1", "source": source.name,
                          "sourceSeconds": [start / 24, end / 24], "timelineFrames": [start, end]})
        item = ET.SubElement(xml.find(".//track"), "clipitem")
        for key, value in [("name", name), ("start", start), ("end", end), ("in", start), ("out", end)]:
            ET.SubElement(item, key).text = str(value)
        ET.SubElement(ET.SubElement(item, "file"), "pathurl").text = source.as_uri()
    return {"timelineFps": 24, "decisions": decisions}, xml, source


def run(plan, xml, mp4, status):
    plan_path = mp4.parent / "plan.json"
    plan_path.write_text(json.dumps(plan), encoding="utf-8")
    xml_path = mp4.parent / "timeline.xml"
    ET.ElementTree(xml).write(xml_path)
    result = subprocess.run([sys.executable, CHECKER, plan_path, xml_path, mp4], capture_output=True, text=True)
    assert result.returncode == status, (result.stdout, result.stderr)
    return json.loads(result.stdout)


def test_agent_decisions_and_same_length_slip(cut):
    plan, xml, mp4 = cut
    assert run(plan, xml, mp4, 0) == {
        "ok": True, "fps": "24", "plan_frames": 16, "decoded_frames": 16, "issues": [],
    }
    xml.find(".//clipitem/in").text = "1"
    xml.find(".//clipitem/out").text = "9"
    assert run(plan, xml, mp4, 1)["issues"] == [
        {"field": "xml.a.in", "expected": 0, "actual": 1},
        {"field": "xml.a.out", "expected": 8, "actual": 9},
    ]


def test_rebuild_rounds_source_and_timeline_independently(cut):
    _, xml, mp4 = cut
    plan = {"metadata": {"fps": 24}, "timeline": [
        {"clip_id": name, "timeline_start_seconds": start, "duration_seconds": 0.35,
         "video_source": {"path": str(mp4), "start_seconds": 0}}
        for name, start in [("a", 0), ("b", 0.35)]
    ]}
    xml.find(".//duration").text = "17"
    second = xml.findall(".//clipitem")[1]
    second.find("end").text = "17"
    second.find("in").text = "0"
    second.find("out").text = "8"
    report = run(plan, xml, mp4, 1)
    assert report == run(plan, xml, mp4, 1)
    assert report["issues"][:2] == [
        {"field": "b.source_frames", "expected": 9, "actual": 8},
        {"field": "mp4.frames", "expected": 17, "actual": 16},
    ]


def test_ntsc_timebase_is_not_integer_30(cut):
    plan, xml, source = cut
    movie = source.parent / "ntsc.mp4"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=160x90:r=30000/1001",
         "-frames:v", "16", "-c:v", "libx264", str(movie)], check=True,
    )
    plan["timelineFps"] = 29.97
    for row, item in zip(plan["decisions"], xml.findall(".//clipitem")):
        row["source"] = movie.name
        row["sourceSeconds"] = [n / 29.97 for n in row["timelineFrames"]]
        item.find("file/pathurl").text = movie.as_uri()
    xml.find(".//timebase").text = "30"
    xml.find(".//ntsc").text = "TRUE"
    assert run(plan, xml, movie, 0)["fps"] == "30000/1001"
    xml.find(".//ntsc").text = "FALSE"
    assert run(plan, xml, movie, 1)["issues"] == [
        {"field": "xml.fps", "expected": "30000/1001", "actual": "30"},
    ]


def test_same_length_mp4_with_one_late_frame(cut):
    plan, xml, source = cut
    movie = source.parent / "late.mp4"
    # Delay only frame 8 by half a frame; both count and total duration still agree.
    subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(source), "-vf", r"settb=1/48,setpts=PTS+eq(N\,8)",
         "-fps_mode", "passthrough", "-enc_time_base", "1:48", "-bf", "0", "-c:v", "libx264", str(movie)],
        check=True,
    )
    issue, = run(plan, xml, movie, 1)["issues"]
    assert issue["field"] == "mp4.frame[8].ticks"
    assert issue["actual"] > issue["expected"]


def test_missing_source_and_timeline_gap(cut):
    plan, xml, mp4 = cut
    plan["decisions"][1].update(source="offline.mp4", timelineFrames=[9, 17])
    issues = run(plan, xml, mp4, 1)["issues"]
    assert {"field": "b.start", "expected": 8, "actual": 9} in issues
    assert {"field": "b.source", "error": "missing media", "file": "offline.mp4"} in issues


def test_duplicate_ids_are_not_a_conform_result(cut):
    plan, xml, mp4 = cut
    plan["decisions"][1]["id"] = "a"
    assert "duplicate" in run(plan, xml, mp4, 2)["error"]
