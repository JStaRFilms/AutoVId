# AutoVid Script Spec V1

## Purpose

This document defines the stricter markdown contract for `00_Notes/FINAL_SCRIPT.md`.

## Required Structure

- Headings define sections and beats.
- Blockquotes define intended spoken content.
- Runtime tags use bracket syntax on their own line.
- Non-runtime visual tags are allowed, but only screen-related tags affect v1 exports.

## Heading Rules

- The document may start with a title heading.
- Top-level section headings should identify a timeline section.
- Nested headings define beats within the current section.

Examples:

```md
# Video Title

# [HOOK: 0:00-0:30]
## First Frame
> Spoken line here.
```

```md
# [POINT 1]
## Problem
> Spoken line here.
> Another spoken line here.
```

## Spoken Content

- Only blockquotes count as spoken content.
- Consecutive blockquotes belong to the current beat.
- Non-blockquote paragraphs are notes and are ignored unless they are runtime tags.

## Runtime Tags

Supported runtime tags in v1:

- `[SYNC: <seconds|mm:ss|hh:mm:ss>]`
- `[SCREEN: <asset hint> | duration=<seconds> | note=<free text>]`

Rules:

- Tags must appear on their own line.
- Tag names are case-insensitive.
- Unknown tags remain allowed as visual-only metadata.
- A malformed `SYNC` or `SCREEN` tag is a validation error.

Examples:

```md
[SYNC: -3.5]
```

```md
[SCREEN: dashboard-demo | duration=3.5 | note=Show the workflow UI]
```

## Visual-Only Tags

Visual-only tags remain valid and are preserved in `parsed_script.json`, but they do not directly affect v1 exports unless they are `SCREEN` tags.

Examples:

- `[VISUAL: Show the ugly output]`
- `[B-ROLL: montage]`
- `[30-SEC SNAP: side-by-side comparison]`

## Section Semantics

A parsed section is valid when it has:

- a heading
- at least one beat or direct spoken blockquote
- at least one spoken blockquote somewhere within the section

Validation errors:

- spoken content with no active section
- a section with no spoken content
- malformed runtime tag syntax

## Screen Resolution Rules

`SCREEN` tag resolution is fuzzy and matches against filenames in `01_Footage/Screen`.

- exact stem match wins
- token overlap is the fallback
- unresolved matches are reported but are not fatal by themselves

## Compatibility

This spec is intentionally derived from the current `FINAL_SCRIPT.md` format. Existing scripts that already use headings, blockquotes, and bracket tags should parse with minimal or no edits.
