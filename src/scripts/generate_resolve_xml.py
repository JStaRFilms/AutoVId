#!/usr/bin/env python3
"""
DaVinci Resolve XML Export

Generates FCPXML 1.8 compatible with DaVinci Resolve.
"""

import io
import sys

# Force UTF-8 encoding for Windows
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

import json
import os
import sys
import argparse
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from xml.etree.ElementTree import Element, SubElement, tostring, ElementTree
from xml.dom import minidom
from datetime import datetime


@dataclass
class TimelineClip:
    """Represents a clip on the timeline."""
    media_path: str
    track: str  # 'Video', 'Audio1', 'Audio2', etc.
    start_time: float  # Timeline start in seconds
    duration: float
    name: str
    media_start: float = 0.0  # Start point in media file (seconds)
    source_name: Optional[str] = None  # Original filename without path


@dataclass
class TimelineGap:
    """Represents a gap on the timeline."""
    track: str
    start_time: float
    duration: float


@dataclass
class AudioMix:
    """Audio track configuration."""
    track_name: str
    volume: float = 1.0
    muted: bool = False


@dataclass
class ResolveProject:
    """Project configuration for XML export."""
    name: str = "AutoVId Project"
    width: int = 1920
    height: int = 1080
    frame_rate: float = 30.0
    audio_rate: float = 48000
    audio_depth: int = 24
    tc_start: int = 0  # Timecode start in frames


@dataclass
class XMLExportResult:
    """Result of the XML export operation."""
    success: bool
    output_path: str
    message: str
    clip_count: int = 0
    duration_seconds: float = 0.0
    error: Optional[str] = None


class ResolveXMLGenerator:
    """Generates FCPXML 1.8 for DaVinci Resolve."""
    
    # FCPXML 1.8 namespace
    FCP_XML_VERSION = "1.8"
    APPLE_NAMESPACE = "http://www.apple.com/"
    FCPE_NAMESPACE = "http://www.apple.com/final-cut-pro/extensions/"
    
    def __init__(self, project: ResolveProject = None):
        """
        Initialize the XML generator.
        
        Args:
            project: Project configuration
        """
        self.project = project or ResolveProject()
        self.clips: List[TimelineClip] = []
        self.gaps: List[TimelineGap] = []
        self.audio_mixes: List[AudioMix] = []
    
    def add_clip(self, clip: TimelineClip) -> None:
        """Add a clip to the timeline."""
        self.clips.append(clip)
    
    def add_gap(self, gap: TimelineGap) -> None:
        """Add a gap to the timeline."""
        self.gaps.append(gap)
    
    def add_audio_mix(self, mix: AudioMix) -> None:
        """Add audio mix configuration."""
        self.audio_mixes.append(mix)
    
    def _frames_to_tc(self, frames: int) -> str:
        """Convert frames to timecode string."""
        total_seconds = frames / self.project.frame_rate
        hours = int(total_seconds // 3600)
        minutes = int((total_seconds % 3600) // 60)
        seconds = int(total_seconds % 60)
        frame_num = int(frames % self.project.frame_rate)
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}:{frame_num:02d}"
    
    def _seconds_to_frames(self, seconds: float) -> int:
        """Convert seconds to frames."""
        return int(round(seconds * self.project.frame_rate))
    
    def _format_timestamp(self) -> str:
        """Format current timestamp for XML."""
        return datetime.now().strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
    
    def _generate_sequence(self) -> Element:
        """Generate the sequence element."""
        total_duration = self._calculate_duration()
        total_frames = self._seconds_to_frames(total_duration)
        
        # Root sequence element with proper attributes
        sequence = Element(
            "sequence",
            {
                "id": "seq1",
                "uid": self._generate_uid(),
                "updateStamp": self._format_timestamp()
            }
        )
        
        # Sequence name
        name_elem = SubElement(sequence, "name")
        name_elem.text = self.project.name
        
        # Duration
        duration_elem = SubElement(sequence, "duration")
        duration_elem.text = str(total_frames)
        
        # Rate element with nested timebase
        rate_elem = SubElement(sequence, "rate")
        timebase_elem = SubElement(rate_elem, "timebase")
        timebase_elem.text = str(int(self.project.frame_rate))
        ntsc_elem = SubElement(rate_elem, "ntsc")
        ntsc_elem.text = "FALSE"
        
        # Audio timebase
        audio_timebase_elem = SubElement(sequence, "audioTimebase")
        audio_timebase_elem.text = str(int(self.project.frame_rate))
        
        # Timecode block
        timecode_elem = SubElement(sequence, "timecode")
        tc_string_elem = SubElement(timecode_elem, "string")
        tc_string_elem.text = self._frames_to_tc(self.project.tc_start)
        tc_frame_elem = SubElement(timecode_elem, "frame")
        tc_frame_elem.text = str(self.project.tc_start)
        tc_rate_elem = SubElement(timecode_elem, "rate")
        tc_timebase_elem = SubElement(tc_rate_elem, "timebase")
        tc_timebase_elem.text = str(int(self.project.frame_rate))
        
        # Start timecode
        tc_start_elem = SubElement(sequence, "start")
        tc_start_elem.text = str(self.project.tc_start)
        
        # Media-rep
        media_rep = SubElement(sequence, "media-rep")
        media_rep_id = SubElement(media_rep, "media-rep-id")
        media_rep_id.text = self._generate_uid()
        media_rep_uid = SubElement(media_rep, "media-rep-uid")
        media_rep_uid.text = self._generate_uid()
        
        return sequence
    
    def _generate_uid(self) -> str:
        """Generate a unique ID."""
        import uuid
        return str(uuid.uuid4()).upper()
    
    def _generate_media_pool(self) -> Dict[str, Element]:
        """Generate media pool elements and return file refs."""
        media_pool = Element("media")
        video = SubElement(media_pool, "video")
        audio = SubElement(media_pool, "audio")
        
        file_refs = {}
        
        # Collect unique media files
        media_files = {}
        for clip in self.clips:
            if clip.media_path not in media_files:
                media_files[clip.media_path] = {
                    "name": clip.source_name or os.path.basename(clip.media_path),
                    "type": "video" if clip.track == "Video" else "audio"
                }
        
        # Create file elements
        for media_path, media_info in media_files.items():
            file_elem = SubElement(video if media_info["type"] == "video" else audio, "file")
            file_id = self._generate_uid()
            file_elem.set("id", f"file-{file_id}")
            file_elem.set("uid", file_id)
            
            # File name
            name_elem = SubElement(file_elem, "name")
            name_elem.text = media_info["name"]
            
            # File path
            pathurl_elem = SubElement(file_elem, "pathurl")
            pathurl_elem.text = self._path_to_url(media_path)
            
            # Rate element for file
            file_rate_elem = SubElement(file_elem, "rate")
            file_timebase_elem = SubElement(file_rate_elem, "timebase")
            file_timebase_elem.text = str(int(self.project.frame_rate))
            
            # Media element with video/audio info
            media_elem = SubElement(file_elem, "media")
            
            if media_info["type"] == "video":
                video_elem = SubElement(media_elem, "video")
                video_duration_elem = SubElement(video_elem, "duration")
                video_duration_elem.text = "0"
            
            audio_elem = SubElement(media_elem, "audio")
            audio_channel_elem = SubElement(audio_elem, "channelcount")
            audio_channel_elem.text = "2"
            audio_duration_elem = SubElement(audio_elem, "duration")
            audio_duration_elem.text = "0"
            
            file_refs[media_path] = f"file-{file_id}"
        
        return {"media": media_pool, "file_refs": file_refs}
    
    def _path_to_url(self, path: str) -> str:
        """Convert file path to file URL."""
        if path.startswith("/"):
            return f"file://{path}"
        return f"file:///{os.path.abspath(path)}"
    
    def _create_file_element(self, media_path: str, clip: TimelineClip = None) -> Element:
        """Create an inline file element with full definition."""
        file_elem = Element("file")
        file_id = self._generate_uid()
        file_elem.set("id", f"file-{file_id}")
        file_elem.set("uid", file_id)
        
        # File name
        name_elem = SubElement(file_elem, "name")
        name = clip.source_name or os.path.basename(media_path) if clip else os.path.basename(media_path)
        name_elem.text = name
        
        # File path
        pathurl_elem = SubElement(file_elem, "pathurl")
        pathurl_elem.text = self._path_to_url(media_path)
        
        # Rate element for file
        file_rate_elem = SubElement(file_elem, "rate")
        file_timebase_elem = SubElement(file_rate_elem, "timebase")
        file_timebase_elem.text = str(int(self.project.frame_rate))
        
        # Media element with video/audio info
        media_elem = SubElement(file_elem, "media")
        
        # Determine if video or audio
        is_video = clip.track == "Video" if clip else True
        
        if is_video:
            video_elem = SubElement(media_elem, "video")
            video_duration_frames = self._seconds_to_frames(clip.duration) if clip else 0
            video_duration_elem = SubElement(video_elem, "duration")
            video_duration_elem.text = str(video_duration_frames)
        
        audio_elem = SubElement(media_elem, "audio")
        audio_channel_elem = SubElement(audio_elem, "channelcount")
        audio_channel_elem.text = "2"
        audio_duration_frames = self._seconds_to_frames(clip.duration) if clip else 0
        audio_duration_elem = SubElement(audio_elem, "duration")
        audio_duration_elem.text = str(audio_duration_frames)
        
        return file_elem
    
    def _generate_track(
        self,
        track_type: str,
        track_name: str,
        clips: List[TimelineClip],
        gaps: List[TimelineGap],
        file_refs: Dict[str, str]
    ) -> Element:
        """Generate a track element with clips."""
        track = Element("track")
        
        # Add gaps first
        for gap in sorted(gaps, key=lambda g: g.start_time):
            if gap.track == track_name:
                gap_elem = SubElement(track, "gap")
                start_frames = self._seconds_to_frames(gap.start_time)
                duration_frames = self._seconds_to_frames(gap.duration)
                
                start_elem = SubElement(gap_elem, "start")
                start_elem.text = str(start_frames)
                
                duration_elem = SubElement(gap_elem, "duration")
                duration_elem.text = str(duration_frames)
        
        # Add clips
        for clip in sorted(clips, key=lambda c: c.start_time):
            if clip.track == track_name:
                clip_elem = self._create_clip_element(clip, file_refs)
                track.append(clip_elem)
        
        return track
    
    def _create_clip_element(
        self,
        clip: TimelineClip,
        file_refs: Dict[str, str]
    ) -> Element:
        """Create a clipitem element."""
        clipitem = Element("clipitem", {"id": f"clip-{self._generate_uid()}"})
        
        # Clip name
        name_elem = SubElement(clipitem, "name")
        name_elem.text = clip.name
        
        # Inline file definition (not reference)
        file_elem = self._create_file_element(clip.media_path, clip)
        clipitem.append(file_elem)
        
        # Timing
        start_frames = self._seconds_to_frames(clip.start_time)
        end_frames = self._seconds_to_frames(clip.start_time + clip.duration)
        clip_start_frames = self._seconds_to_frames(clip.media_start)
        clip_end_frames = clip_start_frames + self._seconds_to_frames(clip.duration)
        
        start_elem = SubElement(clipitem, "start")
        start_elem.text = str(start_frames)
        
        end_elem = SubElement(clipitem, "end")
        end_elem.text = str(end_frames)
        
        # In/out points for source
        in_elem = SubElement(clipitem, "in")
        in_elem.text = str(clip_start_frames)
        
        out_elem = SubElement(clipitem, "out")
        out_elem.text = str(clip_end_frames)
        
        return clipitem
    
    def generate_xml(self, output_path: str) -> XMLExportResult:
        """
        Generate FCPXML 1.8 compatible with DaVinci Resolve.
        
        Args:
            output_path: Path for the output XML file
            
        Returns:
            XMLExportResult with success status and details
        """
        try:
            # Calculate duration
            total_duration = self._calculate_duration()
            if not self.clips:
                return XMLExportResult(
                    success=False,
                    output_path="",
                    message="No clips to export",
                    error="Empty timeline"
                )
            
            # Generate media pool and file references
            media_pool_data = self._generate_media_pool()
            file_refs = media_pool_data["file_refs"]
            
            # Create root element
            root = Element("xmeml", version="5")
            root.set("xmlns:fcpx", "http://www.apple.com/final-cut-pro/properties/1.0")
            root.set("xmlns:dc", "http://purl.org/dc/elements/1.1/")
            root.set("xmlns:xsi", "http://www.w3.org/2001/XMLSchema-instance")
            
            # Sequence element
            sequence = self._generate_sequence()
            root.append(sequence)
            
            # Media element
            media = SubElement(sequence, "media")
            
            # Video section
            video = SubElement(media, "video")
            
            # Get video and audio clips
            video_clips = [c for c in self.clips if c.track == "Video"]
            audio_clips = [c for c in self.clips if c.track.startswith("Audio")]
            
            video_gaps = [g for g in self.gaps if g.track == "Video"]
            audio_gaps = [g for g in self.gaps if g.track.startswith("Audio")]
            
            # Video track
            video_track = self._generate_track("Video", "Video", video_clips, video_gaps, file_refs)
            video.append(video_track)
            
            # Audio section
            audio = SubElement(media, "audio")
            
            # Group audio clips by track
            audio_tracks = {}
            for clip in audio_clips:
                if clip.track not in audio_tracks:
                    audio_tracks[clip.track] = []
                audio_tracks[clip.track].append(clip)
            
            # Create audio tracks
            for track_name, clips in audio_tracks.items():
                track = self._generate_track("Audio", track_name, clips, audio_gaps, file_refs)
                
                # Add track name
                track_name_elem = SubElement(track, "name")
                track_name_elem.text = track_name
                
                # Add audio configuration
                audio_info = SubElement(track, "audio")
                output_bus = SubElement(audio_info, "output")
                bus_output = SubElement(output_bus, "bus")
                bus_output.set("index", "0")
                bus_output.set("outputname", track_name)
                
                audio.append(track)
            
            # Media pool
            media_pool = SubElement(sequence, "media-rep")
            media_pool_id = SubElement(media_pool, "media-rep-id")
            media_pool_id.text = self._generate_uid()
            
            # Pretty print the XML
            xml_str = tostring(root, encoding="unicode")
            dom = minidom.parseString(xml_str)
            xml_pretty = dom.toprettyxml(indent="  ", encoding=None)
            
            # Remove extra blank lines
            lines = xml_pretty.split('\n')
            lines = [line for line in lines if line.strip()]
            xml_final = '\n'.join(lines)
            
            # Write to file
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(xml_final)
            
            return XMLExportResult(
                success=True,
                output_path=output_path,
                message=f"XML exported successfully: {output_path}",
                clip_count=len(self.clips),
                duration_seconds=total_duration
            )
        
        except Exception as e:
            return XMLExportResult(
                success=False,
                output_path="",
                message="XML export failed",
                error=str(e)
            )
    
    def _calculate_duration(self) -> float:
        """Calculate total timeline duration."""
        if not self.clips:
            return 0.0
        
        max_end = 0.0
        for clip in self.clips:
            clip_end = clip.start_time + clip.duration
            if clip_end > max_end:
                max_end = clip_end
        
        for gap in self.gaps:
            gap_end = gap.start_time + gap.duration
            if gap_end > max_end:
                max_end = gap_end
        
        return max_end
    
    def export_from_edit_plan(self, edit_plan_path: str, output_path: str) -> XMLExportResult:
        """
        Export XML from an edit plan JSON file.
        
        Args:
            edit_plan_path: Path to edit plan JSON
            output_path: Path for the output XML file
            
        Returns:
            XMLExportResult with success status and details
        """
        try:
            with open(edit_plan_path, 'r', encoding='utf-8') as f:
                plan = json.load(f)
            
            # Parse project settings from plan
            if "project" in plan:
                project_data = plan["project"]
                self.project = ResolveProject(
                    name=project_data.get("name", "AutoVId Project"),
                    width=project_data.get("width", 1920),
                    height=project_data.get("height", 1080),
                    frame_rate=project_data.get("frame_rate", 30.0),
                    tc_start=project_data.get("tc_start", 0)
                )
            
            # Parse clips
            for clip_data in plan.get("segments", []):
                self.add_clip(TimelineClip(
                    media_path=clip_data["path"],
                    track=clip_data.get("track", "Video"),
                    start_time=clip_data.get("start_time", 0.0),
                    duration=clip_data["duration"],
                    name=clip_data.get("name", os.path.basename(clip_data["path"])),
                    media_start=clip_data.get("media_start", 0.0),
                    source_name=clip_data.get("source_name")
                ))
            
            # Parse additional tracks (music, SFX)
            if "music" in plan:
                music = plan["music"]
                self.add_clip(TimelineClip(
                    media_path=music["path"],
                    track=music.get("track", "Audio1"),
                    start_time=music.get("start_time", 0.0),
                    duration=music.get("duration", self._calculate_duration()),
                    name=music.get("name", os.path.basename(music["path"]))
                ))
            
            if "sfx" in plan:
                for i, sfx in enumerate(plan["sfx"]):
                    self.add_clip(TimelineClip(
                        media_path=sfx["path"],
                        track=sfx.get("track", f"Audio{i + 2}"),
                        start_time=sfx.get("start_time", 0.0),
                        duration=sfx.get("duration", 5.0),
                        name=sfx.get("name", os.path.basename(sfx["path"]))
                    ))
            
            return self.generate_xml(output_path)
        
        except json.JSONDecodeError as e:
            return XMLExportResult(
                success=False,
                output_path="",
                message="Invalid edit plan format",
                error=f"JSON error: {str(e)}"
            )
        except KeyError as e:
            return XMLExportResult(
                success=False,
                output_path="",
                message="Missing required field in edit plan",
                error=f"Key error: {str(e)}"
            )
        except Exception as e:
            return XMLExportResult(
                success=False,
                output_path="",
                message="Failed to parse edit plan",
                error=str(e)
            )


def main():
    """Main entry point for CLI usage."""
    parser = argparse.ArgumentParser(
        description="Generate FCPXML 1.8 for DaVinci Resolve"
    )
    parser.add_argument(
        "edit_plan",
        help="Path to edit plan JSON file"
    )
    parser.add_argument(
        "output",
        help="Path for output XML file"
    )
    parser.add_argument(
        "--name",
        default="AutoVId Project",
        help="Project name (default: AutoVId Project)"
    )
    parser.add_argument(
        "--width",
        type=int,
        default=1920,
        help="Video width (default: 1920)"
    )
    parser.add_argument(
        "--height",
        type=int,
        default=1080,
        help="Video height (default: 1080)"
    )
    parser.add_argument(
        "--fps",
        type=float,
        default=30.0,
        help="Frame rate (default: 30)"
    )
    
    args = parser.parse_args()
    
    # Create project configuration
    project = ResolveProject(
        name=args.name,
        width=args.width,
        height=args.height,
        frame_rate=args.fps
    )
    
    # Initialize generator
    generator = ResolveXMLGenerator(project)
    
    # Export
    result = generator.export_from_edit_plan(args.edit_plan, args.output)
    
    # Output result as JSON
    output = {
        "success": result.success,
        "output_path": result.output_path,
        "message": result.message,
        "clip_count": result.clip_count,
        "duration_seconds": result.duration_seconds
    }
    if result.error:
        output["error"] = result.error
    
    print(json.dumps(output, indent=2))
    
    if result.success:
        print(f"\n[OK] XML exported: {args.output}")
        print(f"  Clips: {result.clip_count}")
        print(f"  Duration: {result.duration_seconds:.2f}s")
    else:
        print(f"\n[FAIL] Export failed: {result.error}")
        sys.exit(1)


if __name__ == '__main__':
    main()
