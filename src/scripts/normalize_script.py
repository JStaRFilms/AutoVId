#!/usr/bin/env python3
"""
AutoVId Script Normalizer

Converts any the standardized script format into internal format
using LLM for intelligent parsing.

Usage:
    python normalize_script.py --input "FINAL_SCRIPT.md"
    python normalize_script.py --input "FINAL_SCRIPT.md" --output "normalized_script.json"
"""

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Optional
from dataclasses import dataclass, field

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # dotenv not installed, will try environment variables only

# Groq API for LLM
import httpx

GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
RESET = "\033[0m"


def log(msg: str, color: str = GREEN):
    print(f"{color}{msg}{RESET}")


@dataclass
class ScriptSegment:
    """Internal script segment format."""
    section: str  # HOOK, POINT 1, OUTRO, etc.
    subsection: str  # First Frame, Context, Content, etc.
    start_time: str  # 0:00, 1:30, etc.
    end_time: str
    content: str  # The spoken content
    visual_notes: str  # Visual directions
    duration_seconds: int = 0


@dataclass
class NormalizedScript:
    """Normalized script output."""
    title: str
    duration_estimate: str
    avatar_persona: str
    stakes: str
    segments: list = field(default_factory=list)
    structure_markers: list = field(default_factory=list)


def get_groq_response(prompt: str, api_key: str) -> str:
    """Call Groq API to normalize script."""
    client = httpx.Client(timeout=60.0)
    
    response = client.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": f"Bearer {api_key}"},
        json={
            "model": "llama-3.3-70b-versatile",
            "messages": [
                {
                    "role": "system",
                    "content": """You are a script normalization expert. Convert ANY script format 
                    into a clean JSON structure with segments containing: section, subsection, 
                    timing, content, and visual notes. Always output valid JSON only."""
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0.2
        }
    )
    
    return response.json()["choices"][0]["message"]["content"]


def normalize_script(input_path: str, output_path: Optional[str] = None) -> NormalizedScript:
    """Normalize a script file to internal format."""
    
    # Load API key
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        log("Error: GROQ_API_KEY not set in .env", RED)
        sys.exit(1)
    
    # Read input script
    input_file = Path(input_path)
    if not input_file.exists():
        log(f"Error: Script not found: {input_path}", RED)
        sys.exit(1)
    
    script_content = input_file.read_text()
    log(f"Loaded script: {input_file.name} ({len(script_content)} chars)")
    
    # LLM prompt for normalization
    prompt = f"""Convert this video script into a standardized JSON format.

SCRIPT:
{script_content}

OUTPUT FORMAT (JSON only, no markdown):
{{
    "title": "Video title",
    "duration_estimate": "16-17 minutes",
    "avatar_persona": "Brief persona description",
    "stakes": "What the viewer gains/loses",
    "segments": [
        {{
            "section": "HOOK | POINT 1 | POINT 2 | OUTRO",
            "subsection": "First Frame | Context | Content | Payoff | Bridge",
            "start_time": "0:00",
            "end_time": "0:45",
            "content": "The exact spoken content",
            "visual_notes": "Visual directions"
        }}
    ],
    "structure_markers": ["HOOK", "POINT 1", "POINT 2", "OUTRO"]
}}

Rules:
1. Extract ALL spoken content exactly as written
2. Preserve timing markers [0:00-0:45] format
3. Group content by section (HOOK, POINT 1, etc.)
4. Identify subsection types (First Frame, Context, Content, Payoff, Bridge)
5. Include visual notes in brackets []
6. Return ONLY valid JSON"""
    
    log("Normalizing script with LLM...", YELLOW)
    
    try:
        response = get_groq_response(prompt, api_key)
        
        # Clean up response (remove markdown code blocks if present)
        response = response.strip()
        if response.startswith("```json"):
            response = response[7:]
        if response.startswith("```"):
            response = response[3:]
        if response.endswith("```"):
            response = response[:-3]
        response = response.strip()
        
        # Parse JSON
        data = json.loads(response)
        
        # Build NormalizedScript object
        normalized = NormalizedScript(
            title=data.get("title", "Untitled"),
            duration_estimate=data.get("duration_estimate", "Unknown"),
            avatar_persona=data.get("avatar_persona", ""),
            stakes=data.get("stakes", ""),
            segments=[
                ScriptSegment(
                    section=s.get("section", ""),
                    subsection=s.get("subsection", ""),
                    start_time=s.get("start_time", ""),
                    end_time=s.get("end_time", ""),
                    content=s.get("content", ""),
                    visual_notes=s.get("visual_notes", "")
                )
                for s in data.get("segments", [])
            ],
            structure_markers=data.get("structure_markers", [])
        )
        
        log(f"✅ Script normalized: {len(normalized.segments)} segments", GREEN)
        
        # Save output
        if output_path is None:
            output_path = str(input_file.parent / f"{input_file.stem}_normalized.json")
        
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump({
                "title": normalized.title,
                "duration_estimate": normalized.duration_estimate,
                "avatar_persona": normalized.avatar_persona,
                "stakes": normalized.stakes,
                "structure_markers": normalized.structure_markers,
                "segments": [
                    {
                        "section": s.section,
                        "subsection": s.subsection,
                        "start_time": s.start_time,
                        "end_time": s.end_time,
                        "content": s.content,
                        "visual_notes": s.visual_notes
                    }
                    for s in normalized.segments
                ]
            }, f, indent=2, ensure_ascii=False)
        
        log(f"✅ Saved: {output_path}", GREEN)
        
        return normalized
        
    except json.JSONDecodeError as e:
        log(f"Error parsing LLM response: {e}", RED)
        log(f"Response: {response[:500]}", YELLOW)
        sys.exit(1)
    except Exception as e:
        log(f"Error: {e}", RED)
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(
        description="Normalize any script format to AutoVId internal format"
    )
    parser.add_argument(
        "--input", "-i",
        required=True,
        help="Path to input script file"
    )
    parser.add_argument(
        "--output", "-o",
        help="Path to output JSON file (optional)"
    )
    
    args = parser.parse_args()
    
    normalize_script(args.input, args.output)


if __name__ == "__main__":
    main()
