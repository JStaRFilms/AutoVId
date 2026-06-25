#!/usr/bin/env python3
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tests.helpers import build_stub_plan_for_project, ffmpeg_available, generate_media_project, run_cli


def main() -> int:
    if not ffmpeg_available():
        print("ffmpeg/ffprobe are required for the smoke run.", file=sys.stderr)
        return 1

    with tempfile.TemporaryDirectory(prefix="autovid-smoke-") as temp_dir:
        project_dir = Path(temp_dir)
        placeholder_stub = project_dir / "placeholder.json"
        placeholder_stub.write_text(json.dumps({"selections": []}), encoding="utf-8")

        generate_media_project(project_dir, llm_stub_file=placeholder_stub, screen_mode="apply")
        stub_path = build_stub_plan_for_project(project_dir, sync_offset=0.0, screen_mode="apply")

        result = run_cli(
            ["run", "--project", str(project_dir), "--sync-offset", "0", "--export", "both", "--json"],
            env={"AUTOVID_LLM_STUB_FILE": str(stub_path)},
        )
        print(result.stdout)
        if result.stderr:
            print(result.stderr, file=sys.stderr)
        return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
