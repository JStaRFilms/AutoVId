# 🚀 AutoVId Genesis - Automated Video Editing System

> **Genesis Date:** 2026-02-02  
> **Status:** Ready for Implementation  
> **Orchestrator Mode:** VibeCode Orchestrator

---

## 🎯 Project Vision

AutoVId is an agent-orchestrated workflow for editing talking-head YouTube videos with intelligent cuts, take selection, B-roll insertion, and retention optimization—designed for **$0 running cost** (using free tiers and local tools where possible).

**Core Philosophy:** 
- **Plan → Record → Auto-Edit → Polish**
- Scripts ground all decisions in your proven YouTube methodology
- Agent handles repetitive editing; you focus on creative direction

---

## 📦 Tech Stack

### LLM & AI Infrastructure

| Layer | Tool | Provider | Cost | Notes |
|-------|------|----------|------|-------|
| **AI SDK** | Vercel AI SDK | Multi-provider | $0 | Unified interface for Groq, OpenRouter, OpenAI |
| **Transcription** | Whisper (Groq API) | Cloud | Free tier | 20 RPM, 7.2K audio sec/hour |
| **Intelligence** | Llama 3 (Ollama) | Local | $0 | Fallback: Groq API for faster inference |
| **Script Analysis** | Vercel AI SDK + System Prompts | Configurable | Variable | Grounded in YouTube Brain docs |

### Video Processing

| Layer | Tool | Purpose | Cost |
|-------|------|---------|------|
| **Core Editing** | FFmpeg | Video assembly, effects, concatenation | $0 |
| **Animated B-Roll** | Remotion | Code snippets, diagrams, motion graphics | $0 |
| **Color Grading** | DaVinci Resolve (optional) | Manual polish after auto-edit | $0 |
| **Screen Capture** | OBS (existing) | Your existing screen recordings | $0 |

### Data & Configuration

| Layer | Tool | Purpose | Cost |
|-------|------|---------|------|
| **Config** | JSON/YAML | Global assets paths, preferences | $0 |
| **Knowledge Base** | Markdown files | Your YouTube Brain docs (Phase 3, prompts) | $0 |
| **Database** | None needed | Using config files and markdown | $0 |

---

## 📁 Project Structure

```
autovid/
├── 📁 src/
│   ├── 📁 agents/
│   │   └── 📄 video-editor.ts       # Main agent orchestration
│   ├── 📁 scripts/
│   │   ├── 📄 sync-audio.py         # Audio-video sync (waveform)
│   │   ├── 📄 transcribe.py         # Groq Whisper API wrapper
│   │   ├── 📄 analyze-take.py       # Take selection + command detection
│   │   └── 📄 generate-edl.py       # Resolve-compatible timeline
│   ├── 📁 components/
│   │   ├── 📄 BRollCode.tsx         # Animated code B-roll
│   │   ├── 📄 BRollDiagram.tsx      # Animated diagrams
│   │   ├── 📄 Caption.tsx           # TikTok-style captions
│   │   └── 📄 PunchIn.tsx           # Zoom emphasis effect
│   ├── 📁 lib/
│   │   ├── 📄 llm.ts                # Vercel AI SDK configuration
│   │   ├── 📄 retention-rules.ts    # Grounded retention engine
│   │   ├── 📄 config.ts             # Global config loader
│   │   └── 📄 sync.ts               # Audio sync utilities
│   └── 📄 index.ts                  # Main entry point
├── 📁 docs/
│   └── 📁 📁 YouTube Brain/         # Your existing knowledge base
├── 📁 autovid.config.json           # Global config (user-specific)
├── 📄 package.json
├── 📄 tsconfig.json
└── 📄 .env.example
```

---

## 🧠 Retention Rules Engine (Grounded in Your Docs)

The core intelligence layer uses your proven YouTube methodology to make edit decisions.

### Knowledge Sources

| Source | Purpose |
|--------|---------|
| [`Phase 3.md`](docs/📁%20YouTube%20Brain/📂%20Processed_Notes/Workflow/Phase%203.md) | Hook structure, DISC layering, Loop Architecture |
| [`Transcription Extraction Prompt.md`](docs/📁%20YouTube%20Brain/📝%2001-Prompt/Transcription%20Extraction%20Prompt.md) | Cut logic, retention patterns |
| [`Video QA Prompt.md`](docs/📁%20YouTube%20Brain/📝%2001-Prompt/Video%20QA%20Prompt.md) | Quality audit criteria |

### Rules Implementation

```typescript
// src/lib/retention-rules.ts

export interface RetentionRule {
  name: string;
  description: string;
  threshold: number;
  action: 'cut' | 'broll' | 'punchin' | 'pattern_interrupt';
}

export const RETENTION_RULES: RetentionRule[] = [
  {
    name: 'cut_interval',
    description: 'Change visual every 3-5 seconds',
    threshold: 5000, // ms
    action: 'punchin'
  },
  {
    name: 'pattern_interrupt',
    description: 'Drastic change every 45-60 seconds',
    threshold: 45000,
    action: 'pattern_interrupt'
  },
  {
    name: 'dead_air',
    description: 'Remove silence gaps > 2 seconds',
    threshold: 2000,
    action: 'cut'
  },
  {
    name: 'filler_words',
    description: 'Remove ums, ahs, you knows',
    threshold: 0,
    action: 'cut'
  }
];

export interface EditDecision {
  timestamp: number;
  action: RetentionRule['action'];
  reason: string;
  confidence: number;
}
```

### LLM Prompt for Script Analysis

```typescript
const SCRIPT_ANALYSIS_PROMPT = `You are an expert YouTube editor following the AutoVId methodology.

## YOUR KNOWLEDGE BASE (Use these rules):

### Hook Structure (0:00-0:45)
- First 5 seconds: Scroll-stopper statement (Ego Trap, Challenge, Action, Secret, Warning, Story)
- 5-15 seconds: Context & Stakes (Cost of Inaction)
- 15-30 seconds: Input Bias ("I spent X doing Y")
- 30-45 seconds: Payoff Promise ("3 simple steps...")

### DISC Layering (Every Main Point)
- D (Dominant): Bottom line, results
- I (Influential): Story, emotion
- C (Conscientious): Data, logic
- S (Steady): Step-by-step

### Loop Cycle (Every 30 seconds)
1. Open Loop (question, knowledge gap)
2. Content (DISC layered)
3. 30-Second Snap (energy shift, meme, scene change)
4. Payoff (answer)
5. Bridge (open next loop)

### Retention Rules
- Visual change every 3-5 seconds
- Pattern interrupt every 45-60 seconds
- No dead air > 2 seconds
- Cut all filler words

## TASK
Analyze this transcript and return JSON:
{
  "cut_points": [{timestamp, reason}],
  "broll_requirements": [{timestamp, duration, topic}],
  "emphasis_words": [word list],
  "hook_quality": {score, feedback},
  "retention_warnings": [{timestamp, issue, severity}]
}

Transcript: {transcript}
Script: {script}
`;
```

---

## 🔄 Pipeline Flow

```
┌─────────────────────────────────────────────────────────────────┐
│ PHASE 1: INGEST                                                 │
├─────────────────────────────────────────────────────────────────┤
│ Input:                                                         │
│   - 01_Footage/A-Roll/*.mp4 (camera video)                     │
│   - 01_Footage/Audio/*.wav (separate audio)                    │
│   - 01_Footage/Screen/*.mp4 (screen recordings)                │
│   - Script.md                                                  │
│                                                                  │
│ Actions:                                                       │
│   1. Waveform sync video + separate audio                      │
│   2. Detect manual sync markers: [SYNC: 00:01:23]              │
│   3. Transcribe via Groq Whisper API                           │
│   4. Output: 00_Notes/transcript.json                          │
└───────────────────────────┬────────────────────────────────────┘
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│ PHASE 2: INTELLIGENCE                                           │
├─────────────────────────────────────────────────────────────────┤
│ Actions:                                                       │
│   1. Parse Script.md + transcript.json                         │
│   2. Take selection (fuzzy match with confidence scoring)      │
│   3. Detect voice commands: "remove that", "b-roll here"       │
│   4. Apply retention rules (grounded in Phase 3)               │
│   5. Generate edit_decisions.json                              │
│                                                                  │
│ Output:                                                        │
│   - edit_decisions.json                                        │
│   - broll_requirements.json                                    │
│   - retention_analysis.md                                      │
└───────────────────────────┬────────────────────────────────────┘
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│ PHASE 3: CREATIVE (Remotion - Segment by Segment)              │
├─────────────────────────────────────────────────────────────────┤
│ Actions:                                                       │
│   1. Generate animated B-roll (code, diagrams)                 │
│   2. Insert screen recordings at marked points                 │
│   3. Add TikTok-style captions (emphasis words)                │
│   4. Apply punch-ins (1.1x-1.2x zooms)                         │
│   5. Export segments → 04_Previews/                            │
│                                                                  │
│ B-Roll Priority:                                               │
│   1. Screen recordings (your existing footage)                 │
│   2. Remotion animations (code, diagrams)                      │
│   3. Stock footage (Pexels API - free tier)                    │
└───────────────────────────┬────────────────────────────────────┘
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│ PHASE 4: ASSEMBLY                                               │
├─────────────────────────────────────────────────────────────────┤
│ Option A (Default): FFmpeg concat (fully automated)            │
│   - Concatenate all segments                                   │
│   - Add music from global library                              │
│   - Add SFX (whooshes, pops)                                   │
│   - Export final.mp4                                           │
│                                                                  │
│ Option B: Resolve XML (manual color grade)                     │
│   - Export XML timeline                                         │
│   - Import into Resolve for polish                             │
│                                                                  │
│ Output: 01_Footage/Misc/final/[PROJECT_NAME]_final.mp4         │
└─────────────────────────────────────────────────────────────────┘
```

---

## ⚙️ Configuration

### Global Config (`autovid.config.json`)

```json
{
  "$schema": "./config.schema.json",
  "version": "1.0.0",
  "llm": {
    "provider": "groq",
    "model": "llama-3.3-70b-versatile",
    "fallback": "openrouter",
    "temperature": 0.3
  },
  "transcription": {
    "provider": "groq",
    "model": "whisper-large-v3-turbo"
  },
  "assets": {
    "music_library": "D:/Music/YouTube_Tracks/",
    "sfx_library": "D:/SFX/",
    "broll_library": "D:/B-Roll/",
    "default_music": "chill_lofi.mp3"
  },
  "retention": {
    "cut_interval_ms": 5000,
    "pattern_interrupt_ms": 45000,
    "punchin_multiplier": 1.15,
    "min_segment_ms": 2000
  },
  "output": {
    "resolution": "3840x2160",
    "fps": 30,
    "codec": "h265",
    "bitrate": "50M"
  }
}
```

### Vercel AI SDK Setup

```typescript
// src/lib/llm.ts
import { createOpenAI } from '@ai-sdk/openai';
import { createGroq } from '@ai-sdk/groq';
import { createOpenRouter } from '@ai-sdk/openrouter';

const groq = createGroq({
  apiKey: process.env.GROQ_API_KEY,
});

const openrouter = createOpenRouter({
  apiKey: process.env.OPENROUTER_API_KEY,
});

export const getLLM = (provider: string = 'groq') => {
  switch (provider) {
    case 'groq':
      return groq('llama-3.3-70b-versatile');
    case 'openrouter':
      return openrouter('anthropic/claude-3.5-sonnet');
    default:
      return groq('llama-3.3-70b-versatile');
  }
};
```

---

## 📋 Implementation Tasks

### Phase 1: Foundation

| Task | Mode | Priority | Status |
|------|------|----------|--------|
| Create project scaffold (package.json, tsconfig) | vibe-code | P0 | Pending |
| Set up Vercel AI SDK with Groq/OpenRouter | vibe-code | P0 | Pending |
| Create global config schema and loader | vibe-code | P0 | Pending |
| Set up retention rules engine | vibe-code | P0 | Pending |

### Phase 2: Core Scripts

| Task | Mode | Priority | Status |
|------|------|----------|--------|
| Build `sync-audio.py` (waveform sync + fallback) | vibe-code | P0 | Pending |
| Build `transcribe.py` (Groq Whisper wrapper) | vibe-code | P0 | Pending |
| Build `analyze-take.py` (take selection + commands) | vibe-code | P1 | Pending |
| Build `generate-edl.py` (Resolve XML export) | vibe-code | P1 | Pending |

### Phase 3: Remotion Components

| Task | Mode | Priority | Status |
|------|------|----------|--------|
| Create `BRollCode.tsx` component | vibe-code | P1 | Pending |
| Create `BRollDiagram.tsx` component | vibe-code | P1 | Pending |
| Create `Caption.tsx` component | vibe-code | P1 | Pending |
| Create `PunchIn.tsx` component | vibe-code | P2 | Pending |

### Phase 4: Integration

| Task | Mode | Priority | Status |
|------|------|----------|--------|
| Build main agent orchestration script | vibe-orchestrator | P0 | Pending |
| Create FFmpeg assembly pipeline | vibe-code | P1 | Pending |
| Add progress tracking and checkpoints | vibe-code | P2 | Pending |
| Create .agent skill for sharing | vibe-code | P2 | Pending |

### Phase 5: Testing & Polish

| Task | Mode | Priority | Status |
|------|------|----------|--------|
| Test full pipeline with sample video | vibe-review | P1 | Pending |
| Iterate on retention rules accuracy | vibe-debug | P2 | Pending |
| Document usage guide | vibe-code | P2 | Pending |

---

## 🎯 Success Criteria

- [ ] Agent can ingest raw footage and produce edited video
- [ ] Audio-video sync works with separate recordings
- [ ] Take selection produces natural-sounding cuts
- [ ] B-roll inserts at appropriate moments (retention-driven)
- [ ] Voice commands detected and applied
- [ ] Cost stays at $0-5/month (Groq free tier + local tools)
- [ ] Works with your existing folder structure

---

## 📚 Reference Documents

| Document | Purpose |
|----------|---------|
| [`implementation_plan.md`](docs/implementation_plan.md) | Your original implementation vision |
| [`IMPLEMENTATION_REVIEW.md`](docs/IMPLEMENTATION_REVIEW.md) | Review suggestions |
| [`Phase 3.md`](docs/📁%20YouTube%20Brain/📂%20Processed_Notes/Workflow/Phase%203.md) | Scripting methodology |
| [`Transcription Extraction Prompt.md`](docs/📁%20YouTube%20Brain/📝%2001-Prompt/Transcription%20Extraction%20Prompt.md) | Cut logic reference |
| [`Video QA Prompt.md`](docs/📁%20YouTube%20Brain/📝%2001-Prompt/Video%20QA%20Prompt.md) | Quality audit criteria |

---

## 🚀 Next Steps

1. **Orchestrator:** Break down tasks into subtasks
2. **Start with Phase 1:** Foundation (config, LLM setup, retention engine)
3. **Build core scripts:** Sync → Transcribe → Analyze
4. **Create Remotion components:** B-roll generation
5. **Integrate:** Agent orchestration + FFmpeg pipeline
6. **Test:** Run full pipeline on sample footage

---

*Generated by VibeCode Orchestrator Genesis*  
*Project: AutoVId - Automated YouTube Video Editing*
