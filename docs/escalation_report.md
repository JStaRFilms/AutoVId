# Escalation Handoff Report

**Generated:** 2026-02-03 04:50:00 UTC
**Original Issue:** AutoVId Pipeline Testing - Audio-Video Sync Failure

---

## PART 1: THE DAMAGE REPORT

### 1.1 Original Goal
Complete end-to-end testing of the AutoVId automated video editing pipeline, specifically:
1. Sync video (`C0111.MP4`) with external audio (`Design video.m4a`) automatically using cross-correlation
2. Transcribe the synced audio
3. Run the full 6-step pipeline (sync → transcribe → take selection → voice commands → assembly → complete)

### 1.2 Observed Failure / Error

**Primary Failure**: Cross-correlation audio sync returns 0% confidence despite files syncing perfectly in DaVinci Resolve.

```
Cross-correlation attempt: offset=0.00s, confidence=0.00%
WARNING: Using manual sync marker. Auto-sync failed with 0.00% confidence.
```

**Secondary Failure**: Even with manual sync marker set to 72 seconds (the correct offset from Resolve), user reports "the sync was still somehow not syncing."

**Evidence**:
- DaVinci Resolve successfully auto-syncs these files at **01:11:29** timecode offset (72 seconds)
- User confirmed both files are correct pair: `C0111.MP4` + `Design video.m4a`
- Both files have audio tracks (video has stereo PCM 48kHz, audio is mono AAC 44.1kHz)
- Cross-correlation with 60-second window returns 0.00% confidence
- Manual marker approach created synced video but sync is reportedly still incorrect

### 1.3 Failed Approach

**Attempt 1**: Time-domain cross-correlation
- **Issue**: Too slow (3+ minutes for 60s window)
- **Result**: 0% confidence

**Attempt 2**: FFT-based cross-correlation with better normalization
- **Change**: Replaced `np.correlate()` with FFT method
- **Change**: Normalized to unit variance instead of just DC offset
- **Result**: Fast execution but still 0% confidence

**Attempt 3**: Manual sync marker
- **Change**: Fixed time parser to distinguish MM:SS from HH:MM:SS
- **Change**: Set `[SYNC: 1:12]` (72 seconds) based on user's Resolve timecode
- **Result**: Video created with 72s offset, but user reports sync still incorrect

### 1.4 Key Files Involved
- `src/scripts/sync-audio.py` (audio sync logic)
- `src/scripts/run-pipeline.py` (pipeline orchestrator)
- `00_Notes/FINAL_SCRIPT.md` (sync marker)
- `01_Footage/A-Roll/C0111.MP4` (video file)
- `01_Footage/Audio/Design video.m4a` (audio file)

### 1.5 Best-Guess Diagnosis

**Cross-Correlation Failure**: The 0% confidence suggests one of:
1. **Wrong comparison window**: We're comparing first 60s of video (where audio recording hadn't started yet) to first 60s of external audio. Even though audio starts at 72s, correlation should detect this as a negative offset.
2. **Audio channel issue**: Video is stereo, we convert to mono with `-ac 1`. If audio is only on one channel, averaging might destroy the signal.
3. **Sample rate mismatch**: Video audio is 48kHz, external is 44.1kHz. Resampling to 16kHz might introduce artifacts.
4. **Phase inversion**: One audio track might be phase-inverted relative to the other.

**Manual Sync Incorrect**: The manual marker used **72 seconds** based on timecode **01:11:29**, but:
1. Timecode includes frames (29 frames @ 29.97fps ≈ 0.97s)
2. Correct offset should be: `1*60 + 11 + 29/29.97 = 71 + 0.97 = 71.97` seconds
3. We used `1:12` which parses to exactly 72 seconds - close but might be off by ~0.03s
4. **OR** the timecode 01:11:29 might mean something different (hours:minutes:frames?)

**Critical Unknown**: User says sync is "still somehow not syncing" - need to know:
- Is audio early/late?
- Is it drifting over time (sample rate issue)?
- Is it just wrong by a fixed offset?

---

## PART 2: FULL FILE CONTENTS (Self-Contained)

### File: `src/scripts/sync-audio.py`
```python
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
    audio_file: Optional[str] = None  # Track which audio file was used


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
            return np.array([]), 0
        audio_path = temp_wav
    
    try:
        with wave.open(audio_path, 'rb') as wf:
            sample_rate = wf.getframerate()
            frames = wf.readframes(wf.getnframes())
            waveform = np.frombuffer(frames, dtype=np.int16).astype(np.float32)
            
        # Clean up temp file if created
        if '_temp.wav' in audio_path and os.path.exists(audio_path):
            os.remove(audio_path)
        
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
        # Normalize both signals to unit variance (better for volume differences)
        video_norm = video_audio - np.mean(video_audio)
        video_std = np.std(video_norm)
        if video_std > 0:
            video_norm = video_norm / video_std
        
        audio_norm = separate_audio - np.mean(separate_audio)
        audio_std = np.std(audio_norm)
        if audio_std > 0:
            audio_norm = audio_norm / audio_std
        
        # Use only a portion for correlation to speed up
        # 60 seconds is enough for good correlation without being too slow
        max_samples = min(len(video_norm), len(audio_norm), 960000)  # ~60 seconds at 16kHz
        video_subset = video_norm[:max_samples]
        audio_subset = audio_norm[:max_samples]
        
        # FFT-based cross-correlation (much faster than time-domain)
        # Pad to next power of 2 for FFT efficiency
        n = len(video_subset) + len(audio_subset) - 1
        n_fft = 2 ** int(np.ceil(np.log2(n)))
        
        # FFT correlation: corr(a,b) = ifft(fft(a) * conj(fft(b)))
        fft_video = np.fft.fft(video_subset, n=n_fft)
        fft_audio = np.fft.fft(audio_subset, n=n_fft)
        correlation = np.fft.ifft(fft_video * np.conj(fft_audio)).real[:n]
        
        # Find the peak
        max_idx = np.argmax(correlation)
        correlation_max = correlation[max_idx]
        
        # Normalized cross-correlation coefficient
        norm_factor = np.sqrt(np.sum(video_subset**2) * np.sum(audio_subset**2))
        if norm_factor > 0:
            confidence = correlation_max / norm_factor
        else:
            confidence = 0.0
        
        # Calculate offset in seconds
        offset_samples = max_idx - len(video_subset) + 1
        offset_seconds = offset_samples / sample_rate
        
        return offset_seconds, min(float(abs(confidence)), 1.0)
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
        
        # Look for sync marker pattern: [SYNC: HH:MM:SS] or [SYNC: MM:SS] or [SYNC: SS]
        pattern = r'\[SYNC:\s*(\d{1,2}):(\d{2})(?::(\d{2}))?\]'
        match = re.search(pattern, content, re.IGNORECASE)
        
        if match:
            first = int(match.group(1))
            second = int(match.group(2))
            third = int(match.group(3)) if match.group(3) else None
            
            # If we have 3 groups (HH:MM:SS format)
            if third is not None:
                hours = first
                minutes = second
                seconds = third
                return hours * 3600 + minutes * 60 + seconds
            else:
                # Only 2 groups (MM:SS format)
                minutes = first
                seconds = second
                return minutes * 60 + seconds
        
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
    
    print(f"\n🔍 Found {len(audio_files)} audio files to test:")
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
        print(f"✅ Best match: {Path(best_result.audio_file).name}")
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
        
        # Initialize defaults
        offset_seconds = 0.0
        confidence = 0.0
        
        if len(video_waveform) > 0 and len(audio_waveform) > 0:
            offset_seconds, confidence = find_offset_cross_correlation(
                video_waveform, audio_waveform, sample_rate
            )
            
            # Report the cross-correlation attempt
            print(f"Cross-correlation attempt: offset={offset_seconds:.2f}s, confidence={confidence:.2%}")
            
            if confidence >= 0.3:  # Lowered threshold - worth trying
                return SyncResult(
                    offset_seconds=offset_seconds,
                    confidence=confidence,
                    method='cross-correlation',
                    success=True,
                    message=f'Automatic sync (confidence: {confidence:.2%})'
                )
            else:
                print(f"Cross-correlation confidence too low ({confidence:.2%}), trying manual marker...")
        
        # Fallback: try manual sync marker
        if script_path:
            manual_offset = parse_sync_marker(script_path)
            if manual_offset is not None:
                print(f"WARNING: Using manual sync marker. Auto-sync failed with {confidence:.2%} confidence.")
                print(f"Consider using the auto-sync offset instead: {offset_seconds:.2f}s")
                return SyncResult(
                    offset_seconds=manual_offset,
                    confidence=1.0,
                    method='manual',
                    success=True,
                    message=f'Manual sync marker ({manual_offset:.1f}s). Auto-sync suggested {offset_seconds:.2f}s with {confidence:.2%} confidence'
                )
        
        # Could not sync
        return SyncResult(
            offset_seconds=0.0,
            confidence=0.0,
            method='cross-correlation',
            success=False,
            message=f'Auto-sync failed (confidence: {confidence:.2%}). Add [SYNC: HH:MM:SS] marker to script.'
        )


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Audio-Video Synchronization")
    parser.add_argument("video_path", help="Path to video file")
    parser.add_argument("audio_path", help="Path to audio file OR folder (with --auto-match)")
    parser.add_argument("output_path", help="Path for synced output video")
    parser.add_argument("script_path", nargs='?', help="Optional path to script with [SYNC: HH:MM:SS] marker")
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
    }))
    
    # If sync was successful, create the synced video
    if result.success:
        print(f"\nCreating synced video with offset {result.offset_seconds:.2f}s...")
        if create_synced_video(args.video_path, audio_path, result.offset_seconds, args.output_path):
            print(f"Success! Output saved to: {args.output_path}")
            
            # Also create compressed audio for transcription
            compressed_audio_path = args.output_path.replace('.mp4', '_compressed.mp3')
            print(f"\nCreating compressed audio for transcription...")
            if create_compressed_audio(args.video_path, audio_path, result.offset_seconds, compressed_audio_path):
                print(f"Compressed audio saved to: {compressed_audio_path}")
            else:
                print("Warning: Failed to create compressed audio for transcription")
        else:
            print("Failed to create synced video")
            sys.exit(1)
    else:
        print(f"Sync failed: {result.message}")
        sys.exit(1)


if __name__ == '__main__':
    main()
```

### File: `00_Notes/FINAL_SCRIPT.md` (relevant excerpt)
```markdown
# 📌 PHASE 3 OUTPUT: FINAL SCRIPT

## "Why Your AI Designs Look Like Garbage (And How to Fix It)"

> **Duration**: ~16 minutes
> **Avatar**: Dev/creator frustrated with ugly AI designs
> **Stakes**: Keep wasting time on garbage UIs

[SYNC: 1:12]  <!-- Audio starts 72 seconds into video -->

---

# [HOOK: 0:00-0:45]
...
```

---

## PART 3: DIRECTIVE FOR ORCHESTRATOR

**Attention: Senior AI Orchestrator**

You have received this Escalation Handoff Report. A local agent has failed to solve the audio synchronization problem for AutoVId pipeline.

**Critical Questions to Investigate:**

1. **Timecode Interpretation**: The user gave timecode "01:11:29" from DaVinci Resolve
   - Is this HH:MM:SS or MM:SS:FR (minutes:seconds:frames)?
   - At 29.97fps, 29 frames = 0.968 seconds
   - Should the offset be 71.00s, 71.97s, or 4289s?

2. **Cross-Correlation Failure**: Why 0% confidence?
   - Test with different window positions (not just first 60s)
   - Try searching for offset in range [-120s, +120s] explicitly
   - Check if audio is phase-inverted
   - Test both stereo channels separately before mono conversion

3. **Manual Sync Still Wrong**: User says manual sync at 72s doesn't work
   - Ask user: Is audio early or late?
   - Check for sample rate drift (48kHz video vs 44.1kHz audio)
   - Verify FFmpeg's `-itsoffset` behavior (delays audio or video?)

**Your Directive:**

1. **Clarify with User**:
   - What does "01:11:29" mean in Resolve (test with a short clip first)
   - When they play the manually synced video, is audio early/late by how much?
   - Can they export a 10-second clip from Resolve showing correct sync as reference?

2. **Fix Cross-Correlation**:
   - Modify algorithm to search explicit offset range around expected value
   - Test with video segment starting at 60-120s (where audio should exist)
   - Add diagnostic output showing waveform statistics

3. **Implement Robust Solution**:
   - Either fix auto-correlation OR
   - Create tool to help user find exact offset interactively

**Begin your analysis now.**
