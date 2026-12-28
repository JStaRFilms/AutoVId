# Check a cut before Resolve import

Run the read-only picture check with Python 3.11+ and `ffprobe` on PATH:

```sh
python scripts/check_conform.py edit_plan.json resolve_timeline.xml final.mp4
```

The command prints one JSON object. Exit **0** means the checked fields agree, **1** means a mismatch (including missing source media), and **2** means the check could not finish, for example because an input was unreadable. Keep reports local: paths can appear in diagnostics. Nothing is rendered, repaired, uploaded or imported.

## Inputs

Use the rebuild's `metadata.fps` and `timeline` (each clip has `clip_id`, `timeline_start_seconds`, `duration_seconds` and `video_source` with `path` and `start_seconds`), or an agent's decision record:

```json
{
  "timelineFps": 24,
  "decisions": [
    {"id": "intro", "target": "V1", "source": "camera.mp4",
     "sourceSeconds": [1, 1.5], "timelineFrames": [0, 12]}
  ]
}
```

Use local MP4/MOV sources at the timeline rate, with paths absolute or relative to the plan. Supply one continuous V1 track starting at zero. Out points are exclusive. The rates 23.976, 29.97 and 59.94 denote the corresponding NTSC rates (nominal × 1000/1001). Seconds are decimal values; each absolute endpoint rounds to the nearest frame, ties to even. The matching Resolve interchange file must be FCP 7 `xmeml` as emitted by the rebuild, not FCPXML: one sequence, one video track, clip names equal to decision IDs and a full `file/pathurl` URI per clip.

## Reading a failure

Two 0.35-second cuts at 24 fps can round to eight frames each when rendered independently. The timeline ends at `round(0.70 × 24) = 17`, not 16. `source_frames` identifies the short source range; `mp4.frames` reports the decoded count. Adjust the cut on the frame grid and regenerate both exports. Changing only the XML duration hides the mismatch rather than fixing it.

The check compares source availability, declared frame count and average rate, plan continuity, XML rate, duration, clip order, file identities and all four cut points. It decodes MP4 video timestamps to check count, duration and cadence relative to the first frame. Tick fields use the MP4 video time base. A pass does **not** prove the correct pictures were used inside a flattened movie, audio sync, or a live Resolve round trip. Use only for constant-rate, normal-speed hard cuts, not stills, effects, transitions, nested sequences or mixed rates.

Run `python -m pytest -q tests/test_conform.py` with FFmpeg (including libx264), ffprobe and pytest. The tests generate silent test cards locally.
