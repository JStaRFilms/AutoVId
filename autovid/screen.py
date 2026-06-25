from __future__ import annotations

import string

from autovid.models import MediaAsset, ParsedScript, ScreenConfig, ScreenInferenceReport, ScreenSuggestion, SectionMapReport
from autovid.script_spec import section_spoken_text


def _tokenize(value: str) -> list[str]:
    return [item.strip(string.punctuation).lower() for item in value.split() if item.strip(string.punctuation)]


def resolve_screen_asset(hint: str, screen_assets: list[MediaAsset], min_score: float) -> tuple[MediaAsset | None, float]:
    hint_tokens = set(_tokenize(hint))
    best_asset: MediaAsset | None = None
    best_score = 0.0

    for asset in screen_assets:
        asset_tokens = set(_tokenize(asset.stem.replace("_", " ").replace("-", " ")))
        if not asset_tokens:
            continue
        overlap = len(hint_tokens & asset_tokens) / max(len(hint_tokens | asset_tokens), 1)
        token_hit = 0.6 if hint_tokens & asset_tokens else 0.0
        exact = 1.0 if asset.stem.lower() == hint.lower() else 0.0
        contains = 0.75 if hint.lower() in asset.stem.lower() or asset.stem.lower() in hint.lower() else 0.0
        score = max(exact, contains, token_hit, overlap)
        if score > best_score:
            best_score = score
            best_asset = asset

    if best_score < min_score:
        return None, best_score
    return best_asset, best_score


def build_screen_report(
    parsed_script: ParsedScript,
    section_map: SectionMapReport,
    screen_assets: list[MediaAsset],
    screen_config: ScreenConfig,
) -> ScreenInferenceReport:
    suggestions: list[ScreenSuggestion] = []
    warnings: list[str] = []
    section_lookup = {entry.section_id: entry for entry in section_map.entries}

    for section in parsed_script.sections:
        for marker in section.screen_markers:
            asset, score = resolve_screen_asset(marker.hint, screen_assets, 0.0)
            if asset is None:
                warnings.append(f"Explicit screen marker in {section.section_id} could not be resolved: {marker.hint}")
            suggestions.append(
                ScreenSuggestion(
                    suggestion_id=f"{section.section_id}-explicit-{len(suggestions) + 1}",
                    section_id=section.section_id,
                    source="explicit_marker",
                    reason=marker.note or "Explicit screen marker",
                    hint=marker.hint,
                    duration_seconds=marker.duration_seconds or screen_config.default_duration_seconds,
                    confidence=max(score, 1.0 if asset is not None else 0.0),
                    asset_id=asset.asset_id if asset else None,
                    asset_path=asset.path if asset else None,
                    resolved=asset is not None,
                )
            )

        if screen_config.mode == "off":
            continue

        section_entry = section_lookup.get(section.section_id)
        if section_entry is None:
            continue
        hint_parts = [section.heading, section.label or "", section_spoken_text(section)]
        for beat in section.beats:
            hint_parts.extend(tag.value for tag in beat.tags if not tag.runtime)
        hint_text = " ".join(part for part in hint_parts if part)
        asset, score = resolve_screen_asset(hint_text, screen_assets, screen_config.min_match_score)
        if asset is None:
            continue
        suggestions.append(
            ScreenSuggestion(
                suggestion_id=f"{section.section_id}-inferred-{len(suggestions) + 1}",
                section_id=section.section_id,
                source="inferred",
                reason="Best filename/token match against section content",
                hint=hint_text,
                duration_seconds=screen_config.default_duration_seconds,
                confidence=score,
                asset_id=asset.asset_id,
                asset_path=asset.path,
                resolved=True,
            )
        )

    return ScreenInferenceReport(suggestions=suggestions, warnings=warnings)
