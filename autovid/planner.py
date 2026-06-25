from __future__ import annotations

from pathlib import Path

from autovid.errors import AutoVidError
from autovid.jsonio import to_data
from autovid.llm import request_json_plan
from autovid.models import (
    EditPlan,
    EditSectionSelection,
    MediaAsset,
    ParsedScript,
    ProjectContext,
    ScreenInferenceReport,
    ScreenSuggestion,
    SectionMapEntry,
    SectionMapReport,
    SyncEntry,
    SyncReport,
    TimelineClip,
    TimelineSource,
    VoiceCommandHit,
)
from autovid.screen import resolve_screen_asset


def _clip_media_type(path: Path) -> str:
    return "image" if path.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"} else "video"


def _build_prompt(parsed_script: ParsedScript, section_map: SectionMapReport, screen_report: ScreenInferenceReport) -> tuple[str, str]:
    section_payload = []
    for entry in section_map.entries:
        section_payload.append(
            {
                "section_id": entry.section_id,
                "heading": entry.heading,
                "spoken_text": entry.spoken_text,
                "candidates": [
                    {
                        "candidate_id": candidate.candidate_id,
                        "clip_id": candidate.clip_id,
                        "start_seconds": round(candidate.start_seconds, 3),
                        "end_seconds": round(candidate.end_seconds, 3),
                        "score": round(candidate.score, 4),
                        "text_excerpt": candidate.text_excerpt,
                    }
                    for candidate in entry.candidates
                ],
            }
        )

    inferred_suggestions = [
        {
            "suggestion_id": suggestion.suggestion_id,
            "section_id": suggestion.section_id,
            "asset_id": suggestion.asset_id,
            "hint": suggestion.hint,
            "confidence": round(suggestion.confidence, 3),
        }
        for suggestion in screen_report.suggestions
        if suggestion.source == "inferred" and suggestion.resolved
    ]

    system_prompt = (
        "You are AutoVid's edit planner. Respond with JSON only. "
        "Select exactly one candidate_id per section. "
        "Only use inferred_screen_suggestion_id values that are provided for the same section or null."
    )
    user_prompt = str(
        {
            "title": parsed_script.title,
            "sections": section_payload,
            "inferred_screen_suggestions": inferred_suggestions,
            "response_schema": {
                "selections": [
                    {
                        "section_id": "string",
                        "candidate_id": "string",
                        "action": "keep",
                        "trim_start_seconds": 0.0,
                        "trim_end_seconds": 0.0,
                        "reason": "string",
                        "inferred_screen_suggestion_id": "string|null",
                    }
                ]
            },
        }
    )
    return system_prompt, user_prompt


def _proposal_lookup(section_map: SectionMapReport) -> tuple[dict[str, SectionMapEntry], dict[str, dict]]:
    section_lookup = {entry.section_id: entry for entry in section_map.entries}
    candidate_lookup: dict[str, dict] = {}
    for entry in section_map.entries:
        for candidate in entry.candidates:
            candidate_lookup[candidate.candidate_id] = {"entry": entry, "candidate": candidate}
    return section_lookup, candidate_lookup


def _validate_proposal(proposal: dict, section_map: SectionMapReport, screen_report: ScreenInferenceReport) -> list[EditSectionSelection]:
    if not isinstance(proposal, dict) or not isinstance(proposal.get("selections"), list):
        raise AutoVidError("plan", "Planner response must contain a selections array")

    section_lookup, candidate_lookup = _proposal_lookup(section_map)
    inferred_lookup = {
        suggestion.suggestion_id: suggestion
        for suggestion in screen_report.suggestions
        if suggestion.source == "inferred" and suggestion.resolved
    }

    selections: list[EditSectionSelection] = []
    seen_sections: set[str] = set()
    for item in proposal["selections"]:
        if not isinstance(item, dict):
            raise AutoVidError("plan", "Planner selection entries must be JSON objects")
        section_id = str(item.get("section_id", ""))
        candidate_id = str(item.get("candidate_id", ""))
        action = str(item.get("action", "")).strip()
        trim_start_seconds = float(item.get("trim_start_seconds", 0.0))
        trim_end_seconds = float(item.get("trim_end_seconds", 0.0))
        reason = str(item.get("reason", "")).strip()
        screen_suggestion_id = item.get("inferred_screen_suggestion_id")

        if section_id not in section_lookup:
            raise AutoVidError("plan", "Planner referenced unknown section", {"section_id": section_id})
        if candidate_id not in candidate_lookup:
            raise AutoVidError("plan", "Planner referenced unknown candidate", {"candidate_id": candidate_id})
        if candidate_lookup[candidate_id]["entry"].section_id != section_id:
            raise AutoVidError(
                "plan",
                "Planner candidate does not belong to the referenced section",
                {"section_id": section_id, "candidate_id": candidate_id},
            )
        if action != "keep":
            raise AutoVidError("plan", "Planner referenced an unknown action", {"action": action, "section_id": section_id})
        if trim_start_seconds < 0 or trim_end_seconds < 0:
            raise AutoVidError(
                "plan",
                "Planner trim values must be non-negative",
                {"section_id": section_id, "trim_start_seconds": trim_start_seconds, "trim_end_seconds": trim_end_seconds},
            )
        candidate = candidate_lookup[candidate_id]["candidate"]
        if (candidate.end_seconds - candidate.start_seconds - trim_start_seconds - trim_end_seconds) <= 0.25:
            raise AutoVidError(
                "plan",
                "Planner trim values produce an invalid time span",
                {
                    "section_id": section_id,
                    "candidate_id": candidate_id,
                    "trim_start_seconds": trim_start_seconds,
                    "trim_end_seconds": trim_end_seconds,
                },
            )
        if not reason:
            raise AutoVidError("plan", "Planner selection is missing a reason", {"section_id": section_id})
        if screen_suggestion_id is not None:
            if screen_suggestion_id not in inferred_lookup:
                raise AutoVidError("plan", "Planner referenced unknown inferred screen suggestion", {"suggestion_id": screen_suggestion_id})
            if inferred_lookup[screen_suggestion_id].section_id != section_id:
                raise AutoVidError(
                    "plan",
                    "Planner screen suggestion does not belong to the referenced section",
                    {"section_id": section_id, "suggestion_id": screen_suggestion_id},
                )
        if section_id in seen_sections:
            raise AutoVidError("plan", "Planner selected the same section multiple times", {"section_id": section_id})
        seen_sections.add(section_id)
        selections.append(
            EditSectionSelection(
                section_id=section_id,
                candidate_id=candidate_id,
                action=action,
                trim_start_seconds=trim_start_seconds,
                trim_end_seconds=trim_end_seconds,
                reason=reason,
                inferred_screen_suggestion_id=str(screen_suggestion_id) if screen_suggestion_id else None,
            )
        )

    missing_sections = [entry.section_id for entry in section_map.entries if entry.candidates and entry.section_id not in seen_sections]
    if missing_sections:
        raise AutoVidError("plan", "Planner omitted required sections", {"section_ids": missing_sections})

    return selections


def _cut_ranges_for_voice_hits(start: float, end: float, hits: list[VoiceCommandHit]) -> list[tuple[float, float]]:
    segments = [(start, end)]
    for hit in hits:
        if hit.command not in {"remove_that", "cut"}:
            continue
        cut_start = max(start, hit.start_seconds - 0.15)
        cut_end = min(end, hit.end_seconds + 0.35)
        next_segments: list[tuple[float, float]] = []
        for seg_start, seg_end in segments:
            if cut_end <= seg_start or cut_start >= seg_end:
                next_segments.append((seg_start, seg_end))
                continue
            if cut_start > seg_start:
                next_segments.append((seg_start, cut_start))
            if cut_end < seg_end:
                next_segments.append((cut_end, seg_end))
        segments = [(seg_start, seg_end) for seg_start, seg_end in next_segments if (seg_end - seg_start) >= 0.35]
    return segments


def _voice_screen_request(
    section_entry: SectionMapEntry,
    candidate_clip_id: str,
    range_start: float,
    range_end: float,
    voice_hits: list[VoiceCommandHit],
    screen_assets: list[MediaAsset],
    context: ProjectContext,
) -> ScreenSuggestion | None:
    matching_hits = [
        hit
        for hit in voice_hits
        if hit.clip_id == candidate_clip_id and hit.command == "show_screen" and range_start <= hit.start_seconds <= range_end
    ]
    if not matching_hits:
        return None
    hit = matching_hits[0]
    asset, score = resolve_screen_asset(section_entry.heading + " " + section_entry.spoken_text, screen_assets, 0.0)
    return ScreenSuggestion(
        suggestion_id=f"{section_entry.section_id}-voice-screen",
        section_id=section_entry.section_id,
        source="voice_command",
        reason=f'Voice command "{hit.transcript_text}"',
        hint=section_entry.heading,
        duration_seconds=context.config.screen.default_duration_seconds,
        confidence=max(score, 0.5 if asset else 0.0),
        asset_id=asset.asset_id if asset else None,
        asset_path=asset.path if asset else None,
        resolved=asset is not None,
    )


def _split_for_screen(
    section_id: str,
    sync_entry: SyncEntry,
    seg_start: float,
    seg_end: float,
    screen_suggestion: ScreenSuggestion | None,
    timeline_start: float,
) -> tuple[list[TimelineClip], float, list[str]]:
    duration = seg_end - seg_start
    warnings: list[str] = []
    clips: list[TimelineClip] = []

    if screen_suggestion is None or not screen_suggestion.resolved or duration < 1.25:
        if screen_suggestion is not None and not screen_suggestion.resolved:
            warnings.append(f"Screen request for {section_id} could not be resolved and was left out of the timeline.")
        clips.append(
            TimelineClip(
                clip_id=f"{section_id}-a-roll-{int(timeline_start * 1000)}",
                section_id=section_id,
                clip_kind="a_roll",
                timeline_start_seconds=timeline_start,
                duration_seconds=duration,
                note="A-roll section clip",
                video_source=TimelineSource(path=sync_entry.synced_video_path, start_seconds=seg_start, media_type="video"),
                audio_source=TimelineSource(path=sync_entry.synced_video_path, start_seconds=seg_start, media_type="audio"),
            )
        )
        return clips, timeline_start + duration, warnings

    pre_roll = min(0.75, max(0.25, duration * 0.25))
    available_for_screen = duration - pre_roll - 0.25
    screen_duration = min(screen_suggestion.duration_seconds, max(0.5, available_for_screen))
    post_roll = duration - pre_roll - screen_duration

    if pre_roll > 0:
        clips.append(
            TimelineClip(
                clip_id=f"{section_id}-a-roll-pre-{int(timeline_start * 1000)}",
                section_id=section_id,
                clip_kind="a_roll",
                timeline_start_seconds=timeline_start,
                duration_seconds=pre_roll,
                note="A-roll before screen insert",
                video_source=TimelineSource(path=sync_entry.synced_video_path, start_seconds=seg_start, media_type="video"),
                audio_source=TimelineSource(path=sync_entry.synced_video_path, start_seconds=seg_start, media_type="audio"),
            )
        )
        timeline_start += pre_roll

    clips.append(
        TimelineClip(
            clip_id=f"{section_id}-screen-{int(timeline_start * 1000)}",
            section_id=section_id,
            clip_kind="screen",
            timeline_start_seconds=timeline_start,
            duration_seconds=screen_duration,
            note=screen_suggestion.reason,
            video_source=TimelineSource(
                path=Path(screen_suggestion.asset_path),
                start_seconds=0.0,
                asset_id=screen_suggestion.asset_id,
                media_type=_clip_media_type(Path(screen_suggestion.asset_path)),
            ),
            audio_source=TimelineSource(path=sync_entry.synced_video_path, start_seconds=seg_start + pre_roll, media_type="audio"),
        )
    )
    timeline_start += screen_duration

    if post_roll >= 0.25:
        clips.append(
            TimelineClip(
                clip_id=f"{section_id}-a-roll-post-{int(timeline_start * 1000)}",
                section_id=section_id,
                clip_kind="a_roll",
                timeline_start_seconds=timeline_start,
                duration_seconds=post_roll,
                note="A-roll after screen insert",
                video_source=TimelineSource(path=sync_entry.synced_video_path, start_seconds=seg_end - post_roll, media_type="video"),
                audio_source=TimelineSource(path=sync_entry.synced_video_path, start_seconds=seg_end - post_roll, media_type="audio"),
            )
        )
        timeline_start += post_roll

    return clips, timeline_start, warnings


def create_edit_plan(
    context: ProjectContext,
    parsed_script: ParsedScript,
    section_map: SectionMapReport,
    screen_report: ScreenInferenceReport,
    sync_report: SyncReport,
    voice_hits: list[VoiceCommandHit],
) -> EditPlan:
    missing_candidates = [entry.section_id for entry in section_map.entries if not entry.candidates]
    if missing_candidates:
        raise AutoVidError("plan", "One or more sections have no valid transcript candidates", {"section_ids": missing_candidates})

    system_prompt, user_prompt = _build_prompt(parsed_script, section_map, screen_report)
    proposal = request_json_plan(system_prompt, user_prompt, context.config.llm)
    selections = _validate_proposal(proposal, section_map, screen_report)

    sync_lookup = {entry.clip_id: entry for entry in sync_report.entries}
    _, candidate_lookup = _proposal_lookup(section_map)
    inferred_lookup = {item.suggestion_id: item for item in screen_report.suggestions if item.source == "inferred"}
    explicit_lookup: dict[str, list[ScreenSuggestion]] = {}
    for suggestion in screen_report.suggestions:
        if suggestion.source == "explicit_marker":
            explicit_lookup.setdefault(suggestion.section_id, []).append(suggestion)

    warnings = list(section_map.warnings) + list(screen_report.warnings)
    timeline: list[TimelineClip] = []
    timeline_start = 0.0

    for selection in selections:
        candidate = candidate_lookup[selection.candidate_id]["candidate"]
        entry = candidate_lookup[selection.candidate_id]["entry"]
        sync_entry = sync_lookup.get(candidate.clip_id)
        if sync_entry is None:
            raise AutoVidError("plan", "Planner selected a clip with no sync entry", {"clip_id": candidate.clip_id})

        candidate_start = candidate.start_seconds + selection.trim_start_seconds
        candidate_end = candidate.end_seconds - selection.trim_end_seconds

        hits_in_range = [
            hit
            for hit in voice_hits
            if hit.clip_id == candidate.clip_id and candidate_start <= hit.start_seconds <= candidate_end
        ]
        segments = _cut_ranges_for_voice_hits(candidate_start, candidate_end, hits_in_range)
        if not segments:
            warnings.append(f"Voice commands removed the entire candidate span for {selection.section_id}; using original range instead.")
            segments = [(candidate_start, candidate_end)]

        screen_request = next((item for item in explicit_lookup.get(selection.section_id, []) if item.resolved), None)
        if screen_request is None:
            screen_request = _voice_screen_request(entry, candidate.clip_id, candidate_start, candidate_end, voice_hits, context.screen_assets, context)
        if screen_request is None and context.config.screen.mode == "apply" and selection.inferred_screen_suggestion_id:
            screen_request = inferred_lookup.get(selection.inferred_screen_suggestion_id)

        for index, (seg_start, seg_end) in enumerate(segments):
            active_screen = screen_request if index == 0 else None
            clips, timeline_start, clip_warnings = _split_for_screen(selection.section_id, sync_entry, seg_start, seg_end, active_screen, timeline_start)
            timeline.extend(clips)
            warnings.extend(clip_warnings)

    metadata = {
        "title": parsed_script.title,
        "fps": context.config.output.fps,
        "resolution": context.config.output.resolution,
        "screen_mode": context.config.screen.mode,
        "timeline_boundaries": [
            {
                "clip_id": clip.clip_id,
                "section_id": clip.section_id,
                "clip_kind": clip.clip_kind,
                "timeline_start_seconds": round(clip.timeline_start_seconds, 3),
                "duration_seconds": round(clip.duration_seconds, 3),
            }
            for clip in timeline
        ],
    }
    return EditPlan(selections=selections, timeline=timeline, warnings=warnings, metadata=metadata)


def load_edit_plan(data: dict) -> dict:
    if not isinstance(data, dict) or not isinstance(data.get("timeline"), list):
        raise AutoVidError("export", "Invalid edit plan format")
    return data


def edit_plan_to_dict(plan: EditPlan) -> dict:
    return to_data(plan)
