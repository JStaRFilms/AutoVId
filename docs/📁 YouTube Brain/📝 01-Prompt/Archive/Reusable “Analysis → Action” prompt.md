# Reusable “Analysis → Action” prompt (copy/paste-ready)

Sweet — below is a single prompt you can paste to **any assistant (me, Gemini, etc.)** after you drop in the completed analyses from multiple videos. It’s built to be universal, reproducible, and tuned for your hybrid audience (developers + filmmakers).

**How to use:** paste your analyses below using the small JSON or numbered format example (or just paste the raw Gemini output). Optionally append `CHANNEL_ANALYTICS` (CTR, avg view duration, top geos). Then paste the prompt block and send. The assistant should return production-ready ideas, a prioritized plan, and concrete script/shot/edit guidance.

---

### Required input format (pick one)

**JSON array (preferred)**

```json
[
  {
    "id": "V1",
    "title": "How I automated my life with n8n",
    "link": "https://youtu.be/xxx",
    "views": 12345,
    "likes": 678,
    "comments": 90,
    "analysis": {
      "topic_summary": "...",
      "angle_hook": "...",
      "target_audience": "...",
      "structure_outline": "0:00 intro; 0:30 demo; 4:00 deep dive; 8:30 outro",
      "emotion_curiosity_drivers": ["..."],
      "title_thumbnail_pattern": "...",
      "performance_cues": {"avg_watch_pct": 42, "ctr": 6.5},
      "takeaways": ["..."]
    }
  },
  { "id":"V2", "...": "..." }
]
```

**Or simple numbered list**

1. V1 — Title — Key stats — (paste Gemini analysis block)
    
2. V2 — Title — Key stats — (analysis)
    

You can also add:

```
CHANNEL_ANALYTICS:
{ "avg_view_duration": "4:12", "ctr": 5.2, "subscribers": 12000, "top_geo": "NG" }
```

---

### Copy-paste prompt (big, thorough — use this)

> You are an expert YouTube strategist + producer + data-driven editor specialized in content for technical creators who also care about cinematic craft (devs + filmmakers). I’m pasting a batch of **completed video analyses** (from Gemini or manual notes). Your job is to turn that analysis into actionable, prioritized video concepts and a full production blueprint tailored to a ~10-minute target video (but include alternate runtimes).
> 
> **Tasks — produce the following outputs in order, clearly labeled. Use the pasted analyses as evidence and reference videos by their `id` or title when you cite examples.**
> 
> 1. **Executive TL;DR (3 bullets).**
>     
> 2. **Top patterns & evidence (6–10 bullets).** For each pattern (hook type, structure beat, thumbnail trick, pacing, title formula, retention sweet spot), give: the pattern name, short description, why it matters, and which videos support it (e.g., `[V1,V3]`).
>     
> 3. **Audience map (concise).** Define primary and secondary viewer personas (motivations, what they care about, likely drop-off points) and the single sentence value-proposition we should promise in the hook.
>     
> 4. **3–5 prioritized video concepts** (ranked). For each concept include:
>     
>     - One-line concept/title working draft.
>         
>     - Why this fits (link to patterns/evidence).
>         
>     - Primary viewer promise (what they will _learn/feel_ in first 30s).
>         
>     - Expected watch drivers (curiosity, practical how-to, cinematic story).
>         
>     - Difficulty (Low/Med/High) and a simple Impact/Effort score (Impact 1–10, Effort 1–10, Score = Impact/Effort).
>         
>     - Target runtime(s).
>         
> 5. **Choose the top-ranked concept** and deliver a **production blueprint**:
>     
>     - **Script outline with timecodes** for a 10-minute target (give a compact scene-by-scene script, include exact timestamps and 1–2 short example lines for the hook + mid-video retention tease + payoff line). Provide alternate 6m and 15m timecode maps.
>         
>     - **Shot list** (A-roll lines, B-roll suggestions, exact screen-capture steps for n8n demos, insert graphics, establishing shots, cutaways). Mark which shots MUST be captured live and which can be screen-recorded.
>         
>     - **Editing blueprint** (target cuts-per-minute, pacing beats, where to use L-cuts/J-cuts, suggested motion/graphics, where to insert speed-ramping or time-lapse for the “24hrs” concept).
>         
>     - **On-screen text & lower-thirds**: list exact short phrases to pop up for emphasis (5–10 lines).
>         
>     - **Thumbnail ideas (6 concepts)** with short text & visual composition notes and 5 title variations (SEO-friendly + curiosity-driven).
>         
>     - **Description first 150 chars + 3 SEO keywords/tags + 3 hashtag suggestions.**
>         
> 6. **Repurposing plan** (3 short-form clips) — for each, give exact start/end timecodes from the 10-minute map, a 1-line short caption, and suggested CTA for Shorts/Reels/Twitter.
>     
> 7. **72-hour launch & A/B test plan** — recommended upload time window, 2 thumbnail variations to test, 2 title variants, pinned comment template, community post idea, and 1 paid-promotion micro-budget suggestion (if useful). Tie each tactic back to evidence from the analyses.
>     
> 8. **Metrics & experiments** — list 5 KPIs to track, plus 3 micro-experiments to run in the first week (thumbnail CRT test, first-30s hook variant, endscreen CTA variant). For each experiment give the success metric and the minimum sample size or time window (e.g., 48 hours / 5k impressions).
>     
> 9. **Risks, assumptions & data requests** — list the key assumptions you made and exactly what additional channel data (metrics) would most improve your recommendations. Provide a prioritized list of follow-up data to collect.
>     
> 10. **Action checklist** — a concise, numbered production checklist that a one-person crew can use (capture + edit + upload), and estimated hours for each step.
>     
> 
> **Format & style:** start with the 3-bullet TL;DR. Use short headers and numbered lists. When you reference evidence, include which video ids support the claim (e.g., `[V2,V4]`). Keep creative suggestions cinematic and concrete (don’t be vague). End with one sentence stating the single most important next step to get this idea shooting-ready.
> 
> **If CHANNEL_ANALYTICS are provided,** incorporate them into the prioritization and give adjusted expected retention and CTR targets. If not provided, state this explicitly under “assumptions.”

---

### Short, copy-ready prompt (if you want minimal)

> I’m pasting multiple completed video analyses (from Gemini). Synthesize them to: 1) list core patterns with evidence, 2) propose 3 ranked video ideas for my dev+filmmaker audience, 3) for the top idea give a 10-minute script outline with timecodes, shot list, thumbnail/title options, and a 72-hour launch checklist. Cite evidence by video id. Note assumptions and KPIs. Use short headers and finish with the single next step.

---

### Quick usage tips (keep these pinned)

- Prefer the JSON format for clean evidence references.
    
- Include `avg_watch_pct` and `ctr` for each video if available — they make the analysis _much_ sharper.
    
- When you paste, add a one-line constraint: e.g., `TARGET: 10min / must include live n8n demo / cinematic B-roll allowed`.
    
- This prompt is reusable — paste it every time you drop in a new batch.
    

Ready for the analyses whenever you are — paste them in and I’ll turn the pattern soup into a shootable, data-backed plan.