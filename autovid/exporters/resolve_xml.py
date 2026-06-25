from __future__ import annotations

from pathlib import Path
from xml.dom import minidom
from xml.etree.ElementTree import Element, SubElement, tostring


def _file_url(path: str) -> str:
    return Path(path).resolve().as_uri()


def _frames(seconds: float, fps: float) -> int:
    return int(round(seconds * fps))


def export_resolve_xml(edit_plan: dict, output_path: Path, *, project_name: str, fps: float) -> Path:
    root = Element("xmeml", version="4")
    sequence = SubElement(root, "sequence")
    SubElement(sequence, "name").text = project_name

    total_duration = 0.0
    for clip in edit_plan["timeline"]:
        total_duration = max(total_duration, float(clip["timeline_start_seconds"]) + float(clip["duration_seconds"]))
    SubElement(sequence, "duration").text = str(_frames(total_duration, fps))

    rate = SubElement(sequence, "rate")
    SubElement(rate, "timebase").text = str(int(fps))
    SubElement(rate, "ntsc").text = "FALSE"

    media = SubElement(sequence, "media")
    video = SubElement(media, "video")
    video_track = SubElement(video, "track")

    audio = SubElement(media, "audio")
    audio_track = SubElement(audio, "track")
    SubElement(audio_track, "name").text = "Dialog"

    for index, clip in enumerate(edit_plan["timeline"], start=1):
        clip_item = SubElement(video_track, "clipitem", id=f"video-{index}")
        SubElement(clip_item, "name").text = clip["clip_id"]
        SubElement(clip_item, "start").text = str(_frames(float(clip["timeline_start_seconds"]), fps))
        SubElement(clip_item, "end").text = str(
            _frames(float(clip["timeline_start_seconds"]) + float(clip["duration_seconds"]), fps)
        )
        SubElement(clip_item, "in").text = str(_frames(float(clip["video_source"]["start_seconds"]), fps))
        SubElement(clip_item, "out").text = str(
            _frames(float(clip["video_source"]["start_seconds"]) + float(clip["duration_seconds"]), fps)
        )
        file_ref = SubElement(clip_item, "file", id=f"file-video-{index}")
        SubElement(file_ref, "name").text = Path(clip["video_source"]["path"]).name
        SubElement(file_ref, "pathurl").text = _file_url(clip["video_source"]["path"])

        if clip["audio_source"] is None:
            continue

        audio_item = SubElement(audio_track, "clipitem", id=f"audio-{index}")
        SubElement(audio_item, "name").text = clip["clip_id"]
        SubElement(audio_item, "start").text = str(_frames(float(clip["timeline_start_seconds"]), fps))
        SubElement(audio_item, "end").text = str(
            _frames(float(clip["timeline_start_seconds"]) + float(clip["duration_seconds"]), fps)
        )
        SubElement(audio_item, "in").text = str(_frames(float(clip["audio_source"]["start_seconds"]), fps))
        SubElement(audio_item, "out").text = str(
            _frames(float(clip["audio_source"]["start_seconds"]) + float(clip["duration_seconds"]), fps)
        )
        audio_ref = SubElement(audio_item, "file", id=f"file-audio-{index}")
        SubElement(audio_ref, "name").text = Path(clip["audio_source"]["path"]).name
        SubElement(audio_ref, "pathurl").text = _file_url(clip["audio_source"]["path"])

    xml_output = minidom.parseString(tostring(root, encoding="utf-8")).toprettyxml(indent="  ")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(xml_output, encoding="utf-8")
    return output_path
