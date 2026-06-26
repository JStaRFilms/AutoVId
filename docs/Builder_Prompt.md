# Builder_Prompt.md
Project: AutoVId
Created: 2026-02-02

You are building AutoVId, a $0 clone of three agentic YouTube workflows from the reference video.

Hard constraints:
- No paid APIs.
- Allowed keys: Groq and OpenRouter only, and only free/free-tier models.
- Prefer local deterministic execution over LLM reasoning.
- Keep the DOE layout: `directives/`, `execution/`, `outputs/`, `data/`.

Current MVP commands:
- `python autovid.py cost-check`
- `python autovid.py edit-video ...`
- `python autovid.py find-outliers ...`
- `python autovid.py thumbnail-prompt ...`
