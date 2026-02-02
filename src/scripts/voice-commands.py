#!/usr/bin/env python3
"""
Voice Command Detection (FR-009)

Detects voice commands from transcript and generates edit decisions.
Commands: "remove that", "b-roll here", "show screen", "back to me", "cut"
"""

import json
import re
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any
from enum import Enum
from pathlib import Path


# ============================================================================
# Type Definitions
# ============================================================================

class VoiceCommand(Enum):
    """Enum for supported voice commands"""
    REMOVE_THAT = "remove_that"
    BROLL_HERE = "broll_here"
    SHOW_SCREEN = "show_screen"
    BACK_TO_ME = "back_to_me"
    CUT = "cut"
    MARK_SEGMENT = "mark_segment"
    ADD_CAPTION = "add_caption"
    SPEED_UP = "speed_up"
    SLOW_DOWN = "slow_down"


# Command patterns with variations
COMMAND_PATTERNS: Dict[VoiceCommand, List[str]] = {
    VoiceCommand.REMOVE_THAT: [
        "remove that", "cut that", "delete that", "get rid of that",
        "take that out", "nix that", "skip that"
    ],
    VoiceCommand.BROLL_HERE: [
        "b-roll here", "show b-roll", "add b-roll", "put b-roll",
        "b roll here", "need b-roll", "add some b-roll"
    ],
    VoiceCommand.SHOW_SCREEN: [
        "show screen", "switch to screen", "go to screen",
        "put screen up", "display screen", "share screen"
    ],
    VoiceCommand.BACK_TO_ME: [
        "back to me", "back to camera", "switch back",
        "back to main", "back to speaker", "back to the camera"
    ],
    VoiceCommand.CUT: [
        "cut", "next", "move on", "skip", "jump ahead",
        "skip ahead", "let's move on", "on to the next"
    ],
    VoiceCommand.MARK_SEGMENT: [
        "mark", "start segment", "new section", "section break",
        "new part", "begin section", "segment start"
    ],
    VoiceCommand.ADD_CAPTION: [
        "add caption", "put caption", "show text", "add subtitle",
        "caption this", "add text"
    ],
    VoiceCommand.SPEED_UP: [
        "speed up", "faster", "pick up the pace", "hurry up",
        "pick up speed", "faster please"
    ],
    VoiceCommand.SLOW_DOWN: [
        "slow down", "slower", "wait", "hold on", "slow it down",
        "take it slower"
    ],
}


@dataclass
class VoiceCommandInstance:
    """Detected voice command with metadata"""
    command: VoiceCommand
    timestamp: float
    word_index: int
    confidence: float
    matched_pattern: str
    context: str = ""  # Surrounding words for context


@dataclass
class EditDecision:
    """Edit decision generated from voice command"""
    timestamp: float
    action: str
    reason: str
    source: str = "voice_command"
    duration: Optional[float] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


# ============================================================================
# Voice Command Detection
# ============================================================================

def detect_voice_commands(
    words: List[Dict],
    min_confidence: float = 0.8,
    window_words: int = 3
) -> List[VoiceCommandInstance]:
    """
    Scan transcript for voice commands.
    
    Args:
        words: List of word dicts with 'word', 'start', 'end', 'probability'
        min_confidence: Minimum confidence threshold
        window_words: Number of words to include for context
    
    Returns:
        List of detected voice commands
    """
    commands = []
    
    for i, word_data in enumerate(words):
        word = word_data.get("word", "").lower().strip()
        word_text = word_data.get("text", "").lower().strip()
        start_time = word_data.get("start", 0)
        confidence = word_data.get("probability", word_data.get("confidence", 1.0))
        
        # Get context (surrounding words)
        context_start = max(0, i - window_words)
        context_end = min(len(words), i + window_words + 1)
        context_words = [words[j].get("word", "") for j in range(context_start, context_end)]
        context = " ".join(context_words)
        
        # Check each command pattern
        for command, patterns in COMMAND_PATTERNS.items():
            for pattern in patterns:
                # Check for exact word match or phrase in context
                pattern_words = pattern.split()
                
                # Check if this word is part of a command phrase
                if len(pattern_words) == 1:
                    # Single word command
                    if word == pattern_words[0] or word_text == pattern_words[0]:
                        if confidence >= min_confidence:
                            commands.append(VoiceCommandInstance(
                                command=command,
                                timestamp=start_time,
                                word_index=i,
                                confidence=confidence,
                                matched_pattern=pattern,
                                context=context
                            ))
                            break
                else:
                    # Multi-word command - check if phrase is in context
                    phrase_found = False
                    # Check current window of words
                    for j in range(max(0, i - len(pattern_words) + 1), min(len(words), i + len(pattern_words))):
                        phrase_words = [words[k].get("word", "").lower() for k in range(j, min(len(words), j + len(pattern_words)))]
                        if " ".join(phrase_words) == pattern:
                            phrase_found = True
                            break
                    
                    # Also check the context string
                    if not phrase_found and pattern in context:
                        phrase_found = True
                    
                    if phrase_found and confidence >= min_confidence:
                        # Find the start time of the phrase
                        phrase_start = start_time
                        commands.append(VoiceCommandInstance(
                            command=command,
                            timestamp=phrase_start,
                            word_index=i,
                            confidence=confidence,
                            matched_pattern=pattern,
                            context=context
                        ))
                        break
    
    return commands


def detect_commands_from_text(
    text: str,
    timestamps: Optional[List[float]] = None,
    min_confidence: float = 0.8
) -> List[VoiceCommandInstance]:
    """
    Detect voice commands from plain text with optional timestamps.
    
    Args:
        text: Plain text transcript
        timestamps: Optional list of word timestamps
        min_confidence: Minimum confidence threshold
    
    Returns:
        List of detected voice commands
    """
    words = []
    text_words = text.split()
    
    # Estimate timestamps if not provided (avg 150 words per minute = 0.4s per word)
    if timestamps is None:
        timestamps = [i * 0.4 for i in range(len(text_words))]
    
    for i, word in enumerate(text_words):
        words.append({
            "word": word,
            "start": timestamps[min(i, len(timestamps) - 1)] if timestamps else 0,
            "end": timestamps[min(i, len(timestamps) - 1)] + 0.4 if timestamps else 0.4,
            "probability": 1.0
        })
    
    return detect_voice_commands(words, min_confidence)


# ============================================================================
# Edit Decision Generation
# ============================================================================

def apply_voice_commands(
    commands: List[VoiceCommandInstance],
    video_duration: float,
    edit_plan: Optional[Dict] = None
) -> Dict:
    """
    Apply detected voice commands to edit plan.
    
    Args:
        commands: List of detected voice commands
        video_duration: Total video duration in seconds
        edit_plan: Existing edit plan (will be created if not provided)
    
    Returns:
        Updated edit plan with voice command decisions
    """
    if edit_plan is None:
        edit_plan = {
            "cut_points": [],
            "broll_requirements": [],
            "remove_segments": [],
            "speed_changes": [],
            "caption_requirements": [],
            "metadata": {
                "source": "voice_commands",
                "commands_detected": 0
            }
        }
    
    edit_plan["metadata"]["commands_detected"] = len(commands)
    
    for cmd in commands:
        if cmd.command == VoiceCommand.REMOVE_THAT:
            # Remove segment 10 seconds before command
            start_time = max(0, cmd.timestamp - 10)
            end_time = min(video_duration, cmd.timestamp + 5)
            edit_plan["remove_segments"].append({
                "start": start_time,
                "end": end_time,
                "reason": f"Voice command: remove that ({cmd.matched_pattern})",
                "source": "voice_command",
                "timestamp": cmd.timestamp
            })
            
        elif cmd.command == VoiceCommand.BROLL_HERE:
            # Add B-roll requirement at command timestamp
            edit_plan["broll_requirements"].append({
                "timestamp": cmd.timestamp,
                "duration": 5,
                "topic": "manual b-roll request",
                "source": "voice_command",
                "confidence": cmd.confidence
            })
            
        elif cmd.command == VoiceCommand.SHOW_SCREEN:
            # Add screen recording B-roll requirement
            edit_plan["broll_requirements"].append({
                "timestamp": cmd.timestamp,
                "duration": 10,
                "topic": "screen_recording",
                "source": "voice_command",
                "confidence": cmd.confidence
            })
            
        elif cmd.command == VoiceCommand.BACK_TO_ME:
            # Cut back to camera at timestamp
            edit_plan["cut_points"].append({
                "timestamp": cmd.timestamp,
                "reason": f"Voice command: back to me ({cmd.matched_pattern})",
                "source": "voice_command",
                "confidence": cmd.confidence
            })
            
        elif cmd.command == VoiceCommand.CUT:
            # Add cut point
            edit_plan["cut_points"].append({
                "timestamp": cmd.timestamp,
                "reason": f"Voice command: cut ({cmd.matched_pattern})",
                "source": "voice_command",
                "confidence": cmd.confidence
            })
            
        elif cmd.command == VoiceCommand.MARK_SEGMENT:
            # Mark segment boundary
            if "segment_marks" not in edit_plan:
                edit_plan["segment_marks"] = []
            edit_plan["segment_marks"].append({
                "timestamp": cmd.timestamp,
                "reason": f"Voice command: mark segment ({cmd.matched_pattern})",
                "source": "voice_command",
                "confidence": cmd.confidence
            })
            
        elif cmd.command == VoiceCommand.ADD_CAPTION:
            # Add caption requirement
            edit_plan["caption_requirements"].append({
                "timestamp": cmd.timestamp,
                "reason": f"Voice command: add caption ({cmd.matched_pattern})",
                "source": "voice_command",
                "confidence": cmd.confidence
            })
            
        elif cmd.command == VoiceCommand.SPEED_UP:
            # Speed up segment after command
            if "speed_changes" not in edit_plan:
                edit_plan["speed_changes"] = []
            edit_plan["speed_changes"].append({
                "start": cmd.timestamp,
                "end": min(video_duration, cmd.timestamp + 10),
                "speed": 1.5,
                "reason": f"Voice command: speed up ({cmd.matched_pattern})",
                "source": "voice_command",
                "confidence": cmd.confidence
            })
            
        elif cmd.command == VoiceCommand.SLOW_DOWN:
            # Slow down segment after command
            if "speed_changes" not in edit_plan:
                edit_plan["speed_changes"] = []
            edit_plan["speed_changes"].append({
                "start": cmd.timestamp,
                "end": min(video_duration, cmd.timestamp + 10),
                "speed": 0.75,
                "reason": f"Voice command: slow down ({cmd.matched_pattern})",
                "source": "voice_command",
                "confidence": cmd.confidence
            })
    
    return edit_plan


# ============================================================================
# Integration with Groq Whisper Transcription
# ============================================================================

def process_groq_transcript(
    transcript_data: Dict,
    video_duration: float
) -> Dict:
    """
    Process transcript from Groq Whisper API.
    
    Args:
        transcript_data: Transcript data from Groq Whisper
        video_duration: Total video duration in seconds
    
    Returns:
        Edit plan with voice command decisions
    """
    # Extract words from Groq format
    words = []
    
    if "segments" in transcript_data:
        for segment in transcript_data["segments"]:
            for word in segment.get("words", []):
                words.append({
                    "word": word.get("word", ""),
                    "start": word.get("start", 0),
                    "end": word.get("end", 0),
                    "probability": word.get("probability", 1.0)
                })
    elif "words" in transcript_data:
        words = transcript_data["words"]
    elif isinstance(transcript_data, list):
        words = transcript_data
    
    # Detect commands
    commands = detect_voice_commands(words)
    
    # Apply to edit plan
    edit_plan = apply_voice_commands(commands, video_duration)
    
    return edit_plan


# ============================================================================
# Utility Functions
# ============================================================================

def get_command_summary(commands: List[VoiceCommandInstance]) -> Dict[str, int]:
    """Get summary of detected commands by type"""
    summary = {cmd.value: 0 for cmd in VoiceCommand}
    for cmd in commands:
        summary[cmd.command.value] += 1
    return summary


def export_edit_plan(
    edit_plan: Dict,
    output_path: str,
    include_metadata: bool = True
) -> None:
    """Export edit plan to JSON file"""
    output = edit_plan.copy()
    
    if include_metadata:
        import datetime
        output["exported_at"] = datetime.datetime.now().isoformat()
        output["version"] = "1.0.0"
    
    with open(output_path, 'w') as f:
        json.dump(output, f, indent=2)


# ============================================================================
# Main entry point
# ============================================================================

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Detect voice commands in transcript")
    parser.add_argument("input", help="Input transcript file (JSON) or text file")
    parser.add_argument("--output", "-o", help="Output JSON file for edit plan")
    parser.add_argument("--duration", "-d", type=float, default=300, help="Video duration in seconds")
    parser.add_argument("--format", "-f", choices=["json", "text"], default="json", help="Input format")
    parser.add_argument("--confidence", "-c", type=float, default=0.8, help="Minimum confidence threshold")
    
    args = parser.parse_args()
    
    # Load transcript
    if args.format == "json":
        with open(args.input, 'r') as f:
            transcript_data = json.load(f)
        edit_plan = process_groq_transcript(transcript_data, args.duration)
    else:
        with open(args.input, 'r') as f:
            text = f.read()
        commands = detect_commands_from_text(text, min_confidence=args.confidence)
        edit_plan = apply_voice_commands(commands, args.duration)
    
    # Output results
    output_path = args.output or args.input.replace(".txt", "_edit-plan.json").replace(".json", "_edit-plan.json")
    export_edit_plan(edit_plan, output_path)
    
    # Print summary
    commands = detect_voice_commands(
        transcript_data.get("words", []) if isinstance(transcript_data, dict) else []
    )
    summary = get_command_summary(commands)
    
    print(f"\nVoice Command Detection Results:")
    print(f"  Total commands detected: {len(commands)}")
    print(f"\nCommand Summary:")
    for cmd_type, count in summary.items():
        if count > 0:
            print(f"  - {cmd_type}: {count}")
    print(f"\nEdit plan exported to: {output_path}")
