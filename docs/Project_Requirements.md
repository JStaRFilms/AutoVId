# Project_Requirements.md
Project: AutoVId
Created: 2026-02-02

## Objective
Replicate the referenced video's agentic YouTube automation workflows with a strict $0 / free-tier budget.

## Workflows
1. AI video editor: local silence removal, audio enhancement, light color grade, optional teaser.
2. Cross-niche outlier finder: free YouTube RSS + optional yt-dlp metadata, AI summaries using only free Groq/OpenRouter models, CSV export.
3. Thumbnail helper: local pose/reference matching and prompt generation without paid image APIs.

## Cost Rules
- No paid models or paid APIs.
- OpenRouter model must be currently free or end in `:free`; the app validates this before calling.
- Groq is allowed only within the user's free-tier account limits.
- Prefer local deterministic tools over LLM calls.

## Non-goals for MVP
- Paid Google Sheets automation.
- Paid scraping/enrichment APIs like TubeLab/Apify.
- Paid image generation/faceswap APIs.
- Automatic YouTube upload unless the user later provides an explicit free OAuth setup.
