# 🎬 AutoVId Project Guide

> **For Agents:** This document explains the complete project structure so you can navigate effectively without hardcoded paths. Always use relative references and check the skills folder for available tools.

---

## 📁 Folder Structure Overview

```
docs/
├── 📁 YouTube Brain/              # Core knowledge base for YouTube video creation
│   ├── 📄 _index.md               # (Empty - index placeholder)
│   ├── 📂 Processed_Notes/        # Refined, actionable notes from various sources
│   ├── 📂 Raw_Docs/               # Original PDFs, docs, and source materials
│   ├── 📝 01-Prompt/              # Manual prompts for external tools (Gemini, etc.)
│   └── .agent/workflows/          # AI agent workflows (6-phase pipeline)
├── Builder_Prompt.md              # Project builder instructions
├── Coding_Guidelines.md           # Code standards for this project
└── Project_Requirements.md        # Project requirements document

WorkflowNow/                     # Brain dump for workflow ideas (raw, unprocessed)

00_Notes/                        # Development notes and ideas
```

---

## 🧠 YouTube Brain - The Knowledge Hub

**Location:** `docs/📁 YouTube Brain/`

This folder contains everything about creating high-performing YouTube videos. It's organized into:

### 1. Processed_Notes/ - Refined Knowledge
**Location:** `docs/📁 YouTube Brain/📂 Processed_Notes/`

Curated, actionable notes organized by topic:

| Category | Files |
|----------|-------|
| **Scripting** | `5-Step Scriptwriting.md`, `Scripting Framework/`, `Viral Script Formula.md`, `Kill Script Framework.md` |
| **Thumbnails** | `Aprilynne – Thumbnail Cheat Sheet.md`, `Top 100 Thumbnails.md`, `@isaacverse thumbnail guide.md` |
| **Strategy** | `Amplify YouTube Master Class.md`, `Raffiti Channel Blueprint.md`, `Learn by Leo – YouTube Idea System.md` |
| **Workflow** | `Phase 1.md` through `Phase 4.md`, `Research.md`, `Repurposing.md`, `Outlier.md` |
| **Summaries** | `All-in-One Comprehensive Guide.md`, `Intro.md`, `Optimal YouTube Scripts.md` |

**Key Files to Know:**
- `Workflow/Phase 1.md` - Strategy & ideation
- `Workflow/Phase 2.md` - Title & thumbnail packaging
- `Workflow/Phase 3.md` - Script writing
- `Workflow/Phase 4.md` - Production & editing
- `Scripting Framework/Scripting Framework.md` - Core scripting methodology

### 2. Raw_Docs/ - Source Materials
**Location:** `docs/📁 YouTube Brain/📂 Raw_Docs/`

Original PDFs, videos, and documents that haven't been fully processed:
- `Scripting/` - PDFs about script writing
- `Jon Youshaei_s YouTube Growth Hack Pack/` - Templates and playbooks
- `Notion Jottings/` - Exported notes from Notion

### 3. 01-Prompt/ - Manual Prompts
**Location:** `docs/📁 YouTube Brain/📝 01-Prompt/`

Prompts designed for manual use in external tools (like Gemini):

| Prompt | Purpose |
|--------|---------|
| `Video QA Prompt.md` | Analyze uploaded YouTube videos for quality feedback |
| `Title Thumbnail Picker Prompt.md` | Choose between title/thumbnail options |
| `Transcription Extraction Prompt.md` | Extract and analyze video transcriptions |
| `Shorts Bridge Protocol.md` | Create Shorts from long-form content |
| `n8n/` - Automation prompts for n8n workflows |

**Note:** The `Video QA Prompt` is actively used with gemini.google.com because it can watch videos without API costs.

---

## 🤖 .agent/workflows/ - The 6-Phase Pipeline

**Location:** `docs/📁 YouTube Brain/.agent/workflows/`

These are AI agent workflows that guide through the complete YouTube video creation process. They reference skills (see below) for automation.

### The Pipeline Flow:

```
┌─────────────────────────────────────────────────────────────────┐
│  PHASE 1: Strategy Engine      →  Find proven topics            │
│  File: youtube-phase1-strategy.md                               │
│  Sources: Processed_Notes/Workflow/Phase 1.md                   │
└──────────────────────────┬──────────────────────────────────────┘
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│  PHASE 2: Packaging Lab        →  Engineer title & thumbnail    │
│  File: youtube-phase2-packaging.md                              │
│  Sources: Processed_Notes/Workflow/Phase 2.md                   │
└──────────────────────────┬──────────────────────────────────────┘
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│  PHASE 3: Scripting Forge      →  Write retention scripts       │
│  File: youtube-phase3-scripting.md                              │
│  Sources: Processed_Notes/Workflow/Phase 3.md                   │
└──────────────────────────┬──────────────────────────────────────┘
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│  PHASE 3.5: Shorts Bridge      →  Create 6 Shorts               │
│  File: youtube-phase3.5-shorts.md                               │
└──────────────────────────┬──────────────────────────────────────┘
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│  PHASE 4: Production           →  Film, edit, polish            │
│  File: youtube-phase4-production.md                             │
│  Sources: Processed_Notes/Workflow/Phase 4.md                   │
└──────────────────────────┬──────────────────────────────────────┘
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│  PHASE 5: Repurposing          →  Distribute everywhere         │
│  File: youtube-phase5-repurposing.md                            │
│  Sources: Processed_Notes/Workflow/Repurposing.md               │
└─────────────────────────────────────────────────────────────────┘
```

### Master Orchestrator:
- `youtube-pipeline.md` - Entry point that chains all phases together

---

## 🛠️ Skills Integration

**Important:** Workflows reference skills for automation. The agent should check the skills folder dynamically - **never hardcode paths like `C:\...`**.

### Skills Used by Workflows:

| Skill | Used In | Purpose |
|-------|---------|---------|
| `youtube-pipeline` | Phase 1 | Parse YouTube Studio HTML exports |
| `google-trends` | Phase 1 | Search YouTube trends via CLI |
| `high-fidelity-extraction` | Various | Extract social media intelligence |

**How Skills Work:**
- Skills are loaded from the agent's skills folder (configured in system)
- Each skill has a `SKILL.md` file explaining its usage
- Workflows reference skills by name, not by absolute path
- The agent resolves skill paths automatically

---

## 📝 WorkflowNow/ - Raw Ideas

**Location:** `WorkflowNow/`

This is a brain dump folder for:
- Raw voice transcriptions about workflow improvements
- Experimental workflow formats
- Ideas that haven't been refined into formal workflows yet

**Status:** Currently empty, but used for dumping thoughts before they become formal workflows in `.agent/workflows/`.

---

## 🎯 Quick Reference for Agents

### When Working on YouTube Content:

1. **Start with the workflow files** in `.agent/workflows/`
2. **Reference source knowledge** in `Processed_Notes/Workflow/`
3. **Use skills** for automation (google-trends, youtube-pipeline, etc.)
4. **Check 01-Prompt/** for manual prompts if needed

### Key Workflow Files to Read:

| Task | Read This First |
|------|-----------------|
| Find video topics | `youtube-phase1-strategy.md` + `Processed_Notes/Workflow/Phase 1.md` |
| Create title/thumbnail | `youtube-phase2-packaging.md` + `Processed_Notes/Workflow/Phase 2.md` |
| Write scripts | `youtube-phase3-scripting.md` + `Processed_Notes/Workflow/Phase 3.md` |
| Create Shorts | `youtube-phase3.5-shorts.md` |
| Film & edit | `youtube-phase4-production.md` + `Processed_Notes/Workflow/Phase 4.md` |
| Distribute content | `youtube-phase5-repurposing.md` |

### Path References (Always Relative):

```
# Workflows
docs/📁 YouTube Brain/.agent/workflows/youtube-phase1-strategy.md
docs/📁 YouTube Brain/.agent/workflows/youtube-phase2-packaging.md
docs/📁 YouTube Brain/.agent/workflows/youtube-phase3-scripting.md
docs/📁 YouTube Brain/.agent/workflows/youtube-phase3.5-shorts.md
docs/📁 YouTube Brain/.agent/workflows/youtube-phase4-production.md
docs/📁 YouTube Brain/.agent/workflows/youtube-phase5-repurposing.md
docs/📁 YouTube Brain/.agent/workflows/youtube-pipeline.md

# Source Knowledge
docs/📁 YouTube Brain/📂 Processed_Notes/Workflow/Phase 1.md
docs/📁 YouTube Brain/📂 Processed_Notes/Workflow/Phase 2.md
docs/📁 YouTube Brain/📂 Processed_Notes/Workflow/Phase 3.md
docs/📁 YouTube Brain/📂 Processed_Notes/Workflow/Phase 4.md
docs/📁 YouTube Brain/📂 Processed_Notes/Workflow/Research.md
docs/📁 YouTube Brain/📂 Processed_Notes/Workflow/Repurposing.md
docs/📁 YouTube Brain/📂 Processed_Notes/Workflow/Outlier.md
docs/📁 YouTube Brain/📂 Processed_Notes/Workflow/Application.md

# Manual Prompts
docs/📁 YouTube Brain/📝 01-Prompt/Video QA Prompt.md
docs/📁 YouTube Brain/📝 01-Prompt/Title Thumbnail Picker Prompt.md
docs/📁 YouTube Brain/📝 01-Prompt/Shorts Bridge Protocol.md
```

---

## 🔍 Skills Check Protocol

Before using any skill mentioned in workflows:

1. Check if the skill is available in the agent's skill list
2. Read the skill's `SKILL.md` file for usage instructions
3. Use skill commands as documented (relative paths, not absolute)

**Example:**
- Workflow says: "Use the `google-trends` skill"
- Agent checks: Available skills list
- Agent reads: `skills/google-trends/SKILL.md`
- Agent executes: Commands as documented in the skill

---

## ⚠️ Important Notes

1. **No Hardcoded Paths:** Always use relative paths. The agent resolves paths based on its configuration.

2. **Skills Are Dynamic:** Check the skills folder at runtime. Don't assume specific paths.

3. **Workflows Reference Each Other:** Phase workflows build on previous phases. Always check prior phase outputs.

4. **Source Knowledge is Key:** The `Processed_Notes/` folder contains the refined wisdom. Workflows reference these for detailed methodology.

5. **01-Prompt is for Manual Use:** These prompts are designed for external tools (Gemini, ChatGPT web, etc.), not for agent execution.

---

*Last Updated: 2026-02-02*
*Project: AutoVId - Automated Video Creation System*
