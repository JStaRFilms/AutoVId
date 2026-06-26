# Directive: AI Video Editor ($0 Version)

## Goal
Turn a raw talking-head recording into a tighter edit without paid APIs.

## Free Stack
- Local `ffmpeg` / `ffprobe` for all media processing.
- No paid video APIs.
- Optional transcript cut markers if a free transcription pass produces timestamps.

## Command
```bash
python autovid.py edit-video raw/input.mp4 outputs/edited.mp4 --min-silence 0.5 --threshold-db -35dB
```

## What It Does
1. Detects silence gaps with FFmpeg `silencedetect`.
2. Builds speech intervals with small padding around cuts.
3. Optionally subtracts bad-take intervals from a JSON file.
4. Renders clips with local audio loudness normalization and light color grading.
5. Concatenates the final render, optionally with a local teaser clip.

## Bad Take JSON Format
```json
[
  {"start": 42.1, "end": 58.7}
]
```

## Limitations
- Automatic `cut cut` word detection requires word timestamps. That is intentionally not forced because free transcription limits vary.
- Start with copies of videos until you trust the settings.
