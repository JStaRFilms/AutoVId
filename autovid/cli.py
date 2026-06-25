from __future__ import annotations

import argparse
from pathlib import Path

from autovid.ask import translate_request
from autovid.errors import AutoVidError
from autovid.jsonio import print_json, write_json
from autovid.pipeline import (
    artifact_path,
    load_edit_plan_from_artifact,
    run_export_stage,
    run_pipeline,
    run_plan_stage,
    run_sync_stage,
    run_transcription_stage,
)
from autovid.project import discover_project


def _emit_result(payload: dict, *, json_mode: bool, output_file: str | None) -> None:
    if output_file:
        write_json(Path(output_file).resolve(), payload)
    if json_mode:
        print_json(payload)
    else:
        if payload.get("success") is False:
            print(f"AutoVid failed at stage '{payload.get('stage')}'.")
        else:
            print(f"AutoVid completed '{payload.get('command')}'.")
        for key, value in payload.get("artifacts", {}).items():
            print(f"{key}: {value}")


def _common_parser(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--project", default=".", help="Path to the AutoVid project root")
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON to stdout")
    parser.add_argument("--output-file", help="Optional JSON file for the command result")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="AutoVid CLI-first rebuild runtime")
    subparsers = parser.add_subparsers(dest="command", required=True)

    run_parser = subparsers.add_parser("run", help="Run the full AutoVid pipeline")
    _common_parser(run_parser)
    run_parser.add_argument("--sync-offset", type=float, help="Explicit sync offset override")
    run_parser.add_argument("--video-only", action="store_true", help="Use onboard audio instead of external audio")
    run_parser.add_argument("--export", choices=["mp4", "xml", "both"], default="both")
    run_parser.add_argument("--screen-mode", choices=["suggest", "apply", "off"])

    sync_parser = subparsers.add_parser("sync", help="Run project sync only")
    _common_parser(sync_parser)
    sync_parser.add_argument("--sync-offset", type=float, help="Explicit sync offset override")
    sync_parser.add_argument("--video-only", action="store_true", help="Use onboard audio instead of external audio")

    transcribe_parser = subparsers.add_parser("transcribe", help="Run sync plus transcription")
    _common_parser(transcribe_parser)
    transcribe_parser.add_argument("--sync-offset", type=float, help="Explicit sync offset override")
    transcribe_parser.add_argument("--video-only", action="store_true", help="Use onboard audio instead of external audio")

    plan_parser = subparsers.add_parser("plan", help="Run sync, transcription, and edit planning")
    _common_parser(plan_parser)
    plan_parser.add_argument("--sync-offset", type=float, help="Explicit sync offset override")
    plan_parser.add_argument("--video-only", action="store_true", help="Use onboard audio instead of external audio")
    plan_parser.add_argument("--screen-mode", choices=["suggest", "apply", "off"])

    export_parser = subparsers.add_parser("export", help="Export MP4 and/or XML from edit_plan.json")
    _common_parser(export_parser)
    export_parser.add_argument("--format", choices=["mp4", "xml", "both"], default="both")

    ask_parser = subparsers.add_parser("ask", help="Translate a natural language request into an AutoVid command")
    _common_parser(ask_parser)
    ask_parser.add_argument("request", help='Natural language request, for example: autovid ask "run project video-only"')

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.command == "ask":
        translation = translate_request(args.request)
        payload = {"success": True, "command": "ask", "translation": translation, "artifacts": {}}
        _emit_result(payload, json_mode=args.json, output_file=args.output_file)
        return 0

    try:
        video_only = bool(getattr(args, "video_only", False))
        context = discover_project(args.project, video_only=video_only)

        if args.command == "run":
            report = run_pipeline(
                context,
                sync_offset=args.sync_offset,
                video_only=args.video_only,
                export_format=args.export,
                screen_mode=args.screen_mode,
            )
            payload = {
                "success": report.success,
                "command": "run",
                "stage": report.stage,
                "artifacts": report.artifacts,
                "warnings": report.warnings,
                "error": report.error,
            }
            _emit_result(payload, json_mode=args.json, output_file=args.output_file)
            return 0 if report.success else 1

        if args.command == "sync":
            parsed_script, sync_report = run_sync_stage(context, sync_offset=args.sync_offset, video_only=args.video_only)
            payload = {
                "success": True,
                "command": "sync",
                "stage": "sync",
                "artifacts": {
                    "parsed_script": str(artifact_path(context, "parsed_script.json")),
                    "sync_report": str(artifact_path(context, "sync_report.json")),
                },
                "warnings": parsed_script.warnings + sync_report.warnings,
            }
            _emit_result(payload, json_mode=args.json, output_file=args.output_file)
            return 0

        if args.command == "transcribe":
            parsed_script, sync_report = run_sync_stage(context, sync_offset=args.sync_offset, video_only=args.video_only)
            transcript_report = run_transcription_stage(context, sync_report)
            payload = {
                "success": True,
                "command": "transcribe",
                "stage": "transcribe",
                "artifacts": {
                    "parsed_script": str(artifact_path(context, "parsed_script.json")),
                    "sync_report": str(artifact_path(context, "sync_report.json")),
                    "transcript": str(artifact_path(context, "transcript.json")),
                },
                "warnings": parsed_script.warnings + sync_report.warnings + transcript_report.warnings,
            }
            _emit_result(payload, json_mode=args.json, output_file=args.output_file)
            return 0

        if args.command == "plan":
            parsed_script, sync_report = run_sync_stage(context, sync_offset=args.sync_offset, video_only=args.video_only)
            transcript_report = run_transcription_stage(context, sync_report)
            section_map, screen_report, edit_plan = run_plan_stage(
                context,
                parsed_script,
                sync_report,
                transcript_report,
                screen_mode=args.screen_mode,
            )
            payload = {
                "success": True,
                "command": "plan",
                "stage": "plan",
                "artifacts": {
                    "parsed_script": str(artifact_path(context, "parsed_script.json")),
                    "sync_report": str(artifact_path(context, "sync_report.json")),
                    "transcript": str(artifact_path(context, "transcript.json")),
                    "section_map": str(artifact_path(context, "section_map.json")),
                    "screen_inference_report": str(artifact_path(context, "screen_inference_report.json")),
                    "edit_plan": str(artifact_path(context, "edit_plan.json")),
                },
                "warnings": parsed_script.warnings + sync_report.warnings + transcript_report.warnings + section_map.warnings + screen_report.warnings + edit_plan.warnings,
            }
            _emit_result(payload, json_mode=args.json, output_file=args.output_file)
            return 0

        if args.command == "export":
            edit_plan = load_edit_plan_from_artifact(context)
            outputs = run_export_stage(context, edit_plan, args.format)
            payload = {
                "success": True,
                "command": "export",
                "stage": "export",
                "artifacts": outputs,
                "warnings": [],
            }
            _emit_result(payload, json_mode=args.json, output_file=args.output_file)
            return 0
    except AutoVidError as error:
        payload = {
            "success": False,
            "command": args.command,
            "stage": error.stage,
            "artifacts": {},
            "warnings": [],
            "error": error.to_dict(),
        }
        _emit_result(payload, json_mode=args.json, output_file=args.output_file)
        return 1

    parser.error(f"Unsupported command: {args.command}")
    return 2
