from __future__ import annotations

import re


def translate_request(request: str) -> dict:
    text = request.strip()
    lowered = text.lower()

    if any(keyword in lowered for keyword in ["sync", "align audio"]):
        command = "sync"
    elif "transcrib" in lowered:
        command = "transcribe"
    elif any(keyword in lowered for keyword in ["edit plan", "plan", "timeline"]):
        command = "plan"
    elif "export" in lowered:
        command = "export"
    else:
        command = "run"

    export_format = "both"
    if "xml" in lowered and "mp4" not in lowered:
        export_format = "xml"
    elif "mp4" in lowered and "xml" not in lowered:
        export_format = "mp4"

    translation = {
        "command": command,
        "arguments": {
            "video_only": "video-only" in lowered or "onboard audio" in lowered,
            "export": export_format,
        },
    }

    sync_offset_match = re.search(r"sync offset\s+(-?\d+(?:\.\d+)?)", lowered)
    if sync_offset_match:
        translation["arguments"]["sync_offset"] = float(sync_offset_match.group(1))

    return translation
