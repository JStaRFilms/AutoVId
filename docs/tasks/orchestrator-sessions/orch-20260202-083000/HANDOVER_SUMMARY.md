# AutoVId Pipeline Testing - Handoff Summary

## Quick Start for Next Agent

### 1. Check Environment
```powershell
# Verify GROQ_API_KEY is set
type .env

# Verify FFmpeg is installed
ffmpeg -version
```

### 2. Run the Pipeline
```powershell
cd "c:/CreativeOS/01_Projects/Code/Personal_Stuff/2026-02-02_AutoVId"
python src/scripts/run-pipeline.py -i "01_Footage/A-Roll/C0111.MP4" -a "01_Footage/Audio/Design video.m4a"
```

### 3. Check Output
```powershell
dir output\
```

## What Was Fixed (Don't Repeat)

1. **FFmpeg itsoffset positioning** - Moved `-itsoffset` BEFORE the audio input `-i`
   - File: `src/scripts/sync-audio.py`
   - Old: `-i video -i audio -itsoffset X`
   - New: `-i video -itsoffset X -i audio`

2. **Script path detection** - Updated to search multiple locations
   - File: `src/scripts/run-pipeline.py`
   - Searches: video folder → 00_Notes → root
   - Prefers FINAL_SCRIPT.md over Script.md

3. **Sync marker format** - Added `[SYNC: 0:00]` to `00_Notes/FINAL_SCRIPT.md`

## Known Issues

- Cross-correlation sync fails when video audio differs from provided audio
- Solution: Use manual sync marker in script `[SYNC: MM:SS]`

## Test Files
- Video: `01_Footage/A-Roll/C0111.MP4` (28 min)
- Audio: `01_Footage/Audio/Design video.m4a` (48 min)
- Script: `00_Notes/FINAL_SCRIPT.md`

## Key Files
- `src/scripts/run-pipeline.py` - Main entry point
- `src/scripts/sync-audio.py` - Audio sync
- `src/scripts/transcribe.py` - Transcription
- `src/scripts/analyze-take.py` - Take selection
- `src/scripts/assemble.py` - Video assembly

## Success Criteria
- ✅ Sync completes
- ✅ Transcription completes (creates `output/transcript.json`)
- ✅ Edit decisions generated (`output/edit_decisions.json`)
- ✅ Final video OR Resolve XML created
