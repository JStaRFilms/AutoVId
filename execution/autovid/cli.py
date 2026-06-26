from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from .llm import LLMError, choose_free_openrouter_model, resolve_config
from .thumbnail import write_thumbnail_prompt
from .video_editor import edit_video
from .youtube_free import find_outliers, read_channels, write_csv


def print_json(data: object) -> None:
    print(json.dumps(data, indent=2, ensure_ascii=False))


def cmd_cost_check(_: argparse.Namespace) -> int:
    report: dict[str, object] = {
        "goal": "$0 / free-tier only",
        "openrouter_key_present": bool(os.getenv("OPENROUTER_API_KEY")),
        "groq_key_present": bool(os.getenv("GROQ_API_KEY")),
        "paid_openrouter_models_allowed": False,
        "notes": [
            "OpenRouter models are validated against /api/v1/models and must be priced at 0 or end in :free.",
            "Groq usage is assumed to stay within your account's free developer limits.",
            "Video editing uses local FFmpeg, so it costs $0 except electricity/hardware.",
        ],
    }
    try:
        cfg = resolve_config()
        report["selected_provider"] = cfg.provider
        report["selected_model"] = cfg.model
    except LLMError as e:
        report["selected_provider_error"] = str(e)
    if os.getenv("OPENROUTER_API_KEY"):
        try:
            report["suggested_openrouter_free_model"] = choose_free_openrouter_model()
        except Exception as e:
            report["openrouter_model_lookup_error"] = str(e)
    print_json(report)
    return 0


def cmd_edit_video(args: argparse.Namespace) -> int:
    result = edit_video(
        args.input,
        args.output,
        threshold_db=args.threshold_db,
        min_silence=args.min_silence,
        padding=args.padding,
        teaser=args.teaser,
        transcript_cuts=args.transcript_cuts,
    )
    print_json(result)
    return 0


def cmd_find_outliers(args: argparse.Namespace) -> int:
    channels = args.channels or []
    if args.channels_file:
        channels.extend(read_channels(args.channels_file))
    if not channels:
        raise SystemExit("Provide --channel at least once or --channels-file.")
    ideas = find_outliers(
        channels,
        per_channel=args.per_channel,
        top=args.top,
        enrich=not args.no_ytdlp,
        no_ai=args.no_ai,
    )
    write_csv(ideas, args.output)
    print_json({"count": len(ideas), "output": args.output, "warning": "View counts require yt-dlp. Without it, score is recency-only."})
    return 0


def cmd_thumbnail_prompt(args: argparse.Namespace) -> int:
    result = write_thumbnail_prompt(args.target, args.refs_dir, args.output, title_text=args.title_text or "")
    print_json(result)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="autovid", description="AutoVId $0/free-tier YouTube workflow toolkit")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("cost-check", help="Verify configured provider/model stays on free tier")
    p.set_defaults(func=cmd_cost_check)

    p = sub.add_parser("edit-video", help="Remove silences and locally enhance a talking-head video")
    p.add_argument("input")
    p.add_argument("output")
    p.add_argument("--threshold-db", default="-35dB", help="FFmpeg silencedetect threshold, e.g. -35dB")
    p.add_argument("--min-silence", type=float, default=0.5, help="Minimum silence duration to cut")
    p.add_argument("--padding", type=float, default=0.12, help="Speech padding kept around cuts")
    p.add_argument("--teaser", help="Optional local teaser clip prepended to the render")
    p.add_argument("--transcript-cuts", help="Optional JSON bad-take intervals: [{start,end}]")
    p.set_defaults(func=cmd_edit_video)

    p = sub.add_parser("find-outliers", help="Find YouTube outlier candidates from free RSS/yt-dlp metadata")
    p.add_argument("--channel", dest="channels", action="append", help="YouTube channel id, channel URL, or @handle URL. Repeatable.")
    p.add_argument("--channels-file", help="Text file with one channel id/url per line")
    p.add_argument("--per-channel", type=int, default=10)
    p.add_argument("--top", type=int, default=25)
    p.add_argument("--output", default="outputs/outliers.csv")
    p.add_argument("--no-ytdlp", action="store_true", help="Skip yt-dlp metadata enrichment")
    p.add_argument("--no-ai", action="store_true", help="Do not call Groq/OpenRouter; use rule-based summaries")
    p.set_defaults(func=cmd_find_outliers)

    p = sub.add_parser("thumbnail-prompt", help="Match face pose references and write a free-tool image prompt")
    p.add_argument("target", help="Thumbnail/reference image to replicate")
    p.add_argument("refs_dir", help="Directory of creator face reference images")
    p.add_argument("--title-text", default="", help="New thumbnail text to request")
    p.add_argument("--output", default="outputs/thumbnail_prompt.txt")
    p.set_defaults(func=cmd_thumbnail_prompt)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args) or 0)
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
