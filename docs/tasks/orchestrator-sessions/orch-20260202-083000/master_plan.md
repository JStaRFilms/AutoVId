# Master Plan: AutoVId Build Phase

**Session ID:** orch-20260202-083000
**Created:** 2026-02-02 08:30:00
**Status:** In Progress

## Overview

This orchestrator session coordinates the Build phase of AutoVId - an automated video editing system for YouTube talking-head videos. The build phase will scaffold the Next.js project and implement 13 MUS features (FR-001 to FR-013).

## Tasks

| # | Task File | Status | Assigned To | Description |
|---|-----------|--------|-------------|-------------|
| 1 | 01_scaffold.task.md | Pending | vibe-code | Project scaffolding with Next.js, Tailwind v4, Python setup |
| 2 | 02_core_ingest.task.md | Pending | vibe-code | FR-001, FR-002: Audio sync + Transcription |
| 3 | 03_intelligence.task.md | Pending | vibe-code | FR-003, FR-004: Take selection + Retention rules |
| 4 | 04_editing.task.md | Pending | vibe-code | FR-005, FR-006, FR-009: Cut points + B-roll + Voice commands |
| 5 | 05_creative.task.md | Pending | vibe-code | FR-007, FR-008: Animated B-roll + Kinetic typography |
| 6 | 06_assembly.task.md | Pending | vibe-code | FR-010, FR-011: FFmpeg pipeline + Resolve XML export |
| 7 | 07_config.task.md | Pending | vibe-code | FR-012, FR-013: Global assets + LLM provider switching |
| 8 | 08_verification.task.md | Pending | vibe-review | Final verification and handoff |

## Progress

- [ ] Phase 1: Planning
- [ ] Phase 2: Scaffolding
- [ ] Phase 3: Core Ingest (FR-001, FR-002)
- [ ] Phase 4: Intelligence (FR-003, FR-004)
- [ ] Phase 5: Editing (FR-005, FR-006, FR-009)
- [ ] Phase 6: Creative (FR-007, FR-008)
- [ ] Phase 7: Assembly (FR-010, FR-011)
- [ ] Phase 8: Config (FR-012, FR-013)
- [ ] Phase 9: Verification & Handoff

## MUS Features to Implement

### Phase 3: Core Ingest
- [ ] FR-001: Audio-Video Sync
- [ ] FR-002: Transcription & Word Timestamps

### Phase 4: Intelligence
- [ ] FR-003: Take Selection
- [ ] FR-004: Retention Rules Engine

### Phase 5: Editing
- [ ] FR-005: Intelligent Cut Points
- [ ] FR-006: B-Roll Insertion
- [ ] FR-009: Voice Command Detection

### Phase 6: Creative
- [ ] FR-007: Animated B-Roll Components
- [ ] FR-008: Kinetic Typography

### Phase 7: Assembly
- [ ] FR-010: FFmpeg Assembly Pipeline
- [ ] FR-011: Resolve XML Export

### Phase 8: Config
- [ ] FR-012: Global Asset Configuration
- [ ] FR-013: LLM Provider Switching

## Notes

- Project targets $0-5/month running cost using Groq free tier
- TypeScript for orchestration, Python for processing scripts
- Must adapt to existing user folder structure
- No database required (config files + markdown)
