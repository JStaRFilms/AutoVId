# AutoVid Rebuild V1 Spec

## Authority

This document is the authoritative rebuild spec for AutoVid v1 on the `codex/autovid-rebuild-v1` branch.

Use this spec together with:

- `docs/Project_Requirements.md`
- `docs/issues/FR-001.md`
- `docs/issues/FR-002.md`
- `docs/issues/FR-003.md`
- `docs/issues/FR-009.md`
- `docs/issues/FR-010.md`
- `docs/issues/FR-011.md`
- `docs/issues/FR-013.md`
- `docs/AutoVid_Script_Spec_V1.md`

Treat builder handoffs, implementation reviews, escalation notes, and status documents as historical context only.

## Product Goal

AutoVid v1 is a CLI-first, agent-first local video editing tool. A successful run produces:

- a parsed script artifact
- transcript artifacts
- a section map
- a schema-validated `edit_plan.json`
- a screen inference report
- a Resolve XML timeline
- a finished MP4
- a final run report

## Runtime Surface

The canonical interface is a Python CLI with these stable subcommands:

- `autovid run`
- `autovid sync`
- `autovid transcribe`
- `autovid plan`
- `autovid export`
- `autovid ask`

All commands must support:

- `--project <path>`
- `--json`
- `--output-file <path>`

`autovid ask "<request>"` is only a thin translator into the structured commands above. It must not implement a second execution engine.

## Project Contract

The canonical project layout is:

```text
<project>/
├── 00_Notes/
│   └── FINAL_SCRIPT.md
├── 01_Footage/
│   ├── A-Roll/
│   ├── Audio/
│   └── Screen/
└── autovid.config.json
```

`01_Footage/Screen` may be empty. That is a warning condition, not a fatal error.

## Scope

Included in v1:

- project discovery and validation
- automatic sync plus explicit overrides
- transcription with deterministic cached artifacts
- section-level take matching
- voice command detection
- LLM-driven edit planning with guardrails
- A-roll assembly
- screen inserts sourced only from existing screen assets
- Resolve XML export
- MP4 export from the same edit plan as the XML

Deferred from v1:

- Remotion-generated B-roll
- captions
- retention/polish passes beyond the core edit plan
- generated motion graphics
- broader creative automation

## Pipeline

1. Discover the project and validate required folders and files.
2. Parse the markdown script using `docs/AutoVid_Script_Spec_V1.md`.
3. Sync each A-roll source against external audio unless `--video-only` is set.
4. Transcribe the synced or onboard audio for every usable A-roll source.
5. Align script sections against transcript spans.
6. Detect voice commands and explicit screen markers.
7. Infer candidate screen inserts from section text and available screen assets.
8. Ask the configured LLM to choose section spans and screen insert behavior.
9. Validate and normalize the LLM output into one source-of-truth `edit_plan.json`.
10. Export MP4 and Resolve XML from that same plan.

## Sync Rules

Sync precedence is:

1. `--sync-offset`
2. script `[SYNC: ...]`
3. automatic sync

`--video-only` bypasses external-audio sync and uses onboard audio from each A-roll asset.

## LLM Rules

- Groq is the default provider.
- OpenRouter is supported via config with the same planner interface.
- LLM output must be schema-validated before it affects the timeline.
- Invalid timestamps, impossible bounds, overlapping spans within a section, and unknown assets must be rejected or normalized into explicit warnings.

## Screen Rules

`screen-mode` values:

- `suggest`
- `apply`
- `off`

Default is `suggest`.

Explicit screen markers and explicit voice commands always create requested insert events. If the referenced asset cannot be resolved, AutoVid records an unresolved screen placement and continues.

Inferred screen inserts are:

- recorded only when `screen-mode != off`
- applied only when `screen-mode == apply`
- otherwise left as suggestions in `screen_inference_report.json`

## Artifacts

The default artifact directory is `<project>/output/autovid`.

Stable artifact files:

- `parsed_script.json`
- `sync_report.json`
- `transcript.json`
- `section_map.json`
- `screen_inference_report.json`
- `edit_plan.json`
- `resolve_timeline.xml`
- `final.mp4`
- `run_report.json`

## Failure Contract

Every stage must fail with a precise stage-local error.

Examples:

- missing A-roll footage
- malformed runtime tag
- missing transcription provider credentials
- invalid LLM JSON
- impossible timeline timestamps
- unresolved explicit screen reference

Warnings belong in artifact reports. Fatal errors stop the stage and return machine-readable error output.
