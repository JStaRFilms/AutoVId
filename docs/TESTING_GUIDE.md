# AutoVId Testing Guide

> **AutoVId is agent-driven!** You give me input files, I orchestrate the full pipeline.

---

## 🎯 What You Need to Do First

### 1. Install FFmpeg (Required for video processing)
```powershell
winget install FFmpeg
```

### 2. Get Groq API Key (Free)
1. Go to https://console.groq.com
2. Sign up (free tier: 7,200 audio seconds/month)
3. Create API key

### 3. Configure Environment

Create `.env` file:
```bash
GROQ_API_KEY=your_groq_api_key_here
```

Update `autovid.config.json` with YOUR asset paths:
```json
{
  "assets": {
    "music_library": "D:/Your/Music/",
    "sfx_library": "D:/Your/SFX/",
    "broll_library": "D:/Your/B-Roll/",
    "screen_recordings": "D:/Your/ScreenRecordings/"
  }
}
```

---

## 🧪 Testing Options

### Option A: Tell the Agent (Easiest)

Just say:
> "Process my video at `C:/Videos/myvideo.mp4`"

I'll run the full pipeline for you! 💪

### Option B: Run Individual Scripts

```powershell
# Test 1: Audio Sync
python src/scripts/sync-audio.py "C:/input/video.mp4" "C:/input/audio.wav" "C:/output/synced.mp4"

# Test 2: Transcription
python src/scripts/transcribe.py "C:/output/synced.wav"

# Test 3: Voice Commands
python src/scripts/voice-commands.py "transcript.json"

# Test 4: Assembly
python src/scripts/assemble.py "edit_plan.json"
```

### Option C: Full Pipeline Orchestrator

Run the master script:
```powershell
python src/scripts/run-pipeline.py --input "C:/Videos/myvideo.mp4" --audio "C:/Videos/audio.wav"
```

---

## 📁 Expected Test Inputs

Prepare these files to test:
| File | Description |
|------|-------------|
| `video.mp4` | Your A-roll video (silent) |
| `audio.wav` | Your recorded audio |
| `script.md` | Your video script |
| `music.mp3` | Background music (optional) |
| `sfx/` | Sound effects folder |

---

## ✅ Testing Checklist

- [ ] FFmpeg installed and in PATH
- [ ] GROQ_API_KEY set in `.env`
- [ ] `autovid.config.json` updated with your paths
- [ ] Test file exists (video + audio)
- [ ] Run: `python src/scripts/sync-audio.py <video> <audio> <output>`
- [ ] Run: `python src/scripts/transcribe.py <audio>`
- [ ] Verify output files created

---

## 🐛 Troubleshooting

**"ffmpeg not found"**
→ Install FFmpeg: `winget install FFmpeg`

**"GROQ_API_KEY not set"**
→ Add to `.env` file

**"Config file not found"**
→ Ensure `autovid.config.json` is in project root

---

## 🎬 Quick Test Command

Copy this into PowerShell (replace paths with yours):

```powershell
cd "C:/CreativeOS/01_Projects/Code/Personal_Stuff/2026-02-02_AutoVId"

# Test audio sync
python src/scripts/sync-audio.py "C:/Your/video.mp4" "C:/Your/audio.wav" "C:/Your/output/synced.mp4"

# Test transcription
python src/scripts/transcribe.py "C:/Your/output/synced.wav"
```

---

## 🤖 Agent Mode

To have me orchestrate the full pipeline:

1. Place your video files in a folder
2. Tell me the folder path
3. Say: "Run AutoVId pipeline on [folder]"
4. I'll execute all scripts in sequence and deliver the final video!
