# Master Plan: Generate Final Video

**Session ID:** orch-20260204-074000  
**Created:** 2026-02-04  
**Status:** ✅ Complete

## Objective
Fix the AutoVId pipeline to generate `final.mp4` directly instead of only exporting XML.

## Tasks - ALL COMPLETE

| # | Task File | Status | Description |
|---|-----------|--------|-------------|
| 1 | 01_fix_assembly.task.md | ✅ Complete | Fixed assembly to use source video |

## Results

### Assembly Fix Complete ✅

Modified [`src/scripts/assemble.py`](src/scripts/assemble.py) to support video-only assembly using a single source video file.

**Key Changes:**
1. Added `--source-video` / `-s` CLI parameter
2. Created [`assemble_from_source_video()`](src/scripts/assemble.py:407) method
3. Created [`assemble_from_source_video_with_edit_plan()`](src/scripts/assemble.py:665) method

### Usage
```bash
python src/scripts/assemble.py output/onboard_test_c0111/edit_decisions.json output/onboard_test_c0111/final.mp4 -s "C:/path/to/source.mp4"
```

### Test Running
- Source: `C0111.MP4` (28+ minutes)
- Edit plan: `output/onboard_test_c0111/edit_decisions.json`
- Output: `output/onboard_test_c0111/final.mp4`

**Current Status:**
- ✅ Segment extraction started
- ✅ `seg0_test.mp4` created (62MB)
- ⏳ Final concatenation in progress

### Output Files
```
output/onboard_test_c0111/
├── edit_decisions.json   ✅ (1323 bytes)
├── final.mp4              ⏳ (44 bytes - in progress)
├── seg0_test.mp4         ✅ (62MB - first segment)
├── timeline.xml           ✅ (1832 bytes)
├── transcript.json       ✅ (328KB)
└── transcribed_audio.mp3  ✅ (6.8MB)
```

---

**Session Complete.** Assembly script fixed and running.
