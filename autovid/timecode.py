from __future__ import annotations

import re

from autovid.errors import AutoVidError


def parse_seconds_literal(raw_value: str, *, stage: str = "script") -> float:
    value = raw_value.strip().lower()
    if not value:
        raise AutoVidError(stage, "Empty time literal", {"value": raw_value})

    seconds_match = re.fullmatch(r"(-?\d+(?:\.\d+)?)s?", value)
    if seconds_match:
        return float(seconds_match.group(1))

    sign = -1.0 if value.startswith("-") else 1.0
    if value.startswith(("+", "-")):
        value = value[1:]

    parts = value.split(":")
    if len(parts) not in {2, 3}:
        raise AutoVidError(stage, "Unsupported time literal", {"value": raw_value})

    try:
        numeric_parts = [float(part) for part in parts]
    except ValueError as error:
        raise AutoVidError(stage, "Invalid time literal", {"value": raw_value}) from error

    if len(numeric_parts) == 2:
        minutes, seconds = numeric_parts
        total = (minutes * 60.0) + seconds
    else:
        hours, minutes, seconds = numeric_parts
        total = (hours * 3600.0) + (minutes * 60.0) + seconds

    return sign * total


def parse_duration_literal(raw_value: str, *, stage: str = "script") -> float:
    seconds = parse_seconds_literal(raw_value, stage=stage)
    if seconds <= 0:
        raise AutoVidError(stage, "Duration must be greater than zero", {"value": raw_value})
    return seconds


def format_seconds(seconds: float) -> str:
    sign = "-" if seconds < 0 else ""
    value = abs(seconds)
    hours = int(value // 3600)
    minutes = int((value % 3600) // 60)
    remainder = value % 60
    if hours:
        return f"{sign}{hours:02d}:{minutes:02d}:{remainder:06.3f}"
    return f"{sign}{minutes:02d}:{remainder:06.3f}"
