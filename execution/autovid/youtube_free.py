"""No-cost YouTube outlier finder.

This avoids paid TubeLab/Apify-style APIs. It uses public YouTube RSS feeds for
known channels and optional yt-dlp metadata when available. YouTube RSS does not
include view counts, so view-based outlier scoring is best-effort unless yt-dlp
can fetch video metadata from your machine.
"""
from __future__ import annotations

import csv
import json
import math
import re
import shutil
import subprocess
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

from .llm import LLMError, chat, cheap_summary


class OutlierError(RuntimeError):
    pass


@dataclass
class VideoIdea:
    channel: str
    channel_id: str
    title: str
    video_id: str
    url: str
    published: str
    views: int | None = None
    channel_average_views: float | None = None
    outlier_score: float | None = None
    recency_boost: float | None = None
    summary: str = ""
    title_variants: str = ""


CHANNEL_ID_RE = re.compile(r"(?:channel/|channel_id=)(UC[\w-]{20,})")


def fetch_text(url: str, timeout: int = 30) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "AutoVId/0.1 zero-cost research"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


def resolve_channel_id(channel: str) -> str:
    channel = channel.strip()
    if channel.startswith("UC"):
        return channel
    m = CHANNEL_ID_RE.search(channel)
    if m:
        return m.group(1)
    if "youtube.com/@" in channel or channel.startswith("@"):
        handle = channel.rstrip("/").split("@")[-1]
        html = fetch_text(f"https://www.youtube.com/@{handle}")
        m = re.search(r'"channelId":"(UC[\w-]{20,})"', html)
        if m:
            return m.group(1)
    raise OutlierError(f"Could not resolve channel id for '{channel}'. Use a UC... channel id or full channel URL.")


def rss_videos(channel_id: str, limit: int = 15) -> list[VideoIdea]:
    url = f"https://www.youtube.com/feeds/videos.xml?channel_id={urllib.parse.quote(channel_id)}"
    xml = fetch_text(url)
    root = ET.fromstring(xml)
    ns = {"atom": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}
    channel_title = root.findtext("atom:title", default=channel_id, namespaces=ns)
    ideas: list[VideoIdea] = []
    for entry in root.findall("atom:entry", ns)[:limit]:
        video_id = entry.findtext("yt:videoId", default="", namespaces=ns)
        title = entry.findtext("atom:title", default="", namespaces=ns)
        published = entry.findtext("atom:published", default="", namespaces=ns)
        ideas.append(VideoIdea(
            channel=channel_title,
            channel_id=channel_id,
            title=title,
            video_id=video_id,
            url=f"https://www.youtube.com/watch?v={video_id}",
            published=published,
        ))
    return ideas


def yt_dlp_json(url: str) -> dict | None:
    if not shutil.which("yt-dlp"):
        return None
    proc = subprocess.run(["yt-dlp", "--dump-json", "--skip-download", url], text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if proc.returncode != 0 or not proc.stdout.strip():
        return None
    try:
        return json.loads(proc.stdout.splitlines()[-1])
    except json.JSONDecodeError:
        return None


def enrich_views(ideas: list[VideoIdea]) -> None:
    for idea in ideas:
        data = yt_dlp_json(idea.url)
        if data and data.get("view_count") is not None:
            idea.views = int(data["view_count"])


def days_old(published: str) -> float:
    try:
        dt = datetime.fromisoformat(published.replace("Z", "+00:00"))
        return max(0.0, (datetime.now(timezone.utc) - dt).total_seconds() / 86400)
    except Exception:
        return 999.0


def score_ideas(ideas: list[VideoIdea]) -> None:
    by_channel: dict[str, list[VideoIdea]] = {}
    for idea in ideas:
        by_channel.setdefault(idea.channel_id, []).append(idea)
    for channel_ideas in by_channel.values():
        view_values = [i.views for i in channel_ideas if i.views is not None and i.views > 0]
        avg = sum(view_values) / len(view_values) if view_values else None
        for idea in channel_ideas:
            age = days_old(idea.published)
            boost = 1.0 + min(0.75, 30.0 / max(7.0, age) * 0.15)
            idea.recency_boost = round(boost, 3)
            idea.channel_average_views = round(avg, 2) if avg else None
            if avg and idea.views:
                idea.outlier_score = round((idea.views / avg) * boost, 3)
            else:
                # RSS-only fallback: recent videos get a small score, but we label it as no-view data.
                idea.outlier_score = round(boost, 3)


def summarize_and_generate_titles(idea: VideoIdea, *, no_ai: bool = False) -> None:
    base = f"Channel: {idea.channel}\nTitle: {idea.title}\nURL: {idea.url}\nViews: {idea.views}\nOutlier score: {idea.outlier_score}"
    if no_ai:
        idea.summary = cheap_summary(base)
        idea.title_variants = " | ".join(rule_based_titles(idea.title))
        return
    prompt = f"""Analyze this YouTube outlier candidate for a creator looking for cross-niche ideas.
Return exactly two short sections:
1) Why it may be working
2) 5 title variants in adjacent niches

{base}
"""
    try:
        response = chat(prompt, max_tokens=700)
        idea.summary = response
        title_lines = [line.strip(" -0123456789.)") for line in response.splitlines() if len(line.strip()) > 10]
        idea.title_variants = " | ".join(title_lines[-5:])[:600]
    except LLMError as e:
        idea.summary = f"AI skipped: {e}. Fallback: {cheap_summary(base)}"
        idea.title_variants = " | ".join(rule_based_titles(idea.title))


def rule_based_titles(title: str) -> list[str]:
    templates = [
        "I Tried {x} So You Don't Have To",
        "How {x} Actually Works",
        "The Cheap Way To Do {x}",
        "I Automated {x} With Free Tools",
        "Why Everyone Is Missing {x}",
    ]
    x = re.sub(r"\s+", " ", title).strip()[:70]
    return [t.format(x=x) for t in templates]


def find_outliers(channels: Iterable[str], *, per_channel: int = 10, top: int = 25, enrich: bool = True, no_ai: bool = False) -> list[VideoIdea]:
    ideas: list[VideoIdea] = []
    for channel in channels:
        cid = resolve_channel_id(channel)
        ideas.extend(rss_videos(cid, limit=per_channel))
    if enrich:
        enrich_views(ideas)
    score_ideas(ideas)
    ranked = sorted(ideas, key=lambda i: (i.outlier_score or 0, i.views or 0), reverse=True)[:top]
    for idea in ranked:
        summarize_and_generate_titles(idea, no_ai=no_ai)
    return ranked


def write_csv(ideas: list[VideoIdea], path: str | Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = list(asdict(ideas[0]).keys()) if ideas else [f.name for f in VideoIdea.__dataclass_fields__.values()]
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for idea in ideas:
            writer.writerow(asdict(idea))


def read_channels(path: str | Path) -> list[str]:
    return [line.strip() for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip() and not line.strip().startswith("#")]
