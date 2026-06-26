# Directive: Thumbnail Generator ($0 Version)

## Goal
Replicate the useful part of the video's thumbnail workflow while staying at $0.

## Free Stack
- Optional local MediaPipe/OpenCV to estimate face yaw/pitch.
- Filename fallback if local pose packages are unavailable:
  - `me_front.jpg`, `me_left.jpg`, `me_right.jpg`, `me_up.jpg`, `me_down.jpg`.
- Writes a prompt for free/local/manual image tools instead of calling paid image APIs.

## Command
```bash
python autovid.py thumbnail-prompt target_thumbnail.jpg data/my_face_refs --title-text "How I Make Agent Flows"
```

## What It Does
1. Estimates the target face pose.
2. Scores your reference selfies by pose distance.
3. Writes `outputs/thumbnail_prompt.txt` with the closest refs and a precise face-swap/composition prompt.

## Limitation
True high-quality face swapping/image generation cannot be guaranteed at $0 through only Groq/OpenRouter text keys. This module prepares the best possible free workflow artifact without silently introducing paid image costs.
