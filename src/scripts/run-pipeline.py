#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AutoVId Master Pipeline Orchestrator

Runs the complete video editing pipeline:
1. Audio-Video Sync (skipped in video-only mode)
2. Transcription
3. Take Selection
4. Voice Command Detection
5. Edit Decision Generation
6. FFmpeg Assembly

Usage:
    # With external audio (full sync):
    python run-pipeline.py --input <video> --audio <audio> [--output <dir>]

    # Video-only mode (onboard audio, skip sync):
    python run-pipeline.py --input <video> --video-only [--output <dir>]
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
    video_only: bool = False  # New: track if running in video-only mode
    transcript: Optional[str] = None
    edit_plan: Optional[str] = None
    final_video: Optional[str] = None


def run_pipeline(
    video_path: str,
    audio_path: Optional[str],
    output_dir: str = "output",
    script_path: Optional[str] = None,
    auto_normalize: bool = True,
    video_only: bool = False
) -> PipelineResult:
    """Run the complete AutoVId pipeline."""
    
    result = PipelineResult(success=False, video_only=video_only)
    
    # In video-only mode, use video file directly as "synced" video
    if video_only:
        result.synced_video = str(video_path)
        log(f"[VIDEO-ONLY] Using video file directly (no sync needed)", YELLOW)
    
    # Convert to paths
    video_path = Path(video_path)
    audio_path = Path(audio_path) if audio_path else None
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    log(f"\n{'='*60}")
    log(f"🚀 AutoVId Pipeline Started")
    log(f"{'='*60}")
    log(f"Input Video: {video_path}")
    log(f"Input Audio: {audio_path if audio_path else 'ONBOARD (from video)'}")
    log(f"Output Dir:  {output_dir}")
    log(f"Mode:        {'VIDEO-ONLY (skip sync)' if video_only else 'FULL (with sync)'}")
    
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
    
    # Step 1: Audio-Video Sync (SKIP in video-only mode)
    if video_only:
        log_step(1, 6, "Skipping Sync (video-only mode)...")
        log(f"  → Using onboard audio from: {video_path.name}", YELLOW)
        synced_video = video_path
    else:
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
    
    # Step 1.5 (or 2 in video-only): Extract audio from video for transcription
    log_step(2 if video_only else 2, 6, "Extracting Audio for Transcription...")
    
    audio_for_transcribe = output_dir / "transcribed_audio.mp3"
    
    if video_only:
        # Extract audio directly from video file
        log(f"  → Extracting audio from: {video_path.name}", YELLOW)
        extract_result = subprocess.run([
            'ffmpeg', '-y', '-i', str(video_path),
            '-vn', '-ac', '1', '-ar', '16000', '-b:a', '32k',
            str(audio_for_transcribe)
        ], capture_output=True, text=True)
        
        if extract_result.returncode != 0:
            log(f"  ❌ Audio extraction failed: {extract_result.stderr}", RED)
            return result
        log(f"  ✅ Audio extracted to: {audio_for_transcribe.name}", GREEN)
    else:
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
    
    # Step 2 (or 3 in full mode): Transcription
    step_num = 3 if video_only else 2
    log_step(step_num, 6, "Transcribing Audio...")
    
    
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
    
    # Step 3 (or 4 in video-only): Take Selection
    step_num = 4 if video_only else 3
    log_step(step_num, 6, "Analyzing Takes...")
    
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
    
    # Step 4 (or 5 in video-only): Voice Commands
    step_num = 5 if video_only else 4
    log_step(step_num, 6, "Detecting Voice Commands...")
    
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
        
        # Check if edit_decisions.json exists, if not, create from voice commands
        edit_plan = output_dir / "edit_decisions.json"
        if not edit_plan.exists():
            # Try to use transcript_edit-plan.json as fallback
            voice_edit_plan = output_dir / "transcript_edit-plan.json"
            if voice_edit_plan.exists():
                with open(voice_edit_plan, 'r', encoding='utf-8') as f:
                    voice_data = json.load(f)
                
                # Convert voice commands to edit decisions format
                edit_decisions = {
                    "segments": [],
                    "cut_points": voice_data.get("cut_points", []),
                    "broll_requirements": voice_data.get("broll_requirements", []),
                    "speed_changes": voice_data.get("speed_changes", []),
                    "remove_segments": voice_data.get("remove_segments", []),
                    "caption_requirements": voice_data.get("caption_requirements", []),
                    "metadata": voice_data.get("metadata", {})
                }
                
                with open(edit_plan, 'w', encoding='utf-8') as f:
                    json.dump(edit_decisions, f, indent=2)
                
                log(f"[OK] Created edit_decisions.json from voice commands", GREEN)
    
    # Step 5 (or 6 in video-only): Assembly
    step_num = 6 if video_only else 5
    log_step(step_num, 6, "Assembling Final Video...")
    
    final_video = output_dir / "final.mp4"
    
    # Ensure edit_decisions.json has segments (required for assembly)
    edit_plan = output_dir / "edit_decisions.json"
    if edit_plan.exists():
        with open(edit_plan, 'r', encoding='utf-8') as f:
            edit_data = json.load(f)
        
        # If no segments but cut_points exist, convert cut_points to segments
        if not edit_data.get("segments") and edit_data.get("cut_points"):
            log(f"  → Converting {len(edit_data['cut_points'])} cut_points to segments...", YELLOW)
            
            # Sort cut points by timestamp
            sorted_cuts = sorted(edit_data['cut_points'], key=lambda x: x.get('timestamp', 0))
            
            # Create segments between cut points
            segments = []
            prev_end = 0.0
            
            # Get video duration from the video file
            video_duration = 0.0
            ffprobe_cmd = [
                'ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                '-of', 'default=noprint_wrappers=1:nokey=1', str(synced_video)
            ]
            try:
                result = subprocess.run(ffprobe_cmd, capture_output=True, text=True)
                if result.returncode == 0:
                    video_duration = float(result.stdout.strip())
            except:
                pass
            
            for i, cut in enumerate(sorted_cuts):
                cut_time = cut.get('timestamp', 0)
                
                # Create segment from previous cut to this cut
                if cut_time > prev_end:
                    segments.append({
                        "path": str(synced_video),
                        "start_time": prev_end,
                        "duration": cut_time - prev_end,
                        "type": "a-roll",
                        "reason": cut.get('reason', 'cut')
                    })
                
                prev_end = cut_time
            
            # Add final segment from last cut to end of video
            if video_duration > prev_end:
                segments.append({
                    "path": str(synced_video),
                    "start_time": prev_end,
                    "duration": video_duration - prev_end,
                    "type": "a-roll",
                    "reason": "end"
                })
            
            # Update edit_data with segments
            edit_data["segments"] = segments
            
            # Write updated edit plan
            with open(edit_plan, 'w', encoding='utf-8') as f:
                json.dump(edit_data, f, indent=2)
            
            log(f"  ✅ Created {len(segments)} segments from {len(sorted_cuts)} cut points", GREEN)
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
    
    # Step 6 (or 7 in video-only): Complete
    step_num = 7 if video_only else 6
    log_step(step_num, 6, "Pipeline Complete!")
    
    log(f"\n{'='*60}")
    log(f"📊 Pipeline Results")
    log(f"{'='*60}")
    
    if video_only:
        log(f"Mode: VIDEO-ONLY (onboard audio)")
    else:
        log(f"Mode: FULL (with sync)")
    
    if result.synced_video:
        log(f"✅ Video Source: {result.synced_video}")
    if result.transcript:
        log(f"✅ Transcript: {result.transcript}")
    if result.edit_plan:
        log(f"✅ Edit Plan: {result.edit_plan}")
    if result.final_video:
        log(f"🎉 Final Video: {result.final_video}")
    else:
        log(f"⚠️ Final video not generated - check logs above", YELLOW)
    
    result.success = all([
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
        required=False,
        help="Path to separate audio file (optional in video-only mode)"
    )
    parser.add_argument(
        "--video-only", "-vo",
        action="store_true",
        default=False,
        help="Use onboard audio from video (skip sync step)"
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
    
    # Validate video-only mode
    if args.video_only:
        if args.audio:
            log(f"Warning: --audio is ignored when --video-only is specified", YELLOW)
        audio_path = None
    else:
        # In full mode, audio is required
        if not args.audio or not Path(args.audio).exists():
            log(f"Error: Input audio not found: {args.audio}", RED)
            log(f"Use --video-only flag if you want to use onboard audio", YELLOW)
            sys.exit(1)
        audio_path = args.audio
    
    # Check FFmpeg
    try:
        subprocess.run(["ffmpeg", "-version"], capture_output=True)
    except FileNotFoundError:
        log("Error: FFmpeg not found. Install with: winget install FFmpeg", RED)
        sys.exit(1)
    
    # Run pipeline
    result = run_pipeline(
        video_path=args.input,
        audio_path=audio_path,
        output_dir=args.output,
        script_path=args.script,
        video_only=args.video_only
    )
    
    mode_str = "video-only" if args.video_only else "full"
    log(f"\nPipeline ({mode_str} mode) finished. Success: {result.success}")
    
    sys.exit(0 if result.success else 1)


if __name__ == "__main__":
    main()
