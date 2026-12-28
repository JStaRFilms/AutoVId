"""Read-only picture conform for a straight cut, Resolve xmeml and its MP4."""

import argparse
import json
import subprocess
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction
from pathlib import Path


@dataclass(frozen=True)
class Cut:
    name: str
    path: Path
    start: int
    end: int
    first: int
    last: int  # Exclusive source out point.


def number(value: object) -> Fraction:
    if type(value) not in (int, Decimal) or value < 0:
        raise ValueError(f"expected a nonnegative number, got {value!r}")
    return Fraction(value)


def load_cuts(path: Path) -> tuple[Fraction, list[Cut]]:
    plan = json.loads(path.read_text(encoding="utf-8"), parse_float=Decimal)
    if not isinstance(plan, dict) or ("decisions" in plan) == ("timeline" in plan):
        raise ValueError("expected either decisions or timeline")
    decisions = "decisions" in plan
    fps = number(plan["timelineFps"] if decisions else plan["metadata"]["fps"])
    # Plans store decimal fps, whereas xmeml uses a nominal rate plus an NTSC flag.
    for nominal in (24, 30, 60):
        ntsc = Fraction(nominal * 1000, 1001)
        if fps == round(ntsc, 3) or float(fps) == float(ntsc):
            fps = ntsc
            break
    rows = plan["decisions" if decisions else "timeline"]
    if not fps or not isinstance(rows, list) or not rows:
        raise ValueError("expected a positive fps and a nonempty cut list")

    cuts = []
    seen = set()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("expected a clip object")
        if decisions:
            if row["target"] != "V1":
                raise ValueError("only a single V1 cut is supported")
            name, source = row["id"], row["source"]
            if not isinstance(row["timelineFrames"], list) or not isinstance(row["sourceSeconds"], list):
                raise ValueError("expected timelineFrames and sourceSeconds arrays")
            start, end = row["timelineFrames"]
            if any(type(n) is not int or n < 0 for n in (start, end)):
                raise ValueError("timelineFrames must be two nonnegative integers")
            first, last = map(number, row["sourceSeconds"])
        else:
            video = row["video_source"]
            if not isinstance(video, dict) or video.get("media_type", "video") != "video":
                raise ValueError("only video sources are supported")
            name, source = row["clip_id"], video["path"]
            at, duration = number(row["timeline_start_seconds"]), number(row["duration_seconds"])
            start, end = round(at * fps), round((at + duration) * fps)
            first = number(video["start_seconds"])
            last = first + duration
        if not isinstance(name, str) or not name.strip() or name in seen:
            raise ValueError(f"missing or duplicate clip id: {name!r}")
        seen.add(name)
        if not isinstance(source, str) or not source.strip():
            raise ValueError(f"{name}: missing source path")
        if source.replace("\\", "/").startswith("//") or "://" in source:
            raise ValueError(f"{name}: expected a local file path")
        cuts.append(Cut(name, (path.parent / source).resolve(), start, end, round(first * fps), round(last * fps)))
    return fps, cuts


def probe(path: Path, entries: str) -> dict:
    # Do not follow playlists or let a plan turn a probe into a network request.
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-protocol_whitelist", "file", "-format_whitelist", "mov",
         "-select_streams", "v:0", "-show_entries", entries, "-of", "json", str(path.resolve())],
        capture_output=True, text=True,
    )
    if result.returncode or result.stderr:
        raise ValueError(f"cannot probe {path.name}: {result.stderr.strip()}")
    return json.loads(result.stdout)


def check(plan_path: Path, xml_path: Path, mp4_path: Path) -> dict:
    fps, cuts = load_cuts(plan_path)
    issues = []

    def compare(field: str, expected: object, actual: object) -> None:
        if expected != actual:
            issues.append({"field": field, "expected": expected, "actual": actual})

    cursor = 0
    sources = {}
    for cut in cuts:
        name, path = cut.name, cut.path
        compare(f"{name}.start", cursor, cut.start)
        if cut.end <= cut.start:
            issues.append({"field": f"{name}.duration", "error": "empty or reversed cut"})
        compare(f"{name}.source_frames", cut.end - cut.start, cut.last - cut.first)
        cursor = cut.end
        if not path.is_file():
            issues.append({"field": f"{name}.source", "error": "missing media", "file": path.name})
            continue
        if path not in sources:
            sources[path] = probe(path, "stream=avg_frame_rate,nb_frames")["streams"]
        streams = sources[path]
        if not streams:
            issues.append({"field": f"{name}.source", "error": "no video stream"})
            continue
        stream = streams[0]
        compare(f"{name}.source_fps", str(fps), str(Fraction(stream["avg_frame_rate"])))
        available = int(stream["nb_frames"])
        if cut.last > available:
            issues.append({"field": f"{name}.out", "available": available, "requested": cut.last})

    root = ET.parse(xml_path).getroot()
    if root.tag != "xmeml" or len(root.findall("sequence")) != 1:
        raise ValueError("expected one xmeml sequence")
    sequence = root.find("sequence")
    tracks = sequence.findall("media/video/track")
    if len(tracks) != 1 or tracks[0].find("transitionitem") is not None:
        raise ValueError("expected one straight-cut video track")
    compare("xml.track.enabled", "TRUE", tracks[0].findtext("enabled", "TRUE"))
    xml_rate = Fraction(int(sequence.findtext("rate/timebase")))
    ntsc = sequence.findtext("rate/ntsc", "FALSE")
    if ntsc not in ("TRUE", "FALSE"):
        raise ValueError("invalid XML ntsc flag")
    if ntsc == "TRUE":
        xml_rate *= Fraction(1000, 1001)
    compare("xml.fps", str(fps), str(xml_rate))
    compare("xml.frames", cursor, int(sequence.findtext("duration")))
    items = tracks[0].findall("clipitem")
    compare("xml.clips", len(cuts), len(items))
    for cut, item in zip(cuts, items):
        prefix = f"xml.{cut.name}"
        compare(f"{prefix}.enabled", "TRUE", item.findtext("enabled", "TRUE"))
        compare(f"{prefix}.name", cut.name, item.findtext("name"))
        compare(f"{prefix}.file", cut.path.as_uri(), item.findtext("file/pathurl"))
        for key, expected in (("start", cut.start), ("end", cut.end), ("in", cut.first), ("out", cut.last)):
            compare(f"{prefix}.{key}", expected, int(item.findtext(key)))

    movie = probe(mp4_path, "stream=time_base,duration_ts:frame=pts")
    if not movie["streams"]:
        raise ValueError("MP4 has no video stream")
    stream = movie["streams"][0]
    tick = Fraction(stream["time_base"])
    frames = movie["frames"]
    compare("mp4.frames", cursor, len(frames))
    compare("mp4.duration_ticks", round(cursor / fps / tick), int(stream["duration_ts"]))
    # Ignore a constant mux offset. Report the first wrong presentation timestamp.
    for index, frame in enumerate(frames):
        elapsed = frame["pts"] - frames[0]["pts"]
        expected = round(index / fps / tick)
        if elapsed != expected:
            compare(f"mp4.frame[{index}].ticks", expected, elapsed)
            break
    return {"ok": not issues, "fps": str(fps), "plan_frames": cursor, "decoded_frames": len(frames), "issues": issues}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("xml", type=Path)
    parser.add_argument("mp4", type=Path)
    args = parser.parse_args()
    try:
        report = check(args.plan, args.xml, args.mp4)
    except (OSError, ET.ParseError, ValueError, KeyError, TypeError, ArithmeticError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}))
        return 2
    print(json.dumps(report))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
