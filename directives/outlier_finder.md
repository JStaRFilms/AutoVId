# Directive: Cross-Niche Outlier Finder ($0 Version)

## Goal
Find promising YouTube ideas from adjacent channels without TubeLab/Apify/paid scraping.

## Free Stack
- YouTube RSS feeds for recent videos from known channels.
- Optional local `yt-dlp` for public metadata like views.
- Groq or OpenRouter free models for summaries/title variants.
- CSV output instead of Google Sheets API by default. Import the CSV into Sheets manually for $0.

## Command
```bash
python autovid.py find-outliers --channels-file data/channels.txt --top 50 --output outputs/outliers.csv
```

## Scoring
If views are available through `yt-dlp`:
```text
outlier_score = (video_views / average_views_for_channel_sample) * recency_boost
```
If view data is unavailable, AutoVId clearly falls back to a recency-only score.

## Channel Input
Use one per line:
```text
UCxxxxxxxxxxxxxxxxxxxxxx
https://www.youtube.com/@SomeHandle
https://www.youtube.com/channel/UCxxxxxxxxxxxxxxxxxxxxxx
```

## $0 Rule
- Do not add paid enrichment APIs.
- Do not use OpenRouter models unless their current pricing is zero or the model id ends in `:free`.
