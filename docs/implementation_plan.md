# AutoVId Implementation Plan v2

> **Goal:** Agent-orchestrated workflow for editing talking head YouTube videos with intelligent cuts, take selection, B-roll, and retention optimization—**$0 running cost**.

---

## The Stack: Remotion + Python + Agent Orchestration

| Layer | Tool | Purpose |
|-------|------|---------|
| **Transcription** | Groq Whisper API (free) OR Local Whisper | Word timestamps |
| **Intelligence** | Your Script Knowledge + Ollama | Retention analysis |
| **Creative Edit** | Remotion | Segment-by-segment rendering |
| **Assembly** | FFmpeg (agent) OR DaVinci Resolve (manual) | Final video |
| **Assets** | Global config → your SFX/Music library paths | No copying |

---

## 🎯 Key Decisions (From Your Feedback)

### 1. Whisper: Groq API (Free Tier)
```
whisper-large-v3-turbo: 20 RPM, 7.2K audio sec/hour = ~2 hours of video/hour
```
- ✅ Free, fast, no GPU needed
- Fallback: Local Faster-Whisper if offline

### 2. Script Intelligence: Use YOUR Knowledge
Your `📁 YouTube Brain/📂 Processed_Notes/` has the retention rules:
- 5s cut intervals, 45s pattern interrupts
- DISC layering, Ego Trap hooks, Loop Architecture
- **LLM will reference these docs** to make edit decisions

### 3. B-Roll: Segment-by-Segment in Remotion
Per your experience—don't render full video at once:
```tsx
// Generate each B-roll as separate composition
npx remotion render BRoll_CodeSnippet --output=broll_001.mp4
npx remotion render BRoll_Diagram --output=broll_002.mp4
// Then assemble in Resolve
```

### 4. Final Assembly: FFmpeg (Auto) or Resolve (Manual)
**Option A (Default):** Agent uses FFmpeg to concatenate → fully automated
**Option B:** Export XML/EDL → import into Resolve for color grading

### 5. Screen Recording Alternation (NEW)
Your `01_Footage/Screen` folder holds screen recordings.
```
VOICE: "Let me show you..." → System switches to screen recording
VOICE: "Back to me..."      → System switches back to A-roll face
```
Or: Script markers `[SCREEN: demo.mp4]` trigger automatic insertion.

### 6. Global Assets Config
Create `autovid_config.json` in your home folder:
```json
{
  "music_library": "D:/Music/YouTube_Tracks/",
  "sfx_library": "D:/SFX/",
  "default_music": "chill_lofi.mp3"
}
```
Scripts read this config—no copying files into each project.

### 7. Your Existing Folder Structure (Unchanged)
Scripts adapt to YOUR structure—no new folders imposed.

---

## Pipeline Flow

```
┌────────────────────────────────────────────────────────────────┐
│ PHASE 1: INGEST                                                │
│ ├─ Read 01_Footage/A-Roll + Audio + Screen                     │
│ ├─ Sync via waveform matching                                  │
│ └─ Transcribe via Groq Whisper API → 00_Notes/transcript.json  │
└───────────────────────────┬────────────────────────────────────┘
                            ▼
┌────────────────────────────────────────────────────────────────┐
│ PHASE 2: INTELLIGENCE                                          │
│ ├─ Parse Script.md + transcript.json                           │
│ ├─ Select best takes (fuzzy match, alternate words OK)         │
│ ├─ Detect voice commands ("remove that", "b-roll here")        │
│ ├─ Apply YOUR retention rules from YouTube Brain docs          │
│ └─ Output: edit_decisions.json                                 │
└───────────────────────────┬────────────────────────────────────┘
                            ▼
┌────────────────────────────────────────────────────────────────┐
│ PHASE 3: CREATIVE (Remotion - Segment by Segment)              │
│ ├─ Generate animated B-roll (code, diagrams, etc)              │
│ ├─ Insert screen recordings at marked points                   │
│ ├─ Add captions (TikTok-style)                                 │
│ └─ Export segments → 04_Previews/                              │
└───────────────────────────┬────────────────────────────────────┘
                            ▼
┌────────────────────────────────────────────────────────────────┐
│ PHASE 4: ASSEMBLY                                              │
│ ├─ Option A: FFmpeg concat (fully automated)                   │
│ ├─ Option B: Export XML → Resolve (manual color grade)         │
│ ├─ Add music/SFX from global library                           │
│ └─ Export final → 01_Footage/Misc/final.mp4                    │
└────────────────────────────────────────────────────────────────┘
```

---

## Intelligent Features

### Take Selection (Scripted Videos)
```
TRANSCRIPT: "AI is... AI is really... AI is changing everything"
SCRIPT:     "AI is changing everything"  
SYSTEM:     Picks attempt 3 (best match, no filler words)
            Accepts "actually" as valid alternate to script word
```

### Voice Commands
| Command | Action |
|---------|--------|
| "Remove that" | Delete last 10 seconds |
| "B-roll here" | Flag for B-roll insertion |
| "Show screen" | Switch to screen recording |
| "Back to me" | Switch back to A-roll face |
| "Cut" / "Next" | Mark segment boundary |

---

## Proposed Files

### Scripts (Python)
| File | Purpose |
|------|---------|
| `sync_audio.py` | Waveform sync video + audio |
| `transcribe.py` | Groq API or local Whisper |
| `analyze.py` | Take selection + command detection |
| `generate_edl.py` | Create Resolve-compatible timeline |

### Remotion Components
| Component | Purpose |
|-----------|---------|
| `BRollCode.tsx` | Animated code snippets |
| `BRollDiagram.tsx` | Animated diagrams |
| `Caption.tsx` | TikTok-style captions |
| `PunchIn.tsx` | Zoom emphasis |

### Agent Skill (Shareable)
```
.agent/skills/video-editing/
├── SKILL.md          # Instructions for any agent
├── scripts/          # Python scripts (folder-agnostic)
└── config.schema.json # Validates user's folder config
```
**Goal:** Shareable skill that works with **any folder structure** via config.

---

## Integration with YouTube Pipeline

```
Phase 1: Strategy → Phase 2: Packaging → Phase 3: Scripting
                                               ↓
                                        Phase 3.5: Shorts
                                               ↓
                              ┌─────────────────────────────┐
                              │ Phase 4: AUTOVID EDITING    │ ← THIS
                              └─────────────────────────────┘
                                               ↓
                                        Phase 5: Repurposing
```

---

## Future: Outlier Detection Automation

Options for YouTube scraping (Phase 1 integration):
- **Free:** YouTube Data API (10K quota/day)
- **Cheap:** Apify YouTube Scraper (~$5/mo)
- **DIY:** Puppeteer + rotating proxies (complex)

*Will address in separate skill after core editing is working.*

---

## Next Steps

1. ✅ Approve this plan
2. Create project template with your folder config
3. Build `sync_audio.py` + `transcribe.py`
4. Build `analyze.py` (intelligence layer)
5. Build Remotion segment components
6. Build EDL/XML export for Resolve
*Plan Date: 2026-02-02*
