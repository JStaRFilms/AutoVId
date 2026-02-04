#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AutoVId Master Pipeline Orchestrator

Runs the complete video editing pipeline:
1. Audio-Video Sync
2. Transcription
3. Take Selection
4. Voice Command Detection
5. Edit Decision Generation
6. FFmpeg Assembly

Usage:
    python run-pipeline.py --input <video> --audio <audio> [--output <dir>]
"""

import sys
import io

# Force UTF-8 encoding for Windows
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import argparse
import json
import os
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

# Emoji-safe alternatives for Windows
ROCKET = "[AUTOVID]"
CHECK = "[OK]"
CROSS = "[FAIL]"
WARNING = "[WARN]"

# Colors for output
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
RESET = "\033[0m"


def log(msg: str, color: str = GREEN):
    # Replace emojis with text alternatives for Windows
    safe_msg = msg
    safe_msg = safe_msg.replace("🚀", ROCKET)
    safe_msg = safe_msg.replace("✅", CHECK)
    safe_msg = safe_msg.replace("❌", CROSS)
    safe_msg = safe_msg.replace("⚠️", WARNING)
    safe_msg = safe_msg.replace("📝", "[SCRIPT]")
    safe_msg = safe_msg.replace("📊", "[STATS]")
    safe_msg = safe_msg.replace("🎉", "[DONE]")
    print(f"{color}{safe_msg}{RESET}")


def log_step(step: int, total: int, msg: str):
    log(f"\n[{step}/{total}] {msg}")


def run_script(script_name: str, args: list, description: str) -> bool:
    """Run a Python script and return success status."""
    script_path = Path(__file__).parent / script_name
    
    log(f"  → Running: {description}", YELLOW)
    log(f"     Command: python {script_name} {' '.join(args)}")
    
    try:
        result = subprocess.run(
            [sys.executable, str(script_path)] + args,
            capture_output=True,
            text=True,
            timeout=300
        )
        
        if result.returncode == 0:
            log(f"  ✅ Success", GREEN)
            if result.stdout:
                print(result.stdout)
            return True
        else:
            log(f"  ❌ Failed: {result.stderr}", RED)
            return False
            
    except subprocess.TimeoutExpired:
        log(f"  ❌ Timeout", RED)
        return False
    except Exception as e:
        log(f"  ❌ Error: {e}", RED)
        return False


@dataclass
class PipelineResult:
    success: bool
    synced_video: Optional[str] = None
    transcript: Optional[str] = None
    edit_plan: Optional[str] = None
    final_video: Optional[str] = None


def run_pipeline(
    video_path: str,
    audio_path: str,
    output_dir: str = "output",
    script_path: Optional[str] = None,
    auto_normalize: bool = True
) -> PipelineResult:
    """Run the complete AutoVId pipeline."""
    
    result = PipelineResult(success=False)
    
    # Convert to paths
    video_path = Path(video_path)
    audio_path = Path(audio_path)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    log(f"\n{'='*60}")
    log(f"🚀 AutoVId Pipeline Started")
    log(f"{'='*60}")
    log(f"Input Video: {video_path}")
    log(f"Input Audio: {audio_path}")
    log(f"Output Dir:  {output_dir}")
    
    # Find script for sync and analysis
    # Check multiple locations, prefer FINAL_SCRIPT.md
    script_file = None
    
    # 1. Same folder as video (prefer FINAL_SCRIPT)
    alt1 = video_path.parent / "FINAL_SCRIPT.md"
    alt2 = video_path.parent / "Script.md"
    
    # 2. 00_Notes folder at root (prefer FINAL_SCRIPT)
    alt3 = Path.cwd() / "00_Notes" / "FINAL_SCRIPT.md"
    alt4 = Path.cwd() / "00_Notes" / "Script.md"
    
    # 3. Root folder (prefer FINAL_SCRIPT)
    alt5 = Path.cwd() / "FINAL_SCRIPT.md"
    alt6 = Path.cwd() / "Script.md"
    
    # Pick first existing
    for candidate in [alt1, alt2, alt3, alt4, alt5, alt6]:
        if candidate.exists():
            script_file = candidate
            break
    
    if script_file:
        log(f"Using script: {script_file.relative_to(Path.cwd())}", YELLOW)
    else:
        log("No script found - will skip take selection", YELLOW)
    
    # Step 1: Audio-Video Sync
    log_step(1, 6, "Syncing Audio & Video...")
    synced_video = output_dir / "synced.mp4"
    
    # Find script for sync marker
    sync_script = script_file if script_file.exists() else None
    
    sync_args = [str(video_path), str(audio_path), str(synced_video)]
    if sync_script:
        sync_args.append(str(sync_script))
    
    success = run_script(
        "sync-audio.py",
        sync_args,
        "Audio-Video Sync"
    )
    
    if not success:
        log("Pipeline aborted: Sync failed", RED)
        return result
    
    result.synced_video = str(synced_video)
    
    # Step 2: Transcription
    log_step(2, 6, "Transcribing Audio...")
    
    # Use the compressed audio file created by sync-audio.py
    audio_for_transcribe = output_dir / "synced_compressed.mp3"
    
    # Check if compressed audio was created by sync-audio
    if not audio_for_transcribe.exists():
        log("Compressed audio not found, creating it now...", YELLOW)
        # Create compressed audio for transcription
        subprocess.run([
            'ffmpeg', '-y', '-i', str(synced_video),
            '-vn', '-ac', '1', '-ar', '16000', '-b:a', '32k',
            str(audio_for_transcribe)
        ], capture_output=True)
    
    
    transcript_json = output_dir / "transcript.json"
    
    # Run transcription with longer timeout (10 minutes for long audio files)
    script_path = Path(__file__).parent / "transcribe.py"
    try:
        transcribe_result = subprocess.run(
            [sys.executable, str(script_path), str(audio_for_transcribe), str(transcript_json)],
            capture_output=True,
            text=True,
            timeout=1200  # 20 minutes
        )
        
        if transcribe_result.returncode == 0:
            log(f"  ✅ Success", GREEN)
            if transcribe_result.stdout:
                print(transcribe_result.stdout)
            success = True
        else:
            log(f"  ❌ Failed: {transcribe_result.stderr}", RED)
            success = False
    except subprocess.TimeoutExpired:
        log(f"  ❌ Transcription timed out (600s)", RED)
        success = False
    except Exception as e:
        log(f"  ❌ Error: {e}", RED)
        success = False
    
    if not success:
        log("Pipeline aborted: Transcription failed", RED)
        return result  # Return PipelineResult, not subprocess result
    
    result.transcript = str(transcript_json)
    
    # Step 3: Take Selection
    log_step(3, 6, "Analyzing Takes...")
    
    # script_file is already defined at the top, use it
    if script_file and script_file.exists() and script_file.suffix == ".md" and auto_normalize:
        # Auto-normalize the script first
        log("[SCRIPT] Auto-normalizing script...", YELLOW)
        from normalize_script import normalize_script
        try:
            normalized = normalize_script(str(script_file))
            script_file = Path(str(script_file).replace(".md", "_normalized.json"))
            log(f"[OK] Using normalized script: {script_file.name}", GREEN)
        except Exception as e:
            log(f"[WARN] Script normalization failed: {e}", YELLOW)
    
    if script_file and script_file.exists() and script_file.suffix == ".json":
        edit_plan = output_dir / "edit_decisions.json"
        success = run_script(
            "analyze-take.py",
            [str(transcript_json), str(script_file)],
            "Take Selection Analysis"
        )
        
        # Move output
        temp_output = Path("selections.json")
        if temp_output.exists():
            temp_output.rename(edit_plan)
    elif script_file and script_file.exists():
        edit_plan = output_dir / "edit_decisions.json"
        success = run_script(
            "analyze-take.py",
            [str(transcript_json), str(script_file)],
            "Take Selection Analysis"
        )
        
        # Move output
        temp_output = Path("selections.json")
        if temp_output.exists():
            temp_output.rename(edit_plan)
    else:
        log("  [WARN] No script found, skipping take selection", YELLOW)
        edit_plan = output_dir / "edit_decisions.json"
        edit_plan.write_text(json.dumps({
            "segments": [],
            "cut_points": [],
            "broll_requirements": []
        }, indent=2))
    
    result.edit_plan = str(edit_plan)
    
    # Step 4: Voice Commands
    log_step(4, 6, "Detecting Voice Commands...")
    
    if transcript_json.exists():
        voice_cmds = output_dir / "voice_commands.json"
        success = run_script(
            "voice-commands.py",
            [str(transcript_json)],
            "Voice Command Detection"
        )
        
        # Move output
        temp_output = Path("voice_commands.json")
        if temp_output.exists():
            temp_output.rename(voice_cmds)
    
    # Step 5: Assembly
    log_step(5, 6, "Assembling Final Video...")
    
    final_video = output_dir / "final.mp4"
    success = run_script(
        "assemble.py",
        [str(edit_plan), str(final_video)],
        "FFmpeg Assembly"
    )
    
    if not success:
        log("Assembly failed, trying XML export instead...", YELLOW)
        
        # Try Resolve XML export
        resolve_xml = output_dir / "timeline.xml"
        success = run_script(
            "generate_resolve_xml.py",
            [str(edit_plan), str(resolve_xml)],
            "Resolve XML Export"
        )
        
        if success:
            log(f"  ✅ Resolve XML exported to: {resolve_xml}", GREEN)
    
    if success:
        result.final_video = str(final_video)
    
    # Step 6: Complete
    log_step(6, 6, "Pipeline Complete!")
    
    log(f"\n{'='*60}")
    log(f"📊 Pipeline Results")
    log(f"{'='*60}")
    
    if result.synced_video:
        log(f"✅ Synced Video: {result.synced_video}")
    if result.transcript:
        log(f"✅ Transcript: {result.transcript}")
    if result.edit_plan:
        log(f"✅ Edit Plan: {result.edit_plan}")
    if result.final_video:
        log(f"🎉 Final Video: {result.final_video}")
    else:
        log(f"⚠️ Final video not generated - check logs above", YELLOW)
    
    result.success = all([
        result.synced_video,
        result.transcript,
        result.edit_plan
    ])
    
    log(f"\n{'='*60}")
    if result.success:
        log(f"✅ Pipeline completed successfully!")
    else:
        log(f"❌ Pipeline completed with errors")
    log(f"{'='*60}\n")
    
    return result


def main():
    parser = argparse.ArgumentParser(
        description="AutoVId Master Pipeline Orchestrator"
    )
    parser.add_argument(
        "--input", "-i",
        required=True,
        help="Path to input video file"
    )
    parser.add_argument(
        "--audio", "-a",
        required=True,
        help="Path to separate audio file"
    )
    parser.add_argument(
        "--output", "-o",
        default="output",
        help="Output directory (default: output)"
    )
    parser.add_argument(
        "--script",
        help="Path to script file (optional)"
    )
    
    args = parser.parse_args()
    
    # Check files exist
    if not Path(args.input).exists():
        log(f"Error: Input video not found: {args.input}", RED)
        sys.exit(1)
    
    if not Path(args.audio).exists():
        log(f"Error: Input audio not found: {args.audio}", RED)
        sys.exit(1)
    
    # Check FFmpeg
    try:
        subprocess.run(["ffmpeg", "-version"], capture_output=True)
    except FileNotFoundError:
        log("Error: FFmpeg not found. Install with: winget install FFmpeg", RED)
        sys.exit(1)
    
    # Run pipeline
    result = run_pipeline(
        video_path=args.input,
        audio_path=args.audio,
        output_dir=args.output,
        script_path=args.script
    )
    
    sys.exit(0 if result.success else 1)


if __name__ == "__main__":
    main()
