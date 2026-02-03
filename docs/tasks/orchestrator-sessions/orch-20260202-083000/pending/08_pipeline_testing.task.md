# Task: Complete Pipeline Testing

**Session ID:** orch-20260202-083000  
**Source:** Orchestrator / User Request  
**Context:** Continue AutoVId pipeline testing from previous session  
**Priority:** P0  
**Dependencies:** None (standalone testing task)  
**Created At:** 2026-02-03

---

## 📋 Objective

Complete end-to-end testing of the AutoVId automated video editing pipeline with the provided test files.

## 🎯 Current State

### ✅ Completed
1. **Project scaffolding** - Next.js + Python + TypeScript
2. **Core Ingest** (FR-001, FR-002) - Audio-Video Sync, Transcription
3. **Intelligence** (FR-003, FR-004) - Take Selection, Retention Rules
4. **Editing** (FR-005, FR-006, FR-009) - Cut Points, B-Roll, Voice Commands
5. **Creative** (FR-007, FR-008) - Animated B-Roll Components
6. **Assembly** (FR-010, FR-011) - FFmpeg Pipeline, Resolve XML Export
7. **Config** (FR-012, FR-013) - Global Asset Configuration, LLM Provider Switching
8. **Script Normalizer** - LLM-powered script format conversion
9. **FFmpeg fixes** - itsoffset positioning corrected

### 🔧 What Was Fixed
- `src/scripts/sync-audio.py` - FFmpeg command syntax for audio sync
- `src/scripts/run-pipeline.py` - Script path detection, sync marker parsing
- `.gitignore` - Video/audio formats ignored

## 📁 Test Files Available

| File | Location | Notes |
|------|----------|-------|
| Video 1 | `01_Footage/A-Roll/C0111.MP4` | 28 min, XAVC format |
| Video 2 | `01_Footage/A-Roll/C0112.MP4` | ~11 min |
| Video 3 | `01_Footage/A-Roll/C0113.MP4` | ~2.8 min |
| Audio | `01_Footage/Audio/Design video.m4a` | 48 min, from video |
| Audio | `01_Footage/Audio/Design shorts.m4a` | Shorter take |
| Audio | `01_Footage/Audio/Voice 151_sd.m4a` | Voice take |
| Audio | `01_Footage/Audio/Fix.m4a` | Short clip |
| Audio | `01_Footage/Audio/Hehe.m4a` | Short clip |
| Script | `00_Notes/FINAL_SCRIPT.md` | 16-17 min video script |
| Script | `00_Notes/Script.md` | Template script |

## 🔄 Current Pipeline Progress

The last test run successfully completed:
1. **Audio-Video Sync** ✅ - Manual sync marker used
2. **Synced video created** at `output/synced.mp4`

**Remaining steps:**
- Step 2: Transcription (Groq Whisper)
- Step 3: Take Selection Analysis
- Step 4: Voice Command Detection
- Step 5: FFmpeg Assembly
- Step 6: Complete

## 🚀 Next Steps

### Step 1: Run the Full Pipeline
```powershell
cd "c:/CreativeOS/01_Projects/Code/Personal_Stuff/2026-02-02_AutoVId"
python src/scripts/run-pipeline.py -i "01_Footage/A-Roll/C0111.MP4" -a "01_Footage/Audio/Design video.m4a"
```

### Step 2: Verify Output Files
Expected outputs in `output/`:
- `synced.mp4` - Already exists from testing
- `transcript.json` - Whisper transcription
- `edit_decisions.json` - Cut points
- `voice_commands.json` - Detected commands
- `final.mp4` - Rendered video OR
- `timeline.xml` - DaVinci Resolve XML

### Step 3: Test with Different Audio
Try the pipeline with:
```powershell
# Different audio take
python src/scripts/run-pipeline.py -i "01_Footage/A-Roll/C0111.MP4" -a "01_Footage/Audio/Voice 151_sd.m4a"

# Shorter video
python src/scripts/run-pipeline.py -i "01_Footage/A-Roll/C0113.MP4" -a "01_Footage/Audio/Design shorts.m4a"
```

### Step 4: Verify Script Normalization
```powershell
python src/scripts/normalize_script.py -i "00_Notes/FINAL_SCRIPT.md"
```

## 📋 Expected Issues & Solutions

| Issue | Solution |
|-------|----------|
| Transcription fails (no GROQ_API_KEY) | Add `GROQ_API_KEY` to `.env` file |
| Cross-correlation sync fails | Add `[SYNC: MM:SS]` marker to script |
| FFmpeg errors | Check `sync-audio.py` for updated command syntax |
| Script not found | Check `run-pipeline.py` script detection logic |

## 📁 Key Files to Reference

| File | Purpose |
|------|---------|
| `src/scripts/run-pipeline.py` | Main pipeline orchestrator |
| `src/scripts/sync-audio.py` | Audio-video sync with FFmpeg |
| `src/scripts/transcribe.py` | Groq Whisper transcription |
| `src/scripts/analyze-take.py` | Take selection with LLM |
| `src/scripts/assemble.py` | FFmpeg assembly |
| `src/scripts/normalize_script.py` | Script format normalization |
| `autovid.config.json` | Project configuration |
| `00_Notes/FINAL_SCRIPT.md` | Test video script |

## ✅ Definition of Done

- [ ] Full pipeline runs successfully
- [ ] Transcription completes (Groq Whisper)
- [ ] Take selection generates edit decisions
- [ ] Final video OR Resolve XML is created
- [ ] Pipeline outputs verified
- [ ] Test with at least 2 different video/audio combinations

## 📞 Environment Variables Needed

Ensure `.env` contains:
```
GROQ_API_KEY=your_groq_api_key_here
```

---

*Task created by vibe-orchestrator mode for handoff to another agent*
