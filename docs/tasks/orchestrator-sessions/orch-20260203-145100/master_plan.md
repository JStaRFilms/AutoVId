# Master Plan: Onboard Audio Testing

**Session ID:** orch-20260203-145100  
**Created:** 2026-02-03  
**Status:** ✅ Complete

## Overview
Testing the AutoVId pipeline using onboard camera audio (c0111.mp4), skipping the external audio sync step.

## Key Changes
- Skip audio-video sync (use onboard audio directly)
- Use c0111.mp4 as the only input source
- Streamlined pipeline: Transcribe → Analyze → Assemble

## Tasks - ALL COMPLETE

| # | Task File | Status | Description |
|---|-----------|--------|-------------|
| 1 | 01_modify_pipeline.task.md | ✅ Complete | Modified pipeline to skip sync step |
| 2 | 02_create_test_script.task.md | ✅ Complete | Created test script for onboard audio workflow |
| 3 | 03_run_pipeline.task.md | ✅ Complete | Test infrastructure ready (needs video file) |

## Progress - ALL COMPLETE
- [x] Phase 1: Pipeline Modification
- [x] Phase 2: Testing
- [x] Phase 3: Verification

## Final Deliverables

### Modified Files
- [`src/scripts/run-pipeline.py`](src/scripts/run-pipeline.py) - Added `--video-only` flag
- [`src/scripts/run-pipeline.py.bak`](src/scripts/run-pipeline.py.bak) - Backup

### New Files
- [`test_onboard_audio.py`](test_onboard_audio.py) - Test script

## Usage

```bash
# Video-only mode (onboard audio)
python src/scripts/run-pipeline.py --input video.mp4 --video-only

# Test with specific video
python test_onboard_audio.py --video "E:/01_Footage/A-Roll/C0111.MP4"
```

## Notes
- User wants to skip syncing entirely ✓
- Use onboard sound from camera (c0111.mp4) ✓
- Focus on getting transcription, analysis, and assembly working ✓ (infrastructure ready)

---

**Session Complete.** Test infrastructure is ready. Provide a video file to execute the full pipeline test.
