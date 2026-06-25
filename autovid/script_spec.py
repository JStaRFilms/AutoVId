from __future__ import annotations

import re
from pathlib import Path

from autovid.errors import AutoVidError
from autovid.models import ParsedScript, ScreenMarker, ScriptBeat, ScriptSection, ScriptTag
from autovid.timecode import parse_duration_literal, parse_seconds_literal


HEADING_RE = re.compile(r"^(#{1,6})\s+(.*)$")
TAG_RE = re.compile(r"^\[(?P<name>[^:\]]+):\s*(?P<body>.+)\]$")
BRACKET_SECTION_RE = re.compile(r"^\[(?P<label>[^:\]]+)(?::\s*(?P<timing>[^\]]+))?\]$")


def _slugify(value: str) -> str:
    cleaned = "".join(char.lower() if char.isalnum() else "-" for char in value)
    return "-".join(part for part in cleaned.split("-") if part)


def _make_tag(raw_line: str, line_number: int) -> ScriptTag:
    match = TAG_RE.match(raw_line)
    if not match:
        if raw_line.upper().startswith("[SYNC"):
            raise AutoVidError("script", "Malformed SYNC tag", {"line": line_number, "raw": raw_line})
        if raw_line.upper().startswith("[SCREEN"):
            raise AutoVidError("script", "Malformed SCREEN tag", {"line": line_number, "raw": raw_line})
        return ScriptTag(name="NOTE", raw=raw_line, value=raw_line.strip("[]"), line_number=line_number, runtime=False)

    name = match.group("name").strip().upper()
    body = match.group("body").strip()
    runtime = name in {"SYNC", "SCREEN"}
    payload: dict[str, object] = {}

    if name == "SYNC":
        payload["seconds"] = parse_seconds_literal(body, stage="script")
    elif name == "SCREEN":
        parts = [part.strip() for part in body.split("|") if part.strip()]
        if not parts:
            raise AutoVidError("script", "SCREEN tag requires an asset hint", {"line": line_number, "raw": raw_line})
        payload["hint"] = parts[0]
        for part in parts[1:]:
            if "=" in part:
                key, value = [item.strip() for item in part.split("=", 1)]
                lowered_key = key.lower()
                if lowered_key == "duration":
                    payload["duration_seconds"] = parse_duration_literal(value, stage="script")
                elif lowered_key == "note":
                    payload["note"] = value
                else:
                    payload[lowered_key] = value
            else:
                payload.setdefault("note", part)

    return ScriptTag(name=name, raw=raw_line, value=body, line_number=line_number, runtime=runtime, payload=payload)


def _ensure_beat(section: ScriptSection, current_beat: ScriptBeat | None) -> ScriptBeat:
    if current_beat is not None:
        return current_beat
    beat = ScriptBeat(
        beat_id=f"{section.section_id}-beat-{len(section.beats) + 1}",
        heading="Narration",
        level=section.level + 1,
        line_number=section.line_number,
    )
    section.beats.append(beat)
    return beat


def _parse_section_heading(raw_heading: str) -> tuple[str, str | None, str | None]:
    heading = raw_heading.strip()
    bracket_match = BRACKET_SECTION_RE.match(heading)
    if bracket_match:
        label = bracket_match.group("label").strip()
        timing = bracket_match.group("timing")
        return label, label, timing.strip() if timing else None
    return heading, None, None


def parse_script(path: str | Path) -> ParsedScript:
    script_path = Path(path).resolve()
    lines = script_path.read_text(encoding="utf-8").splitlines()

    title = script_path.stem
    preamble_headings: list[str] = []
    tags: list[ScriptTag] = []
    sections: list[ScriptSection] = []
    warnings: list[str] = []

    current_section: ScriptSection | None = None
    current_beat: ScriptBeat | None = None
    sync_override_seconds: float | None = None

    for line_number, raw_line in enumerate(lines, start=1):
        stripped = raw_line.strip()
        if not stripped or stripped == "---":
            continue

        heading_match = HEADING_RE.match(raw_line)
        if heading_match:
            level = len(heading_match.group(1))
            heading_text = heading_match.group(2).strip()

            if current_section is None and not heading_text.startswith("["):
                title = heading_text
                preamble_headings.append(heading_text)
                continue

            if level == 1:
                display_heading, label, timing_hint = _parse_section_heading(heading_text)
                current_section = ScriptSection(
                    section_id=f"section-{len(sections) + 1}-{_slugify(display_heading)}",
                    heading=display_heading,
                    level=level,
                    line_number=line_number,
                    label=label,
                    timing_hint=timing_hint,
                )
                sections.append(current_section)
                current_beat = None
                continue

            if current_section is None:
                warnings.append(f"Ignoring heading outside a section at line {line_number}: {heading_text}")
                continue

            current_beat = ScriptBeat(
                beat_id=f"{current_section.section_id}-beat-{len(current_section.beats) + 1}",
                heading=heading_text,
                level=level,
                line_number=line_number,
            )
            current_section.beats.append(current_beat)
            continue

        if stripped.startswith("[") and stripped.endswith("]"):
            tag = _make_tag(stripped, line_number)
            tags.append(tag)
            if tag.name == "SYNC":
                if sync_override_seconds is not None:
                    warnings.append(f"Multiple SYNC tags found. Using the latest value from line {line_number}.")
                sync_override_seconds = float(tag.payload["seconds"])
                continue
            if tag.name == "SCREEN":
                if current_section is None:
                    raise AutoVidError("script", "SCREEN tag must appear inside a section", {"line": line_number})
                marker = ScreenMarker(
                    marker_id=f"screen-marker-{len(current_section.screen_markers) + 1}-{current_section.section_id}",
                    section_id=current_section.section_id,
                    beat_id=current_beat.beat_id if current_beat else None,
                    hint=str(tag.payload["hint"]),
                    duration_seconds=float(tag.payload["duration_seconds"]) if "duration_seconds" in tag.payload else None,
                    note=str(tag.payload["note"]) if "note" in tag.payload else None,
                    line_number=line_number,
                )
                current_section.screen_markers.append(marker)
            if current_section is not None:
                if current_beat is not None:
                    current_beat.tags.append(tag)
                else:
                    current_section.tags.append(tag)
            continue

        if stripped.startswith(">"):
            if current_section is None:
                raise AutoVidError("script", "Spoken content found before any section heading", {"line": line_number})
            beat = _ensure_beat(current_section, current_beat)
            beat.spoken_lines.append(stripped[1:].strip())
            current_beat = beat
            continue

    if not sections:
        raise AutoVidError("script", "No sections found in script", {"path": str(script_path)})

    for section in sections:
        spoken_line_count = sum(len(beat.spoken_lines) for beat in section.beats)
        if spoken_line_count == 0:
            raise AutoVidError(
                "script",
                "Section has no spoken narration blockquotes",
                {"section_id": section.section_id, "heading": section.heading},
            )

    return ParsedScript(
        title=title,
        source_path=script_path,
        sync_override_seconds=sync_override_seconds,
        preamble_headings=preamble_headings,
        sections=sections,
        tags=tags,
        warnings=warnings,
    )


def section_spoken_text(section: ScriptSection) -> str:
    lines: list[str] = []
    for beat in section.beats:
        lines.extend(beat.spoken_lines)
    return " ".join(line.strip() for line in lines if line.strip())
