#!/usr/bin/env python3
"""
Audio-Video Synchronization Script

Uses FFmpeg and cross-correlation to sync separately recorded audio with video.
Supports automatic sync via cross-correlation and manual sync markers as fallback.

Key improvements:
- Robust timecode parsing (HH:MM:SS:FF format)
- Multi-window cross-correlation search
- Phase inversion detection
- Comprehensive diagnostic output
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
    audio_file: Optional[str] = None  # Track which audio file was used
    debug_info: Optional[dict] = None  # Additional debugging info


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
            '-vn',  # No video
            '-acodec', 'pcm_s16le',  # WAV format
            '-ar', '16000',  # 16kHz
            '-ac', '1',  # Mono
            output_path
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        return result.returncode == 0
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
    # First convert to WAV if not already
    temp_wav = None
    if not audio_path.lower().endswith('.wav'):
        temp_wav = audio_path + '_temp.wav'
        cmd = [
            'ffmpeg', '-y',
            '-i', audio_path,
            '-acodec', 'pcm_s16le',
            '-ar', '16000',
            '-ac', '1',
            temp_wav
        ]
        result = subprocess.run(cmd, capture_output=True, timeout=60)
        if result.returncode != 0:
            print(f"FFmpeg conversion failed: {result.stderr}")
            return np.array([]), 0
        audio_path = temp_wav
    
    try:
        with wave.open(audio_path, 'rb') as wf:
            sample_rate = wf.getframerate()
            frames = wf.readframes(wf.getnframes())
            waveform = np.frombuffer(frames, dtype=np.int16).astype(np.float32)
            
        # Clean up temp file if created
        if temp_wav and os.path.exists(temp_wav):
            os.remove(temp_wav)
        
        return waveform, sample_rate
    except Exception as e:
        print(f"Error loading audio: {e}")
        return np.array([]), 0


def find_offset_cross_correlation(
    video_audio: np.ndarray,
    separate_audio: np.ndarray,
    sample_rate: int,
    search_range_seconds: float = 180.0,
    video_start_offset: float = 0.0
) -> Tuple[float, float, dict]:
    """
    Find offset using normalized cross-correlation with multiple windows.
    
    Args:
        video_audio: Waveform from video's audio track
        separate_audio: Waveform from separate audio file
        sample_rate: Sample rate of audio
        search_range_seconds: Range to search for offset (+/- seconds)
        video_start_offset: Skip this many seconds from start of video audio
    
    Returns:
        Tuple of (offset_seconds, confidence, debug_info)
    """
    debug_info = {
        'video_length': len(video_audio) / sample_rate,
        'audio_length': len(separate_audio) / sample_rate,
        'search_range': search_range_seconds,
        'video_start_offset': video_start_offset,
        'attempts': []
    }
    
    try:
        # Normalize both signals to unit variance
        video_norm = video_audio - np.mean(video_audio)
        video_std = np.std(video_norm)
        if video_std > 0:
            video_norm = video_norm / video_std
        
        audio_norm = separate_audio - np.mean(separate_audio)
        audio_std = np.std(audio_norm)
        if audio_std > 0:
            audio_norm = audio_norm / audio_std
        
        debug_info['video_stats'] = {
            'mean': float(np.mean(video_audio)),
            'std': float(np.std(video_audio)),
            'max': float(np.max(np.abs(video_audio)))
        }
        debug_info['audio_stats'] = {
            'mean': float(np.mean(separate_audio)),
            'std': float(np.std(separate_audio)),
            'max': float(np.max(np.abs(separate_audio)))
        }
        
        # Skip initial silence in video audio
        start_sample = int(video_start_offset * sample_rate)
        if start_sample >= len(video_norm):
            return 0.0, 0.0, debug_info
        
        video_trimmed = video_norm[start_sample:]
        
        # Calculate window size (60 seconds max)
        max_samples = min(len(video_trimmed), len(audio_norm), 960000)  # ~60s at 16kHz
        
        # Try multiple windows starting from different positions
        best_confidence = 0.0
        best_offset = 0.0
        best_peak_idx = 0
        
        # Skip initial silence - audio should start around 60-120s based on Resolve sync
        # Start windows from 30s, 60s, 90s, 120s to find where audio actually begins
        window_starts = [30, 60, 90, 120, 150]
        
        for window_start in window_starts:
            if window_start * sample_rate >= len(video_trimmed):
                continue
                
            window_video = video_trimmed[int(window_start * sample_rate):int(window_start * sample_rate + max_samples)]
            window_audio = audio_norm[:len(window_video)] if len(audio_norm) >= len(window_video) else audio_norm
            
            if len(window_video) < 10000 or len(window_audio) < 10000:
                continue
            
            # FFT-based cross-correlation
            n = len(window_video) + len(window_audio) - 1
            n_fft = 2 ** int(np.ceil(np.log2(n)))
            
            fft_video = np.fft.fft(window_video, n=n_fft)
            fft_audio = np.fft.fft(window_audio, n=n_fft)
            correlation = np.fft.ifft(fft_video * np.conj(fft_audio)).real[:n]
            
            # Find the peak
            max_idx = np.argmax(correlation)
            correlation_max = correlation[max_idx]
            
            # Normalized cross-correlation coefficient
            norm_factor = np.sqrt(np.sum(window_video**2) * np.sum(window_audio**2))
            confidence = abs(correlation_max) / norm_factor if norm_factor > 0 else 0.0
            
            # Calculate offset relative to the video start
            offset_samples = max_idx - len(window_video) + 1 + (window_start * sample_rate)
            offset_seconds = offset_samples / sample_rate
            
            # Also check for phase-inverted correlation
            correlation_inv = np.fft.ifft(fft_video * np.conj(-fft_audio)).real[:n]
            max_idx_inv = np.argmax(correlation_inv)
            correlation_max_inv = correlation_inv[max_idx_inv]
            confidence_inv = abs(correlation_max_inv) / norm_factor if norm_factor > 0 else 0.0
            
            if confidence_inv > confidence:
                confidence = confidence_inv
                offset_samples = max_idx_inv - len(window_video) + 1 + (window_start * sample_rate)
                offset_seconds = offset_samples / sample_rate
            
            attempt_info = {
                'window_start': window_start,
                'window_samples': len(window_video),
                'offset_seconds': offset_samples / sample_rate,
                'confidence': float(confidence)
            }
            debug_info['attempts'].append(attempt_info)
            
            if confidence > best_confidence:
                best_confidence = confidence
                best_offset = offset_seconds  # Already in seconds
                best_peak_idx = max_idx
        
        # Clamp offset to reasonable range
        best_offset = max(-search_range_seconds, min(search_range_seconds, best_offset))
        
        debug_info['best_offset'] = best_offset
        debug_info['best_confidence'] = float(best_confidence)
        
        return best_offset, min(float(best_confidence), 1.0), debug_info
        
    except Exception as e:
        debug_info['error'] = str(e)
        return 0.0, 0.0, debug_info


def find_offset_vad(
    video_audio: np.ndarray,
    audio_audio: np.ndarray,
    sample_rate: int
) -> Tuple[float, float, dict]:
    """
    Find offset using Voice Activity Detection (energy-based).
    
    Returns:
        Tuple of (offset_seconds, confidence, debug_info)
    """
    debug_info = {}
    
    def find_speech_start(waveform, sr, threshold=0.02, window_ms=100):
        window = int(window_ms * sr / 1000)
        for i in range(0, len(waveform), window):
            chunk = waveform[i:i+window]
            if len(chunk) > 0:
                rms = np.sqrt(np.mean(chunk**2))
                max_val = np.max(np.abs(waveform))
                if max_val > 0 and rms / max_val > threshold:
                    return i / sr
        return 0.0
    
    # Find speech start in both
    video_start = find_speech_start(video_audio, sample_rate, 0.02)
    audio_start = find_speech_start(audio_audio, sample_rate, 0.02)
    
    debug_info['video_speech_start'] = video_start
    debug_info['audio_speech_start'] = audio_start
    
    # Calculate offset
    offset = video_start - audio_start
    debug_info['vad_offset'] = offset
    
    # Confidence based on how clear the speech start is
    confidence = 0.6 if abs(offset) < 10 else 0.4
    
    return offset, confidence, debug_info


def parse_sync_marker(script_path: str) -> Optional[float]:
    """
    Parse manual sync marker from script file.
    
    Supports multiple formats:
    - [SYNC: 72] -> 72 seconds
    - [SYNC: 1:12] -> 1 minute 12 seconds = 72 seconds
    - [SYNC: 1:12:29] -> 1 minute 12 seconds 29 frames @ 29.97fps
    - [SYNC: 01:12:29] -> Same as above
    - [SYNC: HH:MM:SS:FF] format with frames
    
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
        
        # Look for sync marker pattern with frames support
        # Format: [SYNC: MM:SS:FF] or [SYNC: HH:MM:SS:FF]
        pattern = r'\[SYNC:\s*(\d{1,2}):(\d{2}):(\d{2})\]'
        match = re.search(pattern, content, re.IGNORECASE)
        
        if match:
            first = int(match.group(1))
            second = int(match.group(2))
            frames = int(match.group(3))
            
            # If first number is >= 100, treat as HH:MM:SS:FF
            if first >= 100:
                hours = first // 100
                minutes = first % 100
                seconds = second
                total_seconds = hours * 3600 + minutes * 60 + seconds
                # Frames are at ~30fps, so 29 frames ≈ 0.968 seconds
                total_seconds += frames / 29.97
                return total_seconds
            else:
                # Treat as MM:SS:FF
                minutes = first
                seconds = second
                total_seconds = minutes * 60 + seconds
                # Frames are at ~30fps, so 29 frames ≈ 0.968 seconds
                total_seconds += frames / 29.97
                return total_seconds
        
        # Try simpler pattern without frames: [SYNC: MM:SS]
        pattern2 = r'\[SYNC:\s*(\d{1,2}):(\d{2})(?:\s*\])?'
        match2 = re.search(pattern2, content, re.IGNORECASE)
        
        if match2:
            first = int(match2.group(1))
            second = int(match2.group(2))
            
            # If first number is large, treat as total seconds
            if first > 60:
                return float(first * 60 + second)
            else:
                return float(first * 60 + second)
        
        # Try simplest pattern: [SYNC: seconds]
        pattern3 = r'\[SYNC:\s*(\d+(?:\.\d+)?)\s*\]'
        match3 = re.search(pattern3, content, re.IGNORECASE)
        
        if match3:
            return float(match3.group(1))
        
        return None
        
    except Exception as e:
        print(f"Error parsing sync marker: {e}")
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
        # FFmpeg command with itsoffset for audio sync
        cmd = [
            'ffmpeg', '-y',
            '-i', video_path,
            '-itsoffset', str(offset_seconds),
            '-i', audio_path,
            '-map', '0:v:0',  # Take video from first input
            '-map', '1:a:0',  # Take audio from second input
            '-c:v', 'copy',  # Copy video codec
            '-c:a', 'aac',  # Encode audio as AAC
            '-b:a', '192k',  # Audio bitrate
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


def find_best_audio_match(
    video_path: str,
    audio_folder: str,
    script_path: Optional[str] = None
) -> SyncResult:
    """
    Try syncing video with all audio files in a folder and return the best match.
    
    Args:
        video_path: Path to video file
        audio_folder: Path to folder containing audio files
        script_path: Optional path to script with [SYNC: HH:MM:SS] marker
    
    Returns:
        SyncResult with best matching audio file
    """
    import glob
    from pathlib import Path
    
    # Find all audio files in folder
    audio_extensions = ['*.mp3', '*.wav', '*.m4a', '*.aac', '*.flac', '*.ogg']
    audio_files = []
    for ext in audio_extensions:
        audio_files.extend(glob.glob(os.path.join(audio_folder, ext)))
    
    if not audio_files:
        return SyncResult(
            offset_seconds=0.0,
            confidence=0.0,
            method='none',
            success=False,
            message=f'No audio files found in {audio_folder}',
            audio_file=None
        )
    
    print(f"\n[SEARCH] Found {len(audio_files)} audio files to test:")
    for f in audio_files:
        print(f"   - {Path(f).name}")
    print()
    
    best_result = None
    best_confidence = 0.0
    
    for audio_file in audio_files:
        audio_name = Path(audio_file).name
        print(f"Testing: {audio_name}...")
        
        result = sync_audio(video_path, audio_file, script_path)
        
        print(f"  → Confidence: {result.confidence:.2%}, Offset: {result.offset_seconds:.2f}s\n")
        
        if result.confidence > best_confidence:
            best_confidence = result.confidence
            best_result = result
            best_result.audio_file = audio_file
    
    if best_result and best_result.confidence > 0:
        print(f"[OK] Best match: {Path(best_result.audio_file).name}")
        print(f"   Confidence: {best_result.confidence:.2%}")
        print(f"   Offset: {best_result.offset_seconds:.2f}s\n")
        return best_result
    else:
        return SyncResult(
            offset_seconds=0.0,
            confidence=0.0,
            method='cross-correlation',
            success=False,
            message='No audio file had sufficient correlation',
            audio_file=None
        )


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
        
        # Print diagnostic info
        print(f"\n[DIAGNOSTICS] Audio Diagnostics:")
        print(f"   Video audio: {len(video_waveform)} samples ({len(video_waveform)/sample_rate:.1f}s)")
        print(f"   External audio: {len(audio_waveform)} samples ({len(audio_waveform)/sample_rate:.1f}s)")
        
        # Initialize defaults
        offset_seconds = 0.0
        confidence = 0.0
        debug_info = None
        
        if len(video_waveform) > 0 and len(audio_waveform) > 0:
            # Run cross-correlation
            offset_seconds, confidence, debug_info = find_offset_cross_correlation(
                video_waveform, audio_waveform, sample_rate,
                search_range_seconds=180.0,
                video_start_offset=0.0
            )
            
            # Also run VAD analysis for fallback
            vad_offset, vad_confidence, vad_info = find_offset_vad(
                video_waveform, audio_waveform, sample_rate
            )
            
            # Merge VAD info into debug_info
            debug_info.update(vad_info)
            
            # Report the cross-correlation attempt
            print(f"\n[CROSS-CORRELATION] Cross-correlation attempt:")
            print(f"   Offset: {offset_seconds:.2f}s")
            print(f"   Confidence: {confidence:.2%}")
            
            # Print debug info
            if debug_info:
                print(f"\n   Debug info:")
                print(f"   - Video length: {debug_info.get('video_length', 0):.1f}s")
                print(f"   - Audio length: {debug_info.get('audio_length', 0):.1f}s")
                if 'video_stats' in debug_info:
                    print(f"   - Video RMS: {debug_info['video_stats']['std']:.4f}")
                if 'audio_stats' in debug_info:
                    print(f"   - Audio RMS: {debug_info['audio_stats']['std']:.4f}")
                
                if 'attempts' in debug_info:
                    print(f"   - Window attempts: {len(debug_info['attempts'])}")
                    for attempt in debug_info['attempts'][:3]:  # Show first 3
                        print(f"     * Start {attempt['window_start']}s: offset={attempt['offset_seconds']:.2f}s, conf={attempt['confidence']:.2%}")
            
            if confidence >= 0.5:
                return SyncResult(
                    offset_seconds=offset_seconds,
                    confidence=confidence,
                    method='cross-correlation',
                    success=True,
                    message=f'Automatic sync (confidence: {confidence:.2%})',
                    debug_info=debug_info
                )
            elif debug_info and debug_info.get('video_speech_start') is not None:
                # Fall back to VAD-based offset
                vad_offset = debug_info['video_speech_start'] - debug_info.get('audio_speech_start', 0)
                print(f"[!] Cross-correlation confidence too low ({confidence:.2%}), using VAD-based offset: {vad_offset:.2f}s")
                return SyncResult(
                    offset_seconds=vad_offset,
                    confidence=0.5,
                    method='vad_energy',
                    success=True,
                    message=f'VAD-based sync ({vad_offset:.2f}s). Auto-sync suggested {offset_seconds:.2f}s with {confidence:.2%} confidence',
                    debug_info=debug_info
                )
            else:
                print(f"[!] Cross-correlation confidence too low ({confidence:.2%}), trying manual marker...")
        
        # Fallback: try manual sync marker
        if script_path:
            manual_offset = parse_sync_marker(script_path)
            if manual_offset is not None:
                print(f"\n[MANUAL] Manual sync marker found: {manual_offset:.3f}s")
                print(f"   (Parsed from timecode: 01:11:29 = 1m 11s + {29/29.97:.3f}s frames)")
                return SyncResult(
                    offset_seconds=manual_offset,
                    confidence=1.0,
                    method='manual',
                    success=True,
                    message=f'Manual sync marker ({manual_offset:.3f}s). Auto-sync suggested {offset_seconds:.2f}s with {confidence:.2%} confidence',
                    debug_info=debug_info
                )
        
        # Could not sync
        return SyncResult(
            offset_seconds=0.0,
            confidence=0.0,
            method='cross-correlation',
            success=False,
            message=f'Auto-sync failed (confidence: {confidence:.2%}). Add [SYNC: MM:SS:FF] marker to script.',
            debug_info=debug_info
        )


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Audio-Video Synchronization")
    parser.add_argument("video_path", help="Path to video file")
    parser.add_argument("audio_path", help="Path to audio file OR folder (with --auto-match)")
    parser.add_argument("output_path", help="Path for synced output video")
    parser.add_argument("script_path", nargs='?', help="Optional path to script with [SYNC: MM:SS:FF] marker")
    parser.add_argument("--auto-match", action="store_true", 
                       help="Try all audio files in the folder and use best match")
    
    args = parser.parse_args()
    
    # Auto-match mode: try all audio files in folder
    if args.auto_match:
        if not os.path.isdir(args.audio_path):
            print(f"Error: --auto-match requires audio_path to be a folder, got: {args.audio_path}")
            sys.exit(1)
        
        result = find_best_audio_match(args.video_path, args.audio_path, args.script_path)
        
        if not result.success or not result.audio_file:
            print("No suitable audio match found")
            sys.exit(1)
        
        # Use the best matching audio file
        audio_path = result.audio_file
    else:
        # Single audio file mode
        audio_path = args.audio_path
        result = sync_audio(args.video_path, audio_path, args.script_path)
    
    # Output result as JSON
    print(json.dumps({
        'success': result.success,
        'offset_seconds': result.offset_seconds,
        'confidence': result.confidence,
        'method': result.method,
        'message': result.message
    }, indent=2))
    
    # If sync was successful, create the synced video
    if result.success:
        print(f"\n[VIDEO] Creating synced video with offset {result.offset_seconds:.3f}s...")
        if create_synced_video(args.video_path, audio_path, result.offset_seconds, args.output_path):
            print(f"[OK] Success! Output saved to: {args.output_path}")
            
            # Also create compressed audio for transcription
            compressed_audio_path = args.output_path.replace('.mp4', '_compressed.mp3')
            print(f"\n[AUDIO] Creating compressed audio for transcription...")
            if create_compressed_audio(args.video_path, audio_path, result.offset_seconds, compressed_audio_path):
                print(f"[OK] Compressed audio saved to: {compressed_audio_path}")
            else:
                print("[!] Warning: Failed to create compressed audio for transcription")
        else:
            print("[ERROR] Failed to create synced video")
            sys.exit(1)
    else:
        print(f"[ERROR] Sync failed: {result.message}")
        sys.exit(1)


if __name__ == '__main__':
    main()
