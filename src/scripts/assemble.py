#!/usr/bin/env python3
"""
FFmpeg Assembly Pipeline

Concatenates video segments, adds background music and SFX, and exports final video.
"""

import argparse
import sys
import subprocess
import json
import os
from dataclasses import dataclass
from typing import List, Optional
from pathlib import Path
from tempfile import NamedTemporaryFile


@dataclass
class VideoSegment:
    """Represents a video segment to be concatenated."""
    path: str
    start_time: float  # Start time in source video (seconds)
    duration: float    # Duration to use (seconds)
    type: str = "a-roll"  # 'a-roll', 'b-roll', 'effect'


@dataclass
class AudioTrack:
    """Represents an audio track (music or SFX)."""
    path: str
    start_time: float  # When to start playing (seconds)
    duration: Optional[float] = None  # If None, use full track length
    volume: float = 1.0
    fade_in: float = 0.0  # Fade in duration (seconds)
    fade_out: float = 0.0  # Fade out duration (seconds)


@dataclass
class OutputSettings:
    """Output settings for the final video."""
    resolution: str = "1920x1080"
    fps: int = 30
    bitrate: str = "10M"
    codec: str = "libx265"
    crf: int = 23
    preset: str = "medium"
    audio_bitrate: str = "192k"
    audio_codec: str = "aac"
    pixel_format: str = "yuv420p"


@dataclass
class AssemblyResult:
    """Result of the assembly operation."""
    success: bool
    output_path: str
    message: str
    duration_seconds: float = 0.0
    error: Optional[str] = None


class FFmpegAssembler:
    """Handles FFmpeg-based video assembly."""
    
    def __init__(self, ffmpeg_path: str = "ffmpeg"):
        """
        Initialize the assembler.
        
        Args:
            ffmpeg_path: Path to FFmpeg binary
        """
        self.ffmpeg = ffmpeg_path
    
    def _check_ffmpeg(self) -> bool:
        """Check if FFmpeg is available."""
        try:
            result = subprocess.run(
                [self.ffmpeg, "-version"],
                capture_output=True,
                text=True,
                timeout=10
            )
            return result.returncode == 0
        except (subprocess.TimeoutExpired, FileNotFoundError):
            return False
    
    def _get_video_duration(self, video_path: str) -> float:
        """
        Get the duration of a video file.
        
        Args:
            video_path: Path to video file
            
        Returns:
            Duration in seconds
        """
        try:
            cmd = [
                self.ffmpeg, "-i", video_path,
                "-f", "null", "-"
            ]
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=60
            )
            
            # Parse duration from output
            output = result.stderr
            if "Duration:" in output:
                duration_str = output.split("Duration:")[1].split(",")[0].strip()
                parts = duration_str.split(":")
                hours = float(parts[0])
                minutes = float(parts[1])
                seconds = float(parts[2])
                return hours * 3600 + minutes * 60 + seconds
            
            return 0.0
        except Exception:
            return 0.0
    
    def _create_concat_file(
        self,
        segments: List[VideoSegment],
        output_path: str
    ) -> None:
        """
        Create a concat file for FFmpeg.
        
        Args:
            segments: List of video segments
            output_path: Path for the concat file
        """
        with open(output_path, "w", encoding="utf-8") as f:
            for seg in segments:
                f.write(f"file '{seg.path}'\n")
                f.write(f"inpoint {seg.start_time:.6f}\n")
                f.write(f"outpoint {seg.start_time + seg.duration:.6f}\n")
    
    def _build_audio_filter(
        self,
        music: Optional[AudioTrack],
        sfx_list: List[AudioTrack],
        total_duration: float
    ) -> str:
        """
        Build FFmpeg filter complex for audio mixing.
        
        Args:
            music: Background music track
            sfx_list: List of SFX tracks
            total_duration: Total duration of the video
            
        Returns:
            FFmpeg filter string
        """
        filters = []
        audio_inputs = []
        
        # Base video audio from first input
        audio_inputs.append("[0:a]")
        
        # Process background music
        if music:
            # Handle music duration (loop or trim)
            music_duration = music.duration or self._get_video_duration(music.path)
            
            if music_duration < total_duration:
                # Loop the music
                loops = int(total_duration / music_duration) + 1
                music_filter = f"[1:a]atrim=0:{music_duration},asetpts=PTS-STARTPTS,arepeat={loops-1}[music_loop];"
                filters.append(music_filter)
                audio_inputs.append("[music_loop]")
            else:
                # Trim music to fit
                music_filter = f"[1:a]atrim=0:{total_duration},asetpts=PTS-STARTPTS[music_trim];"
                filters.append(music_filter)
                audio_inputs.append("[music_trim]")
            
            # Apply volume
            if music.volume != 1.0:
                filters.append(f"[music]volume={music.volume:.2f}[music_vol];")
                audio_inputs.append("[music_vol]")
            else:
                audio_inputs.append("[music]")
            
            # Apply fades
            if music.fade_in > 0 or music.fade_out > 0:
                fade_filter = f"[music]afade=t=in:ss=0:d={music.fade_in}:t=out:st={total_duration - music.fade_out}:d={music.fade_out}[music_fade];"
                filters.append(fade_filter)
                audio_inputs.append("[music_fade]")
        
        # Process SFX (each SFX is on its own input)
        for i, sfx in enumerate(sfx_list):
            sfx_input_idx = 2 + i  # 0=video, 1=music (if present), 2+=SFX
            filter_label = f"sfx{i}"
            
            # Trim SFX to specified duration
            sfx_duration = sfx.duration or self._get_video_duration(sfx.path)
            sfx_filter = f"[{sfx_input_idx}:a]atrim=0:{sfx_duration},asetpts=PTS-STARTPTS"
            
            # Apply volume
            if sfx.volume != 1.0:
                sfx_filter += f",volume={sfx.volume:.2f}"
            
            sfx_filter += f"[{filter_label}];"
            filters.append(sfx_filter)
            audio_inputs.append(f"[{filter_label}]")
        
        # Mix all audio inputs
        num_audio_inputs = len(audio_inputs)
        
        if num_audio_inputs == 1:
            # Only video audio, pass through
            return ""
        elif num_audio_inputs == 2:
            # Mix video and one other track
            mix_filter = f"{audio_inputs[0]}{audio_inputs[1]}amix=inputs=2:duration=first:weights=1 0.3[mixed]"
        else:
            # Multiple inputs - mix all
            weights = " ".join(["1"] + ["0.3"] * (num_audio_inputs - 1))
            mix_filter = f"{''.join(audio_inputs)}amix=inputs={num_audio_inputs}:duration=first:weights={weights}[mixed]"
        
        filters.append(mix_filter)
        return "".join(filters)
    
    def _time_to_timestamp(self, seconds: float) -> str:
        """Convert seconds to FFmpeg timestamp format."""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = seconds % 60
        return f"{hours:02d}:{minutes:02d}:{secs:06.3f}"
    
    def assemble_video(
        self,
        segments: List[VideoSegment],
        output_path: str,
        music: Optional[AudioTrack] = None,
        sfx_list: List[AudioTrack] = None,
        settings: OutputSettings = None
    ) -> AssemblyResult:
        """
        Assemble final video with optional audio.
        
        Args:
            segments: List of video segments in order
            output_path: Path for the output video
            music: Optional background music track
            sfx_list: List of SFX to add
            settings: Output settings
            
        Returns:
            AssemblyResult with success status and details
        """
        if not segments:
            return AssemblyResult(
                success=False,
                output_path="",
                message="No video segments provided",
                error="Empty segments list"
            )
        
        if settings is None:
            settings = OutputSettings()
        
        # Check FFmpeg availability
        if not self._check_ffmpeg():
            return AssemblyResult(
                success=False,
                output_path="",
                message="FFmpeg not found or not working",
                error="FFmpeg not available"
            )
        
        # Verify all segment files exist
        for seg in segments:
            if not os.path.exists(seg.path):
                return AssemblyResult(
                    success=False,
                    output_path="",
                    message=f"Video segment not found: {seg.path}",
                    error=f"Missing file: {seg.path}"
                )
        
        # Verify music/SFX files exist
        if music and not os.path.exists(music.path):
            return AssemblyResult(
                success=False,
                output_path="",
                message=f"Music file not found: {music.path}",
                error=f"Missing file: {music.path}"
            )
        
        for sfx in (sfx_list or []):
            if not os.path.exists(sfx.path):
                return AssemblyResult(
                    success=False,
                    output_path="",
                    message=f"SFX file not found: {sfx.path}",
                    error=f"Missing file: {sfx.path}"
                )
        
        # Calculate total duration
        total_duration = sum(seg.duration for seg in segments)
        
        # Create temporary concat file
        concat_file = None
        try:
            with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
                concat_file = f.name
            
            self._create_concat_file(segments, concat_file)
            
            # Build FFmpeg command
            cmd = [
                self.ffmpeg, "-y",
                "-f", "concat",
                "-safe", "0",
                "-i", concat_file
            ]
            
            # Add music input if provided
            if music:
                cmd.extend(["-i", music.path])
            
            # Add SFX inputs
            sfx_list = sfx_list or []
            for sfx in sfx_list:
                cmd.extend(["-i", sfx.path])
            
            # Build filter complex
            filter_complex = self._build_audio_filter(music, sfx_list, total_duration)
            
            # Output settings
            output_cmd = [
                "-vf", f"scale={settings.resolution.split('x')[0]}:{settings.resolution.split('x')[1]},fps={settings.fps}",
                "-c:v", settings.codec,
                "-crf", str(settings.crf),
                "-preset", settings.preset,
                "-c:a", settings.audio_codec,
                "-b:a", settings.audio_bitrate,
                "-pix_fmt", settings.pixel_format,
            ]
            
            # Map outputs
            if filter_complex:
                cmd.extend(["-filter_complex", filter_complex])
                cmd.extend(["-map", "0:v"])
                
                # Check if we have mixed audio
                if "mixed" in filter_complex:
                    cmd.extend(["-map", "[mixed]"])
                elif music:
                    cmd.extend(["-map", "1:a"])
                else:
                    cmd.extend(["-map", "0:a"])
            else:
                cmd.extend(["-map", "0:v", "-map", "0:a"])
            
            cmd.extend(output_cmd)
            cmd.append(output_path)
            
            # Execute FFmpeg
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=600  # 10 minutes max
            )
            
            if result.returncode == 0:
                return AssemblyResult(
                    success=True,
                    output_path=output_path,
                    message=f"Video assembled successfully: {output_path}",
                    duration_seconds=total_duration
                )
            else:
                return AssemblyResult(
                    success=False,
                    output_path="",
                    message="FFmpeg assembly failed",
                    error=result.stderr[:500] if result.stderr else "Unknown error"
                )
        
        except subprocess.TimeoutExpired:
            return AssemblyResult(
                success=False,
                output_path="",
                message="Assembly timed out",
                error="FFmpeg took too long to complete"
            )
        except Exception as e:
            return AssemblyResult(
                success=False,
                output_path="",
                message="Assembly failed with exception",
                error=str(e)
            )
        finally:
            # Cleanup concat file
            if concat_file and os.path.exists(concat_file):
                os.unlink(concat_file)
    
    def assemble_from_source_video(
        self,
        segments: List[VideoSegment],
        source_video: str,
        output_path: str,
        music: Optional[AudioTrack] = None,
        sfx_list: List[AudioTrack] = None,
        settings: OutputSettings = None
    ) -> AssemblyResult:
        """
        Assemble final video from segments using a single source video.
        
        Extracts each segment as a temporary file using fast seeking (-ss before -i),
        then concatenates them using the concat demuxer.
        
        Args:
            segments: List of video segments in order
            source_video: Path to the source video file
            output_path: Path for the output video
            music: Optional background music track
            sfx_list: List of SFX to add
            settings: Output settings
            
        Returns:
            AssemblyResult with success status and details
        """
        if not segments:
            return AssemblyResult(
                success=False,
                output_path="",
                message="No video segments provided",
                error="Empty segments list"
            )
        
        if settings is None:
            settings = OutputSettings()
        
        # Check FFmpeg availability
        if not self._check_ffmpeg():
            return AssemblyResult(
                success=False,
                output_path="",
                message="FFmpeg not found or not working",
                error="FFmpeg not available"
            )
        
        # Verify source video exists
        if not os.path.exists(source_video):
            return AssemblyResult(
                success=False,
                output_path="",
                message=f"Source video not found: {source_video}",
                error=f"Missing file: {source_video}"
            )
        
        # Verify music/SFX files exist
        if music and not os.path.exists(music.path):
            return AssemblyResult(
                success=False,
                output_path="",
                message=f"Music file not found: {music.path}",
                error=f"Missing file: {music.path}"
            )
        
        for sfx in (sfx_list or []):
            if not os.path.exists(sfx.path):
                return AssemblyResult(
                    success=False,
                    output_path="",
                    message=f"SFX file not found: {sfx.path}",
                    error=f"Missing file: {sfx.path}"
                )
        
        # Calculate total duration
        total_duration = sum(seg.duration for seg in segments)
        
        # Create temporary directory for segment files
        import tempfile
        temp_dir = tempfile.mkdtemp(prefix='av_assemble_')
        temp_segments = []
        concat_file = None
        
        try:
            # Extract each segment as a temporary file using fast seeking
            for i, seg in enumerate(segments):
                temp_segment = os.path.join(temp_dir, f'segment_{i}.mp4')
                temp_segments.append(temp_segment)
                
                # Build FFmpeg command to extract segment
                cmd = [
                    self.ffmpeg, '-y',
                    '-ss', str(seg.start_time),
                    '-i', source_video,
                    '-t', str(seg.duration),
                    '-c:v', 'copy',  # Copy stream without re-encoding
                    '-c:a', 'copy',  # Copy audio stream
                    '-avoid_negative_ts', 'make_zero',
                    temp_segment
                ]
                
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=3600)
                
                if result.returncode != 0:
                    return AssemblyResult(
                        success=False,
                        output_path="",
                        message=f"Failed to extract segment {i}",
                        error=result.stderr[-1000:] if result.stderr else "Unknown error"
                    )
            
            # Build concat file
            concat_file = os.path.join(temp_dir, 'concat.txt')
            with open(concat_file, 'w', encoding='utf-8') as f:
                for temp_seg in temp_segments:
                    f.write(f"file '{temp_seg}'\n")
            
            # Build FFmpeg command for final concatenation
            cmd = [
                self.ffmpeg, '-y',
                '-f', 'concat',
                '-safe', '0',
                '-i', concat_file
            ]
            
            # Add music input if provided
            if music:
                cmd.extend(['-i', music.path])
            
            # Add SFX inputs
            sfx_list = sfx_list or []
            for sfx in sfx_list:
                cmd.extend(['-i', sfx.path])
            
            # Build filter complex for audio mixing
            filter_complex = self._build_audio_filter(music, sfx_list, total_duration)
            
            # Output settings
            output_cmd = [
                '-vf', f"scale={settings.resolution.split('x')[0]}:{settings.resolution.split('x')[1]},fps={settings.fps}",
                '-c:v', settings.codec,
                '-crf', str(settings.crf),
                '-preset', settings.preset,
                '-c:a', settings.audio_codec,
                '-b:a', settings.audio_bitrate,
                '-pix_fmt', settings.pixel_format,
            ]
            
            # Map outputs
            if filter_complex:
                cmd.extend(['-filter_complex', filter_complex])
                cmd.extend(['-map', '0:v'])
                if 'mixed' in filter_complex:
                    cmd.extend(['-map', '[mixed]'])
                elif music:
                    cmd.extend(['-map', '1:a'])
                else:
                    cmd.extend(['-map', '0:a'])
            else:
                cmd.extend(['-map', '0:v', '-map', '0:a'])
            
            cmd.extend(output_cmd)
            cmd.append(output_path)
            
            # Execute FFmpeg
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=7200)
            
            if result.returncode == 0:
                return AssemblyResult(
                    success=True,
                    output_path=output_path,
                    message=f"Video assembled successfully: {output_path}",
                    duration_seconds=total_duration
                )
            else:
                error_msg = result.stderr[-2000:] if result.stderr else "Unknown error"
                return AssemblyResult(
                    success=False,
                    output_path="",
                    message="FFmpeg assembly failed",
                    error=error_msg
                )
        
        except subprocess.TimeoutExpired:
            return AssemblyResult(
                success=False,
                output_path="",
                message="Assembly timed out",
                error="FFmpeg took too long to complete"
            )
        except Exception as e:
            return AssemblyResult(
                success=False,
                output_path="",
                message="Assembly failed with exception",
                error=str(e)
            )
        finally:
            # Cleanup temp files
            for temp_seg in temp_segments:
                if os.path.exists(temp_seg):
                    os.unlink(temp_seg)
            if concat_file and os.path.exists(concat_file):
                os.unlink(concat_file)
            if os.path.exists(temp_dir):
                os.rmdir(temp_dir)
    
    def assemble_from_edit_plan(
        self,
        edit_plan_path: str,
        output_path: str,
        settings: OutputSettings = None
    ) -> AssemblyResult:
        """
        Assemble video from an edit plan JSON file.
        
        Args:
            edit_plan_path: Path to edit plan JSON
            output_path: Path for the output video
            settings: Output settings
            
        Returns:
            AssemblyResult with success status and details
        """
        try:
            with open(edit_plan_path, 'r', encoding='utf-8') as f:
                plan = json.load(f)
            
            # Parse segments
            segments = []
            for seg_data in plan.get("segments", []):
                segments.append(VideoSegment(
                    path=seg_data["path"],
                    start_time=seg_data.get("start_time", 0.0),
                    duration=seg_data["duration"],
                    type=seg_data.get("type", "a-roll")
                ))
            
            # Parse music
            music_data = plan.get("music")
            music = None
            if music_data:
                music = AudioTrack(
                    path=music_data["path"],
                    start_time=music_data.get("start_time", 0.0),
                    duration=music_data.get("duration"),
                    volume=music_data.get("volume", 1.0),
                    fade_in=music_data.get("fade_in", 0.0),
                    fade_out=music_data.get("fade_out", 0.0)
                )
            
            # Parse SFX
            sfx_list = []
            for sfx_data in plan.get("sfx", []):
                sfx_list.append(AudioTrack(
                    path=sfx_data["path"],
                    start_time=sfx_data.get("start_time", 0.0),
                    duration=sfx_data.get("duration"),
                    volume=sfx_data.get("volume", 1.0)
                ))
            
            return self.assemble_video(segments, output_path, music, sfx_list, settings)
        
        except json.JSONDecodeError as e:
            return AssemblyResult(
                success=False,
                output_path="",
                message="Invalid edit plan format",
                error=f"JSON error: {str(e)}"
            )
        except KeyError as e:
            return AssemblyResult(
                success=False,
                output_path="",
                message="Missing required field in edit plan",
                error=f"Key error: {str(e)}"
            )
        except Exception as e:
            return AssemblyResult(
                success=False,
                output_path="",
                message="Failed to parse edit plan",
                error=str(e)
            )
    
    def assemble_from_source_video_with_edit_plan(
        self,
        edit_plan_path: str,
        source_video: str,
        output_path: str,
        settings: OutputSettings = None
    ) -> AssemblyResult:
        """
        Assemble video from an edit plan JSON file using a single source video.
        
        Args:
            edit_plan_path: Path to edit plan JSON
            source_video: Path to the source video file
            output_path: Path for the output video
            settings: Output settings
            
        Returns:
            AssemblyResult with success status and details
        """
        try:
            with open(edit_plan_path, 'r', encoding='utf-8') as f:
                plan = json.load(f)
            
            # Parse segments
            segments = []
            for seg_data in plan.get("segments", []):
                segments.append(VideoSegment(
                    path=seg_data.get("path", source_video),
                    start_time=seg_data.get("start_time", 0.0),
                    duration=seg_data["duration"],
                    type=seg_data.get("type", "a-roll")
                ))
            
            # Parse music
            music_data = plan.get("music")
            music = None
            if music_data:
                music = AudioTrack(
                    path=music_data["path"],
                    start_time=music_data.get("start_time", 0.0),
                    duration=music_data.get("duration"),
                    volume=music_data.get("volume", 1.0),
                    fade_in=music_data.get("fade_in", 0.0),
                    fade_out=music_data.get("fade_out", 0.0)
                )
            
            # Parse SFX
            sfx_list = []
            for sfx_data in plan.get("sfx", []):
                sfx_list.append(AudioTrack(
                    path=sfx_data["path"],
                    start_time=sfx_data.get("start_time", 0.0),
                    duration=sfx_data.get("duration"),
                    volume=sfx_data.get("volume", 1.0)
                ))
            
            return self.assemble_from_source_video(segments, source_video, output_path, music, sfx_list, settings)
        
        except json.JSONDecodeError as e:
            return AssemblyResult(
                success=False,
                output_path="",
                message="Invalid edit plan format",
                error=f"JSON error: {str(e)}"
            )
        except KeyError as e:
            return AssemblyResult(
                success=False,
                output_path="",
                message="Missing required field in edit plan",
                error=f"Key error: {str(e)}"
            )
        except Exception as e:
            return AssemblyResult(
                success=False,
                output_path="",
                message="Failed to parse edit plan",
                error=str(e)
            )


def main():
    """Main entry point for CLI usage."""
    parser = argparse.ArgumentParser(
        description="FFmpeg Assembly Pipeline - Concatenates video segments"
    )
    parser.add_argument(
        "segments_json",
        help="Path to segments JSON or edit plan JSON"
    )
    parser.add_argument(
        "output_path",
        help="Path for the output video"
    )
    parser.add_argument(
        "-s", "--source-video",
        default=None,
        help="Path to the source video file (used when all segments come from the same source)"
    )
    parser.add_argument(
        "-st", "--settings",
        default=None,
        help="Optional path to settings JSON"
    )
    
    args = parser.parse_args()
    
    segments_path = args.segments_json
    output_path = args.output_path
    source_video = args.source_video
    settings_path = args.settings
    
    # Load settings if provided
    settings = None
    if settings_path and os.path.exists(settings_path):
        with open(settings_path, 'r', encoding='utf-8') as f:
            settings_data = json.load(f)
            settings = OutputSettings(
                resolution=settings_data.get("resolution", "1920x1080"),
                fps=settings_data.get("fps", 30),
                bitrate=settings_data.get("bitrate", "10M"),
                crf=settings_data.get("crf", 23),
                preset=settings_data.get("preset", "medium")
            )
    
    # Initialize assembler
    assembler = FFmpegAssembler()
    
    # Check if it's an edit plan or segments list
    with open(segments_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    if source_video:
        # Use source video mode - parse edit plan and use source video for all segments
        if "segments" in data:
            result = assembler.assemble_from_source_video_with_edit_plan(
                segments_path, source_video, output_path, settings
            )
        else:
            # Simple segments format with source video
            segments = []
            for seg_data in data:
                segments.append(VideoSegment(
                    path=source_video,
                    start_time=seg_data.get("start_time", 0.0),
                    duration=seg_data["duration"],
                    type=seg_data.get("type", "a-roll")
                ))
            
            music_data = data.get("music")
            music = None
            if music_data:
                music = AudioTrack(
                    path=music_data["path"],
                    start_time=music_data.get("start_time", 0.0),
                    duration=music_data.get("duration"),
                    volume=music_data.get("volume", 1.0)
                )
            
            sfx_list = []
            for sfx_data in data.get("sfx", []):
                sfx_list.append(AudioTrack(
                    path=sfx_data["path"],
                    start_time=sfx_data.get("start_time", 0.0),
                    duration=sfx_data.get("duration"),
                    volume=sfx_data.get("volume", 1.0)
                ))
            
            result = assembler.assemble_from_source_video(
                segments, source_video, output_path, music, sfx_list, settings
            )
    elif "segments" in data:
        # Edit plan format - use existing path-based assembly
        result = assembler.assemble_from_edit_plan(segments_path, output_path, settings)
    else:
        # Simple segments format
        segments = []
        for seg_data in data:
            segments.append(VideoSegment(
                path=seg_data["path"],
                start_time=seg_data.get("start_time", 0.0),
                duration=seg_data["duration"],
                type=seg_data.get("type", "a-roll")
            ))
        
        music_data = data.get("music")
        music = None
        if music_data:
            music = AudioTrack(
                path=music_data["path"],
                start_time=music_data.get("start_time", 0.0),
                duration=music_data.get("duration"),
                volume=music_data.get("volume", 1.0)
            )
        
        sfx_list = []
        for sfx_data in data.get("sfx", []):
            sfx_list.append(AudioTrack(
                path=sfx_data["path"],
                start_time=sfx_data.get("start_time", 0.0),
                duration=sfx_data.get("duration"),
                volume=sfx_data.get("volume", 1.0)
            ))
        
        result = assembler.assemble_video(segments, output_path, music, sfx_list, settings)
    
    # Output result as JSON
    output = {
        "success": result.success,
        "output_path": result.output_path,
        "message": result.message,
        "duration_seconds": result.duration_seconds
    }
    if result.error:
        output["error"] = result.error
    
    print(json.dumps(output, indent=2))
    
    if result.success:
        print(f"\n[OK] Assembly complete: {output_path}")
        print(f"  Duration: {result.duration_seconds:.2f}s")
    else:
        print(f"\n[FAIL] Assembly failed: {result.error}")
        sys.exit(1)


if __name__ == '__main__':
    main()
