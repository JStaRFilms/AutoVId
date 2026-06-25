from __future__ import annotations

from pathlib import Path

from autovid.alignment import align_sections
from autovid.errors import AutoVidError
from autovid.exporters.ffmpeg import export_mp4
from autovid.exporters.resolve_xml import export_resolve_xml
from autovid.jsonio import read_json, to_data, write_json
from autovid.models import EditPlan, ParsedScript, ProjectContext, RunReport, ScreenInferenceReport, SectionMapReport, SyncReport, TranscriptReport
from autovid.planner import create_edit_plan, edit_plan_to_dict, load_edit_plan
from autovid.screen import build_screen_report
from autovid.script_spec import parse_script
from autovid.sync import sync_project
from autovid.transcription import transcribe_sync_report
from autovid.voice import detect_voice_commands


def artifact_path(context: ProjectContext, filename: str) -> Path:
    return context.artifacts_dir / filename


def run_sync_stage(context: ProjectContext, *, sync_offset: float | None, video_only: bool) -> tuple[ParsedScript, SyncReport]:
    parsed_script = parse_script(context.script_path)
    write_json(artifact_path(context, "parsed_script.json"), parsed_script)
    sync_report = sync_project(context, parsed_script, sync_offset=sync_offset, video_only=video_only)
    write_json(artifact_path(context, "sync_report.json"), sync_report)
    return parsed_script, sync_report


def run_transcription_stage(context: ProjectContext, sync_report: SyncReport) -> TranscriptReport:
    transcript_report = transcribe_sync_report(context, sync_report)
    write_json(artifact_path(context, "transcript.json"), transcript_report)
    return transcript_report


def run_plan_stage(
    context: ProjectContext,
    parsed_script: ParsedScript,
    sync_report: SyncReport,
    transcript_report: TranscriptReport,
    *,
    screen_mode: str | None = None,
) -> tuple[SectionMapReport, ScreenInferenceReport, EditPlan]:
    if screen_mode is not None:
        context.config.screen.mode = screen_mode  # type: ignore[assignment]
    section_map = align_sections(
        parsed_script,
        transcript_report,
        threshold=context.config.section_match_threshold,
        max_candidates=context.config.max_candidates_per_section,
    )
    write_json(artifact_path(context, "section_map.json"), section_map)
    screen_report = build_screen_report(parsed_script, section_map, context.screen_assets, context.config.screen)
    write_json(artifact_path(context, "screen_inference_report.json"), screen_report)
    voice_hits = detect_voice_commands(transcript_report)
    write_json(artifact_path(context, "voice_commands.json"), voice_hits)
    edit_plan = create_edit_plan(context, parsed_script, section_map, screen_report, sync_report, voice_hits)
    write_json(artifact_path(context, "edit_plan.json"), edit_plan_to_dict(edit_plan))
    return section_map, screen_report, edit_plan


def run_export_stage(context: ProjectContext, edit_plan: EditPlan | dict, export_format: str) -> dict[str, str]:
    plan_data = edit_plan_to_dict(edit_plan) if isinstance(edit_plan, EditPlan) else load_edit_plan(edit_plan)
    outputs: dict[str, str] = {}
    if export_format in {"mp4", "both"}:
        mp4_path = export_mp4(plan_data, artifact_path(context, "final.mp4"), to_data(context.config.output), context.artifacts_dir)
        outputs["mp4"] = str(mp4_path)
    if export_format in {"xml", "both"}:
        xml_path = export_resolve_xml(
            plan_data,
            artifact_path(context, "resolve_timeline.xml"),
            project_name=context.root.name,
            fps=context.config.output.fps,
        )
        outputs["xml"] = str(xml_path)
    return outputs


def load_edit_plan_from_artifact(context: ProjectContext) -> dict:
    edit_plan_path = artifact_path(context, "edit_plan.json")
    if not edit_plan_path.exists():
        raise AutoVidError("export", "Missing edit_plan.json. Run autovid plan or autovid run first.")
    return load_edit_plan(read_json(edit_plan_path))


def run_pipeline(
    context: ProjectContext,
    *,
    sync_offset: float | None,
    video_only: bool,
    export_format: str,
    screen_mode: str | None,
) -> RunReport:
    artifacts: dict[str, str] = {}
    warnings: list[str] = []
    try:
        parsed_script, sync_report = run_sync_stage(context, sync_offset=sync_offset, video_only=video_only)
        artifacts["parsed_script"] = str(artifact_path(context, "parsed_script.json"))
        artifacts["sync_report"] = str(artifact_path(context, "sync_report.json"))

        transcript_report = run_transcription_stage(context, sync_report)
        artifacts["transcript"] = str(artifact_path(context, "transcript.json"))

        section_map, screen_report, edit_plan = run_plan_stage(
            context,
            parsed_script,
            sync_report,
            transcript_report,
            screen_mode=screen_mode,
        )
        artifacts["section_map"] = str(artifact_path(context, "section_map.json"))
        artifacts["screen_inference_report"] = str(artifact_path(context, "screen_inference_report.json"))
        artifacts["edit_plan"] = str(artifact_path(context, "edit_plan.json"))

        warnings.extend(parsed_script.warnings)
        warnings.extend(sync_report.warnings)
        warnings.extend(transcript_report.warnings)
        warnings.extend(section_map.warnings)
        warnings.extend(screen_report.warnings)
        warnings.extend(edit_plan.warnings)

        export_outputs = run_export_stage(context, edit_plan, export_format)
        artifacts.update(export_outputs)

        report = RunReport(command="run", success=True, stage="complete", artifacts=artifacts, warnings=warnings)
        write_json(artifact_path(context, "run_report.json"), report)
        return report
    except AutoVidError as error:
        report = RunReport(command="run", success=False, stage=error.stage, artifacts=artifacts, warnings=warnings, error=error.to_dict())
        write_json(artifact_path(context, "run_report.json"), report)
        return report
