# Coding_Guidelines.md
Project: AutoVId
Created: 2026-02-02

## Principles
- Keep core runnable with Python stdlib only.
- Use local tools (`ffmpeg`, optional `yt-dlp`, optional MediaPipe/OpenCV) before network APIs.
- Never silently call paid providers.
- Fail loudly if an OpenRouter model is not verified free.
- Make all generated artifacts land in `outputs/` by default.

## Style
- Python 3.10+ compatible type hints.
- Small modules grouped by workflow under `execution/autovid/`.
- CLI commands should print JSON summaries for automation.
