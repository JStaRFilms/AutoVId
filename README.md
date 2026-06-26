# AutoVId — $0 YouTube Agentic Workflow Clone

This repo replicates the video's three workflows in the cheapest practical way:

1. **AI Video Editor** — local FFmpeg silence cutting, audio normalization, light color grade.
2. **Cross-Niche Outlier Finder** — free YouTube RSS + optional `yt-dlp`, CSV output, free Groq/OpenRouter summaries.
3. **Thumbnail Helper** — local/free face-pose reference matching + prompt generation.

## Why this is $0

- Core code uses Python stdlib only.
- Video processing uses your local `ffmpeg`.
- OpenRouter calls are blocked unless the selected model is currently free / `:free`.
- Groq calls use your Groq key and should stay within Groq free-tier limits.
- No TubeLab, Apify, Replicate, Gemini image API, ElevenLabs, or paid Google Sheets automation.

## Quick Start

```bash
python autovid.py cost-check
```

Optional helpers:

```bash
python -m pip install -r requirements-optional.txt
```

> If optional install fails on a new Python version, install only `yt-dlp` first. Core AutoVId still works without the optional packages.

## Environment

Set either or both keys if you want AI summaries/title variants:

```bash
# Windows Git Bash examples
export OPENROUTER_API_KEY="..."
export GROQ_API_KEY="..."
```

Optional overrides:

```bash
export AUTOVID_LLM_PROVIDER="auto"      # auto|openrouter|groq|none
export AUTOVID_MODEL="qwen/....:free"   # OpenRouter must be free
export GROQ_MODEL="llama-3.1-8b-instant"
```

## 1) Edit a video

```bash
python autovid.py edit-video raw/input.mp4 outputs/edited.mp4 --min-silence 0.5 --threshold-db -35dB
```

Optional bad-take removal:

```bash
python autovid.py edit-video raw/input.mp4 outputs/edited.mp4 --transcript-cuts data/cuts.json
```

`data/cuts.json`:

```json
[{"start": 42.1, "end": 58.7}]
```

## 2) Find outlier ideas

Create `data/channels.txt`:

```text
UCxxxxxxxxxxxxxxxxxxxxxx
https://www.youtube.com/@SomeHandle
```

Run:

```bash
python autovid.py find-outliers --channels-file data/channels.txt --top 50 --output outputs/outliers.csv
```

Use `--no-ai` to avoid all LLM calls:

```bash
python autovid.py find-outliers --channels-file data/channels.txt --top 50 --no-ai
```

## 3) Thumbnail prompt workflow

Put your face reference images in `data/my_face_refs/`. Use filename hints if MediaPipe is not installed:

```text
me_front.jpg
me_left.jpg
me_right.jpg
me_up.jpg
me_down.jpg
```

Run:

```bash
python autovid.py thumbnail-prompt target_thumbnail.jpg data/my_face_refs --title-text "How I Make Agent Flows"
```

## DOE Layout

The repo follows the video's Directives / Orchestration / Execution idea:

- `directives/` — durable workflow instructions.
- `execution/autovid/` — Python tools that do deterministic work.
- `outputs/` — generated artifacts.
- `data/` — local inputs like channels, refs, and cuts.

## Honest limits

- A perfect clone of the paid workflow is not possible for guaranteed $0 because image generation, high-quality face swap, some scraping APIs, and cloud upload automation often cost money or have quotas.
- This version prioritizes local deterministic tooling and only uses your existing free keys when configured.
