# AutoVId Genesis Handoff Document

> **Purpose:** Complete spec for another LLM to run `/vibe-genesis` and build this project.  
> **Date:** 2026-02-02

---

## 🎯 Project Summary

**AutoVId** is an agent-orchestrated video editing workflow for talking head YouTube videos. It automates cuts, take selection, B-roll insertion, captions, and screen recording alternation—targeting **$0 running cost**.

---

## Tech Stack

| Layer | Tool | Purpose |
|-------|------|---------|
| Transcription | Groq Whisper API (free) OR Local Whisper | Word timestamps |
| Intelligence | Ollama (Llama 3) + retention rules | Edit decisions |
| Creative Edit | Remotion | Segment-by-segment rendering |
| Assembly | FFmpeg (auto) OR Resolve XML (manual) | Final video |
| Assets | Global config → user's SFX/Music library | No copying |

---

## Core Features

1. **Intelligent Take Selection** — Fuzzy matches transcript to script, picks best attempt with confidence scoring
2. **Voice Commands** — "Remove that", "B-roll here", "Show screen", "Back to me"
3. **Screen Recording Alternation** — Auto-switch between face and screen based on voice/script markers
4. **Animated B-Roll** — Remotion-generated code snippets, diagrams, UI mockups
5. **TikTok-Style Captions** — Word-by-word animated captions
6. **Resolve Export** — XML/EDL timeline for optional color grading

---

## Pipeline (6 Phases)

```
PHASE 0: CONFIG
├─ Load autovid_config.json
└─ Validate folder structure

PHASE 1: INGEST
├─ Read 01_Footage/A-Roll + Audio + Screen
├─ Waveform sync (with [SYNC: HH:MM:SS] fallback)
└─ Groq Whisper API → transcript.json

PHASE 2: INTELLIGENCE
├─ Parse Script.md + transcript
├─ Take selection with confidence scoring
├─ Voice command detection
├─ Apply retention rules (.retention_rules.md)
└─ Output: edit_decisions.json

PHASE 3: CREATIVE (Remotion)
├─ Priority: Screen > Remotion > Pexels
├─ Generate B-roll segments
├─ Add captions
└─ Parallel rendering → 04_Previews/

PHASE 4: ASSEMBLY
├─ Option A: FFmpeg concat (automated)
├─ Option B: Resolve XML (manual polish)
└─ Add music/SFX from global library

PHASE 5: QUALITY CHECK
├─ Validate cut intervals (3-5s)
├─ Check B-roll coverage
└─ Audio level normalization
```

---

## User's Existing Folder Structure

```json
{
  "00_Notes": ["Idea.md", "Script.md", "Metadata.md", "Tasks.md"],
  "01_Footage": ["A-Roll", "B-Roll", "Screen", "Audio", "Misc"],
  "02_Assets": ["Graphics", "Thumbnails", "Music", "SFX"],
  "03_Resolve": ["Timelines", "Cache", "Subtitles"],
  "04_Previews": [],
  "99_Archive": []
}
```

**Scripts MUST adapt to this structure—do NOT impose new folders.**

---

## Files to Create

### Python Scripts (`src/scripts/`)

| File | Purpose | Priority |
|------|---------|----------|
| `sync_audio.py` | Waveform sync + manual [SYNC:] fallback | P0 |
| `transcribe.py` | Groq API + local Whisper fallback | P0 |
| `analyze.py` | Take selection + voice command detection | P0 |
| `generate_edl.py` | Create Resolve-compatible timeline | P1 |
| `fetch_broll.py` | Screen > Remotion > Pexels priority | P1 |
| `assemble.py` | FFmpeg concat final video | P1 |

### Remotion Components (`src/remotion/`)

| Component | Purpose |
|-----------|---------|
| `BRollCode.tsx` | Animated code snippets |
| `BRollDiagram.tsx` | Animated diagrams |
| `Caption.tsx` | TikTok-style word captions |
| `ScreenInsert.tsx` | Screen recording overlay |
| `PunchIn.tsx` | Zoom emphasis effect |

### Config Files

| File | Purpose |
|------|---------|
| `autovid_config.json` | Global paths (music library, SFX library) |
| `.retention_rules.md` | Small LLM context file for edit decisions |

### Agent Skill (`.agent/skills/video-editing/`)

| File | Purpose |
|------|---------|
| `SKILL.md` | Main skill documentation |
| `scripts/` | Python scripts (symlink or copy) |
| `config.schema.json` | Validates user folder config |

---

## Voice Commands Spec

| Command | Action | Implementation |
|---------|--------|----------------|
| "Remove that" | Delete last 10 seconds | Detect in transcript, mark in edit_decisions.json |
| "B-roll here" | Flag for B-roll | Mark timestamp, generate B-roll query |
| "Show screen" | Switch to screen recording | Find matching file in 01_Footage/Screen |
| "Back to me" | Switch to A-roll face | Resume main footage |
| "Cut" / "Next" | Segment boundary | Mark for jump cut |

---

## Integration with YouTube Pipeline

This is **Phase 4** of the existing YouTube workflow:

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

## Key Decisions (Already Made)

1. ✅ **Groq Whisper API** — Free tier, 7.2K audio sec/hour
2. ✅ **FFmpeg default assembly** — No Resolve required
3. ✅ **Segment-by-segment Remotion** — Faster, more flexible
4. ✅ **Global assets config** — Points to user's music/SFX library
5. ✅ **Folder-agnostic scripts** — Adapts to user's existing structure

---

## Accepted Improvements from Review

1. ✅ **Sync fallback** — `[SYNC: HH:MM:SS]` markers in script
2. ✅ **Confidence scoring** — Take selection returns confidence %
3. ✅ **Retention rules file** — Small `.retention_rules.md` for LLM context
4. ✅ **Progress tracking** — Log to `pipeline.log`
5. ✅ **B-roll priority** — Screen > Remotion > Pexels

---

## Build Order (Suggested)

1. **Config & Structure** — `autovid_config.json`, `.retention_rules.md`
2. **Ingest** — `sync_audio.py`, `transcribe.py`
3. **Intelligence** — `analyze.py` (take selection + commands)
4. **Creative** — Remotion components
5. **Assembly** — `assemble.py`, `generate_edl.py`
6. **Skill** — Package as shareable `.agent/skills/video-editing/`

---

## Reference Documents

- [implementation_plan.md](file:///c:/CreativeOS/01_Projects/Code/Personal_Stuff/2026-02-02_AutoVId/docs/implementation_plan.md) — Detailed plan
- [IMPLEMENTATION_REVIEW.md](file:///c:/CreativeOS/01_Projects/Code/Personal_Stuff/2026-02-02_AutoVId/docs/IMPLEMENTATION_REVIEW.md) — Suggestions from other LLM
- [AUTOMATED_EDITING_ANALYSIS.md](file:///c:/CreativeOS/01_Projects/Code/Personal_Stuff/2026-02-02_AutoVId/docs/AUTOMATED_EDITING_ANALYSIS.md) — Original 3-approach analysis

---

## Genesis Workflow Reminder

For the LLM running genesis:
```
/vibe-genesis
```

This will scaffold:
- PRD in `docs/`
- Feature docs in `docs/features/`
- Issues in `docs/issues/`
- Folder templates
- Skills structure

---

*Handoff complete. Ready for genesis.*
