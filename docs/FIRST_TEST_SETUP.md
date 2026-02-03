# First Test Setup Guide

## Quick Start Checklist

- [ ] FFmpeg installed (`winget install FFmpeg` if not)
- [ ] `GROQ_API_KEY` in `.env` file
- [ ] Video file in `01_Footage/A-Roll/`
- [ ] Audio files in `01_Footage/Audio/`
- [ ] Script in `00_Notes/Script.md`

## Recommended First Test Setup

### Option A: Simple Test (Recommended)
```
01_Footage/
├── A-Roll/
│   └── video.mp4          ← Your main video
└── Audio/
    └── audio.wav          ← One clean audio take
```

### Option B: Audio Matching Test (To test AI)
```
01_Footage/
├── A-Roll/
│   └── video.mp4
└── Audio/
    ├── correct_take.wav   ← Audio that matches video
    ├── wrong_take.wav     ← Different recording to test matching
    └── ambient.wav        ← Background noise only
```

### Option C: Full Production Test
```
01_Footage/
├── A-Root/
│   └── main_video.mp4
├── Audio/
│   ├── take1.wav
│   ├── take2.wav
│   └── music_track.wav
├── B-Roll/
│   ├── screen_recording.mp4
│   └── stock_footage.mp4
└── Screen/
    └── overlays/
```

## Running the Pipeline

Once files are in place:

```powershell
# Basic run
python src/scripts/run-pipeline.py --input "01_Footage/A-Roll/video.mp4"

# With audio selection
python src/scripts/run-pipeline.py --input "01_Footage/A-Roll/video.mp4" --audio "01_Footage/Audio/audio.wav"

# With full options
python src/scripts/run-pipeline.py --input "video.mp4" --output "output.mp4" --auto-match-audio
```

## What Happens Next

1. **Ingest** - Extracts audio from video, transcribes all audio files
2. **Analysis** - LLM matches best audio to video, identifies cut points
3. **Editing** - Generates cut list with B-roll suggestions
4. **Assembly** - Creates FFmpeg command or DaVinci Resolve XML

## Output Files

After running, you'll get:
- `output/01_ingest/` - Transcriptions and synced audio
- `output/02_analysis/` - Cut points and retention analysis
- `output/03_edits/` - Edit decision list (EDL)
- `output/04_exports/` - Final rendered video
- `04_Previews/preview.mp4` - Quick preview

## Troubleshooting

| Issue | Solution |
|-------|----------|
| No audio detected | Check file format (mp4, mov, avi supported) |
| API error | Verify `GROQ_API_KEY` in `.env` |
| FFmpeg not found | Add FFmpeg to PATH or reinstall |
| No matching audio | Try clearer audio files, less background noise |

## Next Steps

1. Place your files in the folder structure above
2. Edit `00_Notes/Script.md` with your script
3. Run the pipeline command
4. Check `04_Previews/preview.mp4` for results
