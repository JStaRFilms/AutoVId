#!/usr/bin/env python3
"""
Audio-Video Synchronization Script

Uses FFmpeg and cross-correlation to sync separately recorded audio with video.
Supports automatic sync via cross-correlation and manual sync markers as fallback.
"""

import subprocess
import json
import re
import os
import tempfile
from dataclasses import dataclass
from typing import Optional, Tuple
import sys
import numpy as np
import wave


@dataclass
class SyncResult:
    offset_seconds: float
    confidence: float
    method: str
    success: bool
    message: str


def extract_audio(video_path: str, output_path: str) -> bool:
    """
    Extract audio track from video using FFmpeg.
    
    Args:
        video_path: Path to video file
        output_path: Path for extracted audio
    
    Returns:
        True if successful, False otherwise
    """
    try:
        cmd = [
            'ffmpeg', '-y',
            '-i', video_path,
            '-vn',
            '-acodec', 'pcm_s16le',
            '-ar', '16000',
            '-ac', '1',
            output_path
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        return result.returncode == 0
    except subprocess.TimeoutExpired:
        return False
    except Exception:
        return False


def load_audio_waveform(audio_path: str) -> Tuple[np.ndarray, int]:
    """
    Load audio file and return waveform as numpy array.
    
    Args:
        audio_path: Path to audio file
    
    Returns:
        Tuple of (waveform array, sample rate)
    """
    try:
        with wave.open(audio_path, 'rb') as wf:
            n_frames = wf.getnframes()
            n_channels = wf.getnchannels()
            sample_width = wf.getsampwidth()
            sample_rate = wf.getframerate()
            
            # Read frames and convert to numpy array
            raw_data = wf.readframes(n_frames)
            if sample_width == 2:
                dtype = np.int16
            elif sample_width == 4:
                dtype = np.int32
            else:
                dtype = np.uint8
            
            waveform = np.frombuffer(raw_data, dtype=dtype)
            
            # Convert to mono if stereo
            if n_channels > 1:
                waveform = waveform.reshape(-1, n_channels).mean(axis=1)
            
            # Normalize to float in range [-1, 1]
            waveform = waveform.astype(np.float32)
            max_val = np.max(np.abs(waveform))
            if max_val > 0:
                waveform = waveform / max_val
            
            return waveform, sample_rate
    except Exception:
        return np.array([]), 0


def find_offset_cross_correlation(
    video_audio: np.ndarray,
    separate_audio: np.ndarray,
    sample_rate: int
) -> Tuple[float, float]:
    """
    Find offset using normalized cross-correlation.
    
    Args:
        video_audio: Waveform from video's audio track
        separate_audio: Waveform from separate audio file
        sample_rate: Sample rate of audio
    
    Returns:
        Tuple of (offset_seconds, confidence)
    """
    try:
        # Normalize both signals
        video_norm = video_audio - np.mean(video_audio)
        audio_norm = separate_audio - np.mean(separate_audio)
        
        # Use only a portion for correlation to speed up
        max_samples = min(len(video_norm), len(audio_norm), 300000)  # ~18 seconds at 16kHz
        video_subset = video_norm[:max_samples]
        audio_subset = audio_norm[:max_samples]
        
        # Compute cross-correlation
        correlation = np.correlate(video_subset, audio_subset, mode='full')
        
        # Find the peak
        max_idx = np.argmax(correlation)
        correlation_max = np.max(correlation)
        
        # Normalize confidence
        norm_factor = np.sqrt(np.sum(video_subset**2) * np.sum(audio_subset**2))
        if norm_factor > 0:
            confidence = correlation_max / norm_factor
        else:
            confidence = 0.0
        
        # Calculate offset in seconds
        # Cross-correlation result length is len(video) + len(audio) - 1
        # Peak at index max_idx, where max_idx = len(video) + offset - 1
        offset_samples = max_idx - len(video_subset) + 1
        offset_seconds = offset_samples / sample_rate
        
        return offset_seconds, min(float(confidence), 1.0)
    except Exception:
        return 0.0, 0.0


def parse_sync_marker(script_path: str) -> Optional[float]:
    """
    Parse manual sync marker from script file.
    
    Args:
        script_path: Path to script file
    
    Returns:
        Offset in seconds if marker found, None otherwise
    """
    try:
        # First check if path exists
        if not os.path.exists(script_path):
            return None
        
        with open(script_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Look for sync marker pattern: [SYNC: HH:MM:SS] or [SYNC: MM:SS]
        pattern = r'\[SYNC:\s*(\d{1,2}):(\d{2})(?::(\d{2}))?\]'
        match = re.search(pattern, content, re.IGNORECASE)
        
        if match:
            hours = int(match.group(1))
            minutes = int(match.group(2))
            seconds = int(match.group(3)) if match.group(3) else 0
            return hours * 3600 + minutes * 60 + seconds
        
        return None
    except Exception:
        return None


def create_synced_video(
    video_path: str,
    audio_path: str,
    offset_seconds: float,
    output_path: str
) -> bool:
    """
    Create new video with synced audio using FFmpeg.
    
    Args:
        video_path: Path to video file
        audio_path: Path to audio file
        offset_seconds: Audio offset (positive = audio starts later)
        output_path: Path for synced output
    
    Returns:
        True if successful, False otherwise
    """
    try:
        # Use -itsoffset BEFORE the input it applies to (audio file is index 1)
        cmd = [
            'ffmpeg', '-y',
            '-i', video_path,
            '-itsoffset', str(offset_seconds),
            '-i', audio_path,
            '-c:v', 'copy',
            '-c:a', 'aac',
            '-map', '0:v:0',
            '-map', '1:a:0',
            output_path
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        if result.returncode != 0:
            print(f"FFmpeg stderr: {result.stderr}")
        return result.returncode == 0
    except subprocess.TimeoutExpired:
        return False
    except Exception as e:
        print(f"Error: {e}")
        return False


def create_compressed_audio(
    video_path: str,
    audio_path: str,
    offset_seconds: float,
    output_path: str
) -> bool:
    """
    Create compressed audio for transcription (under 25MB limit).
    
    Args:
        video_path: Path to video file (unused, for consistency)
        audio_path: Path to audio file
        offset_seconds: Audio offset (unused, audio is already synced)
        output_path: Path for compressed output (should be .mp3)
    
    Returns:
        True if successful, False otherwise
    """
    try:
        # Create compressed mono 16kHz MP3 at 32kbps for transcription
        # This keeps file size small while maintaining speech quality
        cmd = [
            'ffmpeg', '-y',
            '-i', audio_path,
            '-ac', '1',  # Mono
            '-ar', '16000',  # 16kHz sample rate  
            '-b:a', '32k',  # 32 kbps bitrate
            output_path
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        return result.returncode == 0
    except Exception:
        return False



def sync_audio(
    video_path: str,
    audio_path: str,
    script_path: Optional[str] = None
) -> SyncResult:
    """
    Main sync function that tries automatic sync first, then falls back to manual.
    
    Args:
        video_path: Path to video file
        audio_path: Path to separate audio file
        script_path: Optional path to script with [SYNC: HH:MM:SS] marker
    
    Returns:
        SyncResult with offset, confidence, and method
    """
    # Check if files exist
    if not os.path.exists(video_path):
        return SyncResult(
            offset_seconds=0.0,
            confidence=0.0,
            method='none',
            success=False,
            message=f'Video file not found: {video_path}'
        )
    
    if not os.path.exists(audio_path):
        return SyncResult(
            offset_seconds=0.0,
            confidence=0.0,
            method='none',
            success=False,
            message=f'Audio file not found: {audio_path}'
        )
    
    # Create temporary directory for extracted audio
    with tempfile.TemporaryDirectory() as temp_dir:
        video_audio_path = os.path.join(temp_dir, 'video_audio.wav')
        
        # Extract audio from video
        if not extract_audio(video_path, video_audio_path):
            return SyncResult(
                offset_seconds=0.0,
                confidence=0.0,
                method='cross-correlation',
                success=False,
                message='Failed to extract audio from video'
            )
        
        # Try cross-correlation sync
        video_waveform, sample_rate = load_audio_waveform(video_audio_path)
        audio_waveform, _ = load_audio_waveform(audio_path)
        
        if len(video_waveform) > 0 and len(audio_waveform) > 0:
            offset_seconds, confidence = find_offset_cross_correlation(
                video_waveform, audio_waveform, sample_rate
            )
            
            if confidence >= 0.5:  # Reasonable confidence threshold
                return SyncResult(
                    offset_seconds=offset_seconds,
                    confidence=confidence,
                    method='cross-correlation',
                    success=True,
                    message=f'Automatic sync successful (confidence: {confidence:.2%})'
                )
        
        # Fallback: try manual sync marker
        if script_path:
            manual_offset = parse_sync_marker(script_path)
            if manual_offset is not None:
                return SyncResult(
                    offset_seconds=manual_offset,
                    confidence=1.0,
                    method='manual',
                    success=True,
                    message=f'Manual sync marker found: {manual_offset:.1f}s'
                )
        
        # Could not sync
        return SyncResult(
            offset_seconds=0.0,
            confidence=0.0,
            method='cross-correlation',
            success=False,
            message='Could not sync automatically. Add [SYNC: HH:MM:SS] marker to script.'
        )


def main():
    """Main entry point."""
    if len(sys.argv) < 4:
        print("Usage: python sync-audio.py <video_path> <audio_path> <output_path> [script_path]")
        print("  video_path: Path to video file")
        print("  audio_path: Path to separate audio file")
        print("  output_path: Path for synced output video")
        print("  script_path: Optional path to script with [SYNC: HH:MM:SS] marker")
        sys.exit(1)
    
    video_path = sys.argv[1]
    audio_path = sys.argv[2]
    output_path = sys.argv[3]
    script_path = sys.argv[4] if len(sys.argv) > 4 else None
    
    # Perform sync analysis
    result = sync_audio(video_path, audio_path, script_path)
    
    # Output result as JSON
    print(json.dumps({
        'success': result.success,
        'offset_seconds': result.offset_seconds,
        'confidence': result.confidence,
        'method': result.method,
        'message': result.message
    }))
    
    # If sync was successful, create the synced video
    if result.success:
        print(f"\nCreating synced video with offset {result.offset_seconds:.2f}s...")
        if create_synced_video(video_path, audio_path, result.offset_seconds, output_path):
            print(f"Success! Output saved to: {output_path}")
            
            # Also create compressed audio for transcription
            compressed_audio_path = output_path.replace('.mp4', '_compressed.mp3')
            print(f"\nCreating compressed audio for transcription...")
            if create_compressed_audio(video_path, audio_path, result.offset_seconds, compressed_audio_path):
                print(f"Compressed audio saved to: {compressed_audio_path}")
            else:
                print("Warning: Failed to create compressed audio for transcription")
        else:
            print("Failed to create synced video")
            # Print FFmpeg error for debugging
            print("\n=== Debug: FFmpeg Command ===")
            cmd = [
                'ffmpeg', '-y',
                '-i', video_path,
                '-i', audio_path,
                '-itsoffset', str(result.offset_seconds),
                '-c:v', 'copy',
                '-c:a', 'aac',
                '-map', '0:v:0',
                '-map', '1:a:0',
                '-async', '1',
                output_path
            ]
            print(' '.join(cmd))
            sys.exit(1)
    else:
        print(f"\nSync failed: {result.message}")
        sys.exit(1)


if __name__ == '__main__':
    main()
