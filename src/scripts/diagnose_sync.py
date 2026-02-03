#!/usr/bin/env python3
"""
Middle-Out Sync Diagnostic Script

Uses cross-correlation on audio chunks from the middle of video and audio files
to find the sync offset. Generates a verification video with stereo split.

Key features:
- Loads 60-second chunk from the middle (30% of shorter duration)
- Uses Cross-Correlation (waveform matching) to find offset
- Generates verification video with split audio (Left=Camera, Right=External)
- Writes calculated offset to 00_Notes/SYNC_OFFSET.txt
"""

import subprocess
import os
import tempfile
import numpy as np
import wave
from typing import Tuple, Optional


def get_duration(file_path: str) -> float:
    """
    Get the duration of a media file using ffprobe.
    
    Args:
        file_path: Path to video or audio file
    
    Returns:
        Duration in seconds, or 0.0 if unable to determine
    """
    try:
        cmd = [
            'ffprobe', '-v', 'error',
            '-show_entries', 'format=duration',
            '-of', 'default=noprint_wrappers=1:nokey=1',
            file_path
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if result.returncode == 0 and result.stdout.strip():
            return float(result.stdout.strip())
    except Exception as e:
        print(f"[WARN] Could not get duration for {file_path}: {e}")
    return 0.0


def extract_audio_chunk(
    file_path: str, 
    start_time: float, 
    duration: float, 
    output_path: str, 
    sr: int = 22050
) -> bool:
    """
    Extract an audio chunk from a video or audio file.
    
    Args:
        file_path: Path to source file
        start_time: Start time in seconds
        duration: Duration to extract in seconds
        output_path: Path for output WAV file
        sr: Sample rate for output (default: 22050)
    
    Returns:
        True if successful, False otherwise
    """
    try:
        cmd = [
            'ffmpeg', '-y',
            '-ss', str(start_time),
            '-t', str(duration),
            '-i', file_path,
            '-vn',
            '-acodec', 'pcm_s16le',
            '-ar', str(sr),
            '-ac', '1',
            output_path
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        return result.returncode == 0
    except Exception as e:
        print(f"[ERROR] Failed to extract audio chunk: {e}")
        return False


def load_wav(wav_path: str) -> Tuple[np.ndarray, int]:
    """
    Load a WAV file and return waveform and sample rate.
    
    Args:
        wav_path: Path to WAV file
    
    Returns:
        Tuple of (waveform array, sample rate)
    """
    with wave.open(wav_path, 'rb') as wf:
        sample_rate = wf.getframerate()
        frames = wf.readframes(wf.getnframes())
        waveform = np.frombuffer(frames, dtype=np.int16).astype(np.float32)
    return waveform, sample_rate


def find_offset_correlation(
    file1: str, 
    file2: str, 
    sr: int = 22050
) -> Tuple[float, float, dict]:
    """
    Find offset between two audio files using cross-correlation.
    
    Args:
        file1: Path to first audio file (video's extracted audio)
        file2: Path to second audio file (external audio)
        sr: Sample rate
    
    Returns:
        Tuple of (offset_seconds, confidence, debug_info)
    """
    debug_info = {
        'file1': file1,
        'file2': file2,
        'sample_rate': sr,
        'attempts': []
    }
    
    try:
        # Load both waveforms
        waveform1, _ = load_wav(file1)
        waveform2, _ = load_wav(file2)
        
        debug_info['file1_samples'] = len(waveform1)
        debug_info['file2_samples'] = len(waveform2)
        debug_info['file1_duration'] = len(waveform1) / sr
        debug_info['file2_duration'] = len(waveform2) / sr
        
        if len(waveform1) < 1000 or len(waveform2) < 1000:
            debug_info['error'] = 'Audio too short for correlation'
            return 0.0, 0.0, debug_info
        
        # Normalize signals
        w1_norm = waveform1 - np.mean(waveform1)
        w1_std = np.std(w1_norm)
        if w1_std > 0:
            w1_norm = w1_norm / w1_std
        
        w2_norm = waveform2 - np.mean(waveform2)
        w2_std = np.std(w2_norm)
        if w2_std > 0:
            w2_norm = w2_norm / w2_std
        
        # Use the shorter length for correlation
        min_len = min(len(w1_norm), len(w2_norm))
        w1_trim = w1_norm[:min_len]
        w2_trim = w2_norm[:min_len]
        
        debug_info['correlation_length'] = min_len
        
        # FFT-based cross-correlation
        n = len(w1_trim) + len(w2_trim) - 1
        n_fft = 2 ** int(np.ceil(np.log2(n)))
        
        fft1 = np.fft.fft(w1_trim, n=n_fft)
        fft2 = np.fft.fft(w2_trim, n=n_fft)
        correlation = np.fft.ifft(fft1 * np.conj(fft2)).real[:n]
        
        # Find peak
        max_idx = np.argmax(correlation)
        peak_value = correlation[max_idx]
        
        # Normalized confidence (0-1)
        norm_factor = np.sqrt(np.sum(w1_trim**2) * np.sum(w2_trim**2))
        confidence = abs(peak_value) / norm_factor if norm_factor > 0 else 0.0
        confidence = min(confidence, 1.0)
        
        # Calculate offset in seconds
        # Peak at index means file2 is offset by (max_idx - len(w1) + 1) samples relative to file1
        offset_samples = max_idx - len(w1_trim) + 1
        offset_seconds = offset_samples / sr
        
        # Also check for phase-inverted match
        fft2_inv = np.fft.fft(-w2_trim, n=n_fft)
        correlation_inv = np.fft.ifft(fft1 * np.conj(fft2_inv)).real[:n]
        max_idx_inv = np.argmax(correlation_inv)
        peak_value_inv = correlation_inv[max_idx_inv]
        confidence_inv = abs(peak_value_inv) / norm_factor if norm_factor > 0 else 0.0
        
        if confidence_inv > confidence:
            confidence = min(confidence_inv, 1.0)
            offset_samples = max_idx_inv - len(w1_trim) + 1
            offset_seconds = offset_samples / sr
            debug_info['phase_inverted'] = True
        
        debug_info.update({
            'offset_samples': offset_samples,
            'peak_index': int(max_idx),
            'peak_value': float(peak_value),
            'confidence': float(confidence),
            'offset_seconds': offset_seconds
        })
        
        # Interpret offset: positive = file2 starts LATER than file1
        # If file1 is video audio and file2 is external audio:
        #   positive offset = external audio is delayed relative to video
        #   negative offset = external audio starts before video audio
        
        return offset_seconds, confidence, debug_info
        
    except Exception as e:
        debug_info['error'] = str(e)
        return 0.0, 0.0, debug_info


def create_verification_video(
    video_path: str,
    audio_path: str,
    offset_seconds: float,
    output_path: str,
    verification_duration: float = 10.0
) -> bool:
    """
    Create a verification video with stereo split audio.
    
    Left channel = Camera audio (video's native audio)
    Right channel = External audio (separate recording)
    
    Args:
        video_path: Path to video file
        audio_path: Path to external audio file
        offset_seconds: Audio offset (positive = delay external audio)
        output_path: Path for output video
        verification_duration: Duration to show around sync point
    
    Returns:
        True if successful, False otherwise
    """
    try:
        # Get video duration
        duration = get_duration(video_path)
        
        # Start 30 seconds into the video (middle area)
        start_time = min(30.0, duration - verification_duration - 1)
        if start_time < 0:
            start_time = 0.0
        
        # Build ffmpeg command for stereo split using -af (audio filter)
        # amix=inputs=2,channels=2 creates stereo with both channels
        # pan=stereo|c0=FL|c1=FR puts video on left, external on right
        
        cmd = [
            'ffmpeg', '-y',
            '-ss', str(start_time),
            '-t', str(verification_duration),
            '-i', video_path,
            '-itsoffset', str(offset_seconds),
            '-ss', str(start_time),
            '-t', str(verification_duration),
            '-i', audio_path,
            '-filter_complex', '[0:a][1:a]amix=inputs=2:duration=longest:weights=1%201,pan=stereo|c0=c0|c1=c1',
            '-map', '0:v:0',
            '-c:v', 'copy',
            '-c:a', 'aac',
            '-b:a', '192k',
            output_path
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        
        if result.returncode == 0:
            print(f"[OK] Verification video: {output_path}")
            return True
        else:
            # Try simpler approach if complex filter fails
            print(f"[WARN] Complex filter failed, trying simpler approach...")
            
            # Simply delay the audio without stereo split
            cmd_simple = [
                'ffmpeg', '-y',
                '-ss', str(start_time),
                '-t', str(verification_duration),
                '-i', video_path,
                '-itsoffset', str(offset_seconds),
                '-ss', str(start_time),
                '-t', str(verification_duration),
                '-i', audio_path,
                '-map', '0:v:0',
                '-map', '1:a:0',
                '-c:v', 'copy',
                '-c:a', 'aac',
                '-b:a', '192k',
                output_path
            ]
            
            result2 = subprocess.run(cmd_simple, capture_output=True, text=True, timeout=300)
            if result2.returncode == 0:
                print(f"[OK] Verification video (simple): {output_path}")
                print("[NOTE] Stereo split not applied, but audio is offset")
                return True
            else:
                print(f"[ERROR] Verification video failed: {result.stderr[:200]}")
                return False
            
    except Exception as e:
        print(f"[ERROR] Failed to create verification video: {e}")
        return False


def write_offset_to_file(offset_seconds: float, confidence: float, output_path: str = "00_Notes/SYNC_OFFSET.txt") -> bool:
    """
    Write the calculated offset to a file.
    
    Args:
        offset_seconds: Calculated offset in seconds
        confidence: Confidence score (0-1)
        output_path: Path for output file
    
    Returns:
        True if successful
    """
    try:
        # Ensure directory exists
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        with open(output_path, 'w') as f:
            f.write(f"# Middle-Out Sync Diagnostic\n")
            f.write(f"# Generated by diagnose_sync.py\n")
            f.write(f"#\n")
            f.write(f"offset_seconds={offset_seconds}\n")
            f.write(f"confidence={confidence}\n")
            f.write(f"#\n")
            f.write(f"# Interpretation:\n")
            f.write(f"# Positive offset = External audio is delayed relative to video\n")
            f.write(f"# Negative offset = External audio starts before video\n")
            f.write(f"#\n")
            f.write(f"# FFmpeg usage: -itsoffset {offset_seconds:.3f}\n")
        
        print(f"[OK] Offset written to: {output_path}")
        return True
    except Exception as e:
        print(f"[ERROR] Failed to write offset file: {e}")
        return False


def main():
    """Main entry point for Middle-Out sync diagnostic."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Middle-Out Audio-Video Sync Diagnostic",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python diagnose_sync.py video.mp4 audio.m4a
  python diagnose_sync.py video.mp4 audio.m4a --chunk-duration 90
  python diagnose_sync.py video.mp4 audio.m4a --output custom.mp4
        """
    )
    parser.add_argument("video_path", help="Path to video file")
    parser.add_argument("audio_path", help="Path to external audio file")
    parser.add_argument("--chunk-duration", type=float, default=60.0,
                        help="Duration of audio chunk to extract (default: 60 seconds)")
    parser.add_argument("--output", default="output/sync_check.mp4",
                        help="Output path for verification video (default: output/sync_check.mp4)")
    parser.add_argument("--offset-file", default="00_Notes/SYNC_OFFSET.txt",
                        help="Path for offset output file (default: 00_Notes/SYNC_OFFSET.txt)")
    
    args = parser.parse_args()
    
    # Check files exist
    if not os.path.exists(args.video_path):
        print(f"[ERROR] Video file not found: {args.video_path}")
        return 1
    if not os.path.exists(args.audio_path):
        print(f"[ERROR] Audio file not found: {args.audio_path}")
        return 1
    
    # Get durations
    print("=" * 60)
    print("MIDDLE-OUT SYNC DIAGNOSTIC")
    print("=" * 60)
    
    video_duration = get_duration(args.video_path)
    audio_duration = get_duration(args.audio_path)
    
    print(f"\n[INFO] Video duration: {video_duration:.1f}s")
    print(f"[INFO] Audio duration: {audio_duration:.1f}s")
    
    # Calculate middle start (30% into the shorter file)
    shorter_duration = min(video_duration, audio_duration)
    middle_start = shorter_duration * 0.30
    chunk_duration = min(args.chunk_duration, shorter_duration - middle_start - 1)
    
    if chunk_duration < 10:
        print(f"[WARN] Not enough content for 60s chunk, using shorter duration")
        chunk_duration = max(10, shorter_duration - middle_start - 1)
    
    print(f"\n[INFO] Extracting {chunk_duration:.1f}s chunk starting at {middle_start:.1f}s (30% of shorter)")
    
    # Create temp directory
    with tempfile.TemporaryDirectory() as temp_dir:
        video_chunk = os.path.join(temp_dir, "video_chunk.wav")
        audio_chunk = os.path.join(temp_dir, "audio_chunk.wav")
        
        # Extract chunks
        print(f"\n[EXTRACT] Extracting video audio chunk...")
        if not extract_audio_chunk(args.video_path, middle_start, chunk_duration, video_chunk):
            print("[ERROR] Failed to extract video audio chunk")
            return 1
        
        print(f"[EXTRACT] Extracting external audio chunk...")
        if not extract_audio_chunk(args.audio_path, middle_start, chunk_duration, audio_chunk):
            print("[ERROR] Failed to extract audio chunk")
            return 1
        
        # Find offset using cross-correlation
        print(f"\n[CORRELATION] Computing cross-correlation...")
        offset_seconds, confidence, debug_info = find_offset_correlation(
            video_chunk, audio_chunk, sr=22050
        )
        
        print(f"\n" + "=" * 60)
        print("RESULTS")
        print("=" * 60)
        print(f"Offset: {offset_seconds:.3f} seconds")
        print(f"Confidence: {confidence:.2%}")
        print(f"Peak index: {debug_info.get('peak_index', 'N/A')}")
        
        if 'phase_inverted' in debug_info:
            print("[NOTE] Phase-inverted correlation was stronger (signals may be inverted)")
        
        # Interpret result
        print(f"\n[INTERPRETATION]")
        if offset_seconds > 0:
            print(f"  External audio is DELAYED by {offset_seconds:.2f}s relative to video")
            print(f"  Use: -itsoffset {offset_seconds:.3f}")
        elif offset_seconds < 0:
            print(f"  External audio starts {abs(offset_seconds):.2f}s BEFORE video")
            print(f"  Use: -itsoffset {offset_seconds:.3f}")
        else:
            print(f"  Audio appears to be in sync (offset ≈ 0)")
        
        # Confidence interpretation
        if confidence >= 0.7:
            print(f"\n[CONFIDENCE] HIGH - Correlation match is strong")
        elif confidence >= 0.4:
            print(f"\n[CONFIDENCE] MEDIUM - Match is moderate, verify manually")
        else:
            print(f"\n[CONFIDENCE] LOW - Match is weak, may need manual sync")
        
        # Write offset file
        print(f"\n[WRITE] Saving offset to {args.offset_file}...")
        write_offset_to_file(offset_seconds, confidence, args.offset_file)
        
        # Create verification video
        os.makedirs(os.path.dirname(args.output), exist_ok=True)
        print(f"\n[VIDEO] Creating verification video at {args.output}...")
        if create_verification_video(args.video_path, args.audio_path, offset_seconds, args.output):
            print("[OK] Verification video created successfully")
        else:
            print("[!] Verification video creation failed, but offset was saved")
    
    print("\n" + "=" * 60)
    print("DIAGNOSTIC COMPLETE")
    print("=" * 60)
    
    return 0


if __name__ == '__main__':
    exit(main())
