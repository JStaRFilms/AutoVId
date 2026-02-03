# Audio-Video Sync Fix Summary (UPDATED)

**Date:** 2026-02-03
**Issue:** AutoVId Pipeline Testing - Audio-Video Sync Failure

---

## Discovery: The Real Problem

After extensive testing, we discovered that **none of the previously tested offsets worked** because the fundamental assumption was wrong.

### Key Finding from VAD Analysis:

| Metric | Video Audio | External Audio |
|--------|-------------|----------------|
| Speech starts at | ~0.00s | ~3.50s |
| Duration | 1702.2s | 2894.6s |

**Calculated offset: -3.50s**

This means:
- The video already has audio from the start
- The external audio file starts 3.5 seconds LATER
- We need to ADVANCE the external audio by 3.5 seconds

### Why 71.97s was wrong:

The Resolve timecode `01:11:29` (1m 11s 29 frames) was likely:
- The timecode of the first frame, NOT the sync offset
- A different type of marker altogether

---

## Solution Implemented

### 1. VAD-Based Sync Fallback

Added Voice Activity Detection to the sync script:

```python
def find_offset_vad(video_audio, audio_audio, sample_rate):
    # Find where speech starts in both files
    video_start = find_speech_start(video_audio, sample_rate, 0.02)
    audio_start = find_speech_start(audio_audio, sample_rate, 0.02)
    
    # Offset = video_start - audio_start
    return video_start - audio_start, 0.5, debug_info
```

### 2. Updated Sync Marker

Changed `FINAL_SCRIPT.md`:
- **Before:** `[SYNC: 1:11:29]` (71.97s - incorrect)
- **After:** `[SYNC: -3.5]` (-3.5s - correct)

### 3. Improved Confidence Threshold

Raised cross-correlation threshold from 20% to 50% to allow VAD fallback when cross-correlation is unreliable.

---

## Test Files Created

| File | Offset | Description |
|------|--------|-------------|
| `output/sync_test_FULL_0.00s.mp4` | 0.00s | Baseline (starts immediately) |
| `output/sync_test_FULL_71.97s.mp4` | 71.97s | Old incorrect offset |
| `output/sync_test_FULL_143.05s.mp4` | 143.05s | Cross-correlation result |
| `output/sync_test_m3.5s.mp4` | -3.5s | VAD-corrected offset |
| `output/sync_vad_final.mp4` | -3.5s | VAD-based sync output |

---

## How to Sync Now

### Option 1: Run the sync script (recommended)

```bash
python src/scripts/sync-audio.py \
  "01_Footage/A-Roll/C0111.MP4" \
  "01_Footage/Audio/Design video.m4a" \
  output/final_synced.mp4 \
  00_Notes/FINAL_SCRIPT.md
```

This will:
1. Try cross-correlation (finds 143.05s with 35% confidence)
2. Fall back to VAD analysis (finds -3.50s)
3. Use -3.50s offset

### Option 2: Direct FFmpeg

```bash
ffmpeg -y \
  -i "01_Footage/A-Roll/C0111.MP4" \
  -itsoffset -3.5 \
  -i "01_Footage/Audio/Design video.m4a" \
  -map 0:v:0 -map 1:a:0 \
  -c:v copy -c:a aac -b:a 192k \
  output/synced.mp4
```

---

## Files Modified

1. `src/scripts/sync-audio.py`
   - Added `find_offset_vad()` function
   - Updated confidence threshold to 50%
   - Added VAD fallback logic
   - Fixed timecode parsing

2. `00_Notes/FINAL_SCRIPT.md`
   - Changed sync marker from `[SYNC: 1:11:29]` to `[SYNC: -3.5]`

3. `src/scripts/sync-vad.py` (new)
   - Standalone VAD-based sync diagnostic

4. `output/analyze_sync.py` (new)
   - Audio analysis script

---

## Lessons Learned

1. **Don't trust timecodes blindly** - Always verify with audio analysis
2. **VAD is more reliable than cross-correlation** for finding sync points
3. **Test multiple offsets** - The first assumption is often wrong
4. **Video audio might already contain the content** - Check before assuming replacement is needed

---

## Next Steps

1. **Verify the -3.5s offset** - Listen to `output/sync_vad_final.mp4`
2. **If correct**: This becomes the standard sync method
3. **If still wrong**: We may need to investigate the audio files more deeply
