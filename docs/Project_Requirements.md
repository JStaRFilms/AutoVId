# Project Requirements Document

## Project Overview

**Name:** AutoVId - Automated Video Editing System  
**Mission:** Agent-orchestrated workflow for editing talking-head YouTube videos with intelligent cuts, take selection, B-roll insertion, and retention optimization—designed for $0 running cost.  
**Tech Stack:** TypeScript, Vercel AI SDK, Python, FFmpeg, Remotion, Groq API (free tier), OpenRouter

## Functional Requirements

| FR ID | Description | User Story | Status |
| :--- | :--- | :--- | :--- |
| FR-001 | Audio-Video Sync | As a creator, I want to sync my separately recorded audio with video, so that I have clean, professional-quality audio in my final edit. | MUS |
| FR-002 | Transcription & Word Timestamps | As a creator, I want automatic transcription with word-level timestamps, so that I can identify exact cut points in my video. | MUS |
| FR-003 | Take Selection | As a creator, I want the system to automatically select the best takes based on script matching, so that I don't have to manually choose between multiple takes. | MUS |
| FR-004 | Retention Rules Engine | As a creator, I want edit decisions grounded in proven YouTube psychology (hooks, DISC layering, loop architecture), so that my videos maximize viewer retention. | MUS |
| FR-005 | Intelligent Cut Points | As a creator, I want automatic jump cuts every 3-5 seconds and pattern interrupts every 45-60 seconds, so that viewers stay engaged throughout the video. | MUS |
| FR-006 | B-Roll Insertion | As a creator, I want the system to automatically insert relevant B-roll at appropriate moments, so that my videos have visual variety without manual work. | MUS |
| FR-007 | Animated B-Roll Components | As a creator, I want animated code snippets and diagrams, so that technical content is visually engaging. | MUS |
| FR-008 | Kinetic Typography | As a creator, I want automatic text overlays on emphasis words, so that key points are visually reinforced. | MUS |
| FR-009 | Voice Command Detection | As a creator, I want the system to detect my verbal commands ("b-roll here", "remove that"), so that I can guide the editing process hands-free. | MUS |
| FR-010 | FFmpeg Assembly Pipeline | As a creator, I want the system to automatically assemble all segments into a final video, so that I get a complete edited video without manual work. | MUS |
| FR-011 | Resolve XML Export | As a creator, I want to export an XML timeline for DaVinci Resolve, so that I can apply color grading and final polish manually if desired. | MUS |
| FR-012 | Global Asset Configuration | As a creator, I want to configure paths to my music and SFX libraries once, so that I don't have to copy files into each project. | MUS |
| FR-013 | LLM Provider Switching | As a creator, I want to easily switch between LLM providers (Groq, OpenRouter), so that I can optimize for speed and cost. | MUS |
| FR-014 | Progress Tracking | As a creator, I want real-time progress updates during processing, so that I know the status of long-running operations. | Future |
| FR-015 | Multi-Provider B-Roll | As a creator, I want the system to search multiple sources for B-roll (screen recordings, Remotion, Pexels), so that I have diverse visual options. | Future |
| FR-016 | Quality Audit | As a creator, I want the system to audit my final video against YouTube best practices, so that I can catch issues before uploading. | Future |
| FR-017 | Project Templates | As a creator, I want reusable project templates for different video types, so that I can quickly start new projects. | Future |
| FR-018 | Batch Processing | As a creator, I want to process multiple videos in batch, so that I can efficiently edit a series of videos. | Future |

## Technical Architecture

### Core Components

```
autovid/
├── src/
│   ├── agents/           # Agent orchestration
│   ├── scripts/          # Python processing scripts
│   ├── components/       # Remotion B-roll components
│   └── lib/              # Core libraries (LLM, config, retention)
├── docs/
│   └── 📁 YouTube Brain/ # Knowledge base (existing)
├── autovid.config.json   # Global configuration
├── package.json
└── tsconfig.json
```

### Pipeline Stages

1. **INGEST** - Sync audio/video, transcribe
2. **INTELLIGENCE** - Analyze script, select takes, detect commands
3. **CREATIVE** - Generate B-roll, captions, effects
4. **ASSEMBLY** - FFmpeg concat or Resolve XML export

### LLM Integration

| Provider | Use Case | Cost |
|----------|----------|------|
| Groq | Primary inference (Whisper + LLM) | Free tier |
| OpenRouter | Fallback / alternative models | Pay-per-use |
| Ollama (local) | Offline inference (optional) | $0 |

## Constraints & Non-Goals

### Constraints
- Target cost: $0-5/month (Groq free tier + local tools)
- Must work with existing folder structure
- No database required (config files + markdown)
- TypeScript for orchestration, Python for processing scripts

### Non-Goals
- Real-time video streaming
- Cloud rendering farm
- Collaborative editing
- Mobile app

## Success Metrics

- [ ] Audio sync accuracy: >99% (manual override available)
- [ ] Transcription word error rate: <5%
- [ ] Take selection accuracy: >90% confidence
- [ ] Retention rule application: All rules applied correctly
- [ ] Processing cost: <$5/month for 8 videos
- [ ] Build time: <5 minutes for 30-minute video
