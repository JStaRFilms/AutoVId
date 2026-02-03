#!/usr/bin/env python3
"""
VAD-based Audio-Video Sync Script

Uses energy-based voice activity detection to find where speech starts,
then calculates the offset between video audio and external audio.

This is more robust than cross-correlation for finding sync points.
"""

import subprocess
import os
import tempfile
import numpy as np
import wave


def extract_audio(video_path: str, output_path: str, duration: float = None) -> bool:
    """Extract audio from video using FFmpeg."""
    cmd = [
        'ffmpeg', '-y',
        '-i', video_path,
        '-vn',
        '-acodec', 'pcm_s16le',
        '-ar', '16000',
        '-ac', '1',
    ]
    if duration:
        cmd.extend(['-t', str(duration)])
    cmd.append(output_path)
    
    result = subprocess.run(cmd, capture_output=True, timeout=120)
    return result.returncode == 0


def load_wav(audio_path: str) -> tuple:
    """Load audio file (any format) and return waveform and sample rate."""
    # Convert to WAV if needed
    if not audio_path.lower().endswith('.wav'):
        wav_path = audio_path + '_converted.wav'
        cmd = [
            'ffmpeg', '-y', '-i', audio_path,
            '-acodec', 'pcm_s16le', '-ar', '16000', '-ac', '1',
            wav_path
        ]
        subprocess.run(cmd, capture_output=True, timeout=60)
        audio_path = wav_path
    
    with wave.open(audio_path, 'rb') as wf:
        sample_rate = wf.getframerate()
        frames = wf.readframes(wf.getnframes())
        waveform = np.frombuffer(frames, dtype=np.int16).astype(np.float32)
    
    # Clean up temp file
    if '_converted.wav' in audio_path and os.path.exists(audio_path):
        os.remove(audio_path)
        
    return waveform, sample_rate


def find_speech_start_energy(waveform: np.ndarray, sample_rate: int, 
                             threshold: float = 0.02, min_duration: float = 0.5) -> float:
    """
    Find where speech starts using energy threshold.
    
    Args:
        waveform: Audio waveform
        sample_rate: Sample rate
        threshold: Energy threshold (0.0-1.0) to consider as "speech"
        min_duration: Minimum consecutive speech duration to confirm start
    
    Returns:
        Time in seconds where speech starts, or None if not found
    """
    # Calculate RMS energy in 100ms windows
    window_size = int(0.1 * sample_rate)  # 100ms
    hop_size = int(0.02 * sample_rate)    # 20ms
    
    energies = []
    for i in range(0, len(waveform) - window_size, hop_size):
        window = waveform[i:i + window_size]
        energy = np.sqrt(np.mean(window ** 2))
        # Normalize to 0-1 range based on max energy
        max_energy = np.max(np.abs(waveform))
        if max_energy > 0:
            energy = energy / max_energy
        energies.append(energy)
    
    energies = np.array(energies)
    
    # Find first point where energy stays above threshold
    min_consecutive = int(min_duration / 0.02)  # frames needed
    
    above_threshold = energies > threshold
    
    for i in range(len(above_threshold) - min_consecutive):
        if all(above_threshold[i:i + min_consecutive]):
            # Return time in seconds
            return i * 0.02
    
    # If no sustained speech found, try lower threshold
    for thresh in [0.01, 0.005, 0.001]:
        above_threshold = energies > thresh
        for i in range(len(above_threshold) - min_consecutive):
            if all(above_threshold[i:i + min_consecutive]):
                return i * 0.02
    
    return 0.0  # Default to start


def find_speech_segments(waveform: np.ndarray, sample_rate: int, 
                         threshold: float = 0.02) -> list:
    """
    Find all speech segments in audio.
    
    Returns:
        List of (start_time, end_time) tuples for each speech segment
    """
    window_size = int(0.1 * sample_rate)
    hop_size = int(0.02 * sample_rate)
    
    energies = []
    for i in range(0, len(waveform) - window_size, hop_size):
        window = waveform[i:i + window_size]
        energy = np.sqrt(np.mean(window ** 2))
        max_energy = np.max(np.abs(waveform))
        if max_energy > 0:
            energy = energy / max_energy
        energies.append(energy)
    
    energies = np.array(energies)
    above_threshold = energies > threshold
    
    segments = []
    in_segment = False
    start_idx = 0
    
    for i, is_above in enumerate(above_threshold):
        if is_above and not in_segment:
            in_segment = True
            start_idx = i
        elif not is_above and in_segment:
            in_segment = False
            segments.append((start_idx * 0.02, i * 0.02))
    
    if in_segment:
        segments.append((start_idx * 0.02, len(above_threshold) * 0.02))
    
    return segments


def calculate_offset_smart(video_waveform: np.ndarray, video_sr: int,
                           audio_waveform: np.ndarray, audio_sr: int) -> dict:
    """
    Calculate offset using multiple strategies.
    
    Returns:
        Dict with offset, confidence, and method used
    """
    result = {
        'offset_seconds': 0.0,
        'confidence': 0.0,
        'method': 'none',
        'video_speech_start': None,
        'audio_speech_start': None,
        'debug': {}
    }
    
    # Strategy 1: Find first speech in both files
    video_speech_start = find_speech_start_energy(video_waveform, video_sr, threshold=0.02)
    audio_speech_start = find_speech_start_energy(audio_waveform, audio_sr, threshold=0.02)
    
    result['video_speech_start'] = video_speech_start
    result['audio_speech_start'] = audio_speech_start
    
    # If video has silence at start but audio doesn't, offset = video_speech_start
    # If audio has silence at start but video doesn't, offset = -audio_speech_start
    
    # Calculate the offset that would align the speech starts
    offset_vad = video_speech_start - audio_speech_start
    
    result['debug']['vad_offset'] = offset_vad
    
    # Find segments in both
    video_segments = find_speech_segments(video_waveform, video_sr, threshold=0.02)
    audio_segments = find_speech_segments(audio_waveform, audio_sr, threshold=0.02)
    
    result['debug']['video_segments'] = len(video_segments)
    result['debug']['audio_segments'] = len(audio_segments)
    
    # If both have speech segments, try to align them
    if video_segments and audio_segments:
        # Use first segment from each
        video_first = video_segments[0][0]
        audio_first = audio_segments[0][0]
        
        offset_first = video_first - audio_first
        result['debug']['first_segment_offset'] = offset_first
        
        # Prefer VAD-based offset if it's reasonable
        if abs(offset_vad) < 300:  # Within 5 minutes
            result['offset_seconds'] = offset_vad
            result['method'] = 'vad_energy'
            result['confidence'] = 0.7 if abs(offset_vad) < 30 else 0.4
        else:
            result['offset_seconds'] = offset_first
            result['method'] = 'segment_alignment'
            result['confidence'] = 0.5
    
    return result


def main():
    import argparse
    parser = argparse.ArgumentParser(description="VAD-based Audio-Video Sync")
    parser.add_argument("video_path", help="Path to video file")
    parser.add_argument("audio_path", help="Path to audio file")
    parser.add_argument("--script", help="Optional script with [SYNC: HH:MM:SS] marker")
    
    args = parser.parse_args()
    
    with tempfile.TemporaryDirectory() as temp_dir:
        video_audio_path = os.path.join(temp_dir, "video_audio.wav")
        
        # Extract audio from video
        print("Extracting video audio...")
        if not extract_audio(args.video_path, video_audio_path):
            print("ERROR: Failed to extract video audio")
            return
        
        # Load both waveforms
        print("Loading audio files...")
        video_waveform, video_sr = load_wav(video_audio_path)
        audio_waveform, audio_sr = load_wav(args.audio_path)
        
        print(f"Video audio: {len(video_waveform)/video_sr:.1f}s, {video_sr}Hz")
        print(f"Audio file: {len(audio_waveform)/audio_sr:.1f}s, {audio_sr}Hz")
        
        # Calculate offset using VAD
        print("\nAnalyzing speech patterns...")
        result = calculate_offset_smart(video_waveform, video_sr, 
                                         audio_waveform, audio_sr)
        
        print("\n" + "=" * 50)
        print("VAD-BASED SYNC ANALYSIS")
        print("=" * 50)
        print(f"Video speech starts at: {result['video_speech_start']:.2f}s")
        print(f"Audio speech starts at: {result['audio_speech_start']:.2f}s")
        print(f"\nCalculated offset: {result['offset_seconds']:.2f}s")
        print(f"Method: {result['method']}")
        print(f"Confidence: {result['confidence']:.0%}")
        
        # Also check script marker if provided
        if args.script and os.path.exists(args.script):
            with open(args.script, 'r') as f:
                content = f.read()
            
            import re
            match = re.search(r'\[SYNC:\s*(\d{1,2}):(\d{2}):(\d{2})\]', content)
            if match:
                mins = int(match.group(1))
                secs = int(match.group(2))
                frames = int(match.group(3))
                script_offset = mins * 60 + secs + frames / 29.97
                print(f"\nScript marker offset: {script_offset:.2f}s (1:{mins*60+secs}:{frames})")
        
        print("\n" + "=" * 50)
        
        # Create test video with VAD offset
        test_output = "output/sync_vad_test.mp4"
        print(f"\nCreating test video with offset {result['offset_seconds']:.2f}s...")
        
        cmd = [
            'ffmpeg', '-y',
            '-i', args.video_path,
            '-itsoffset', str(result['offset_seconds']),
            '-i', args.audio_path,
            '-map', '0:v:0',
            '-map', '1:a:0',
            '-c:v', 'copy',
            '-c:a', 'aac',
            '-b:a', '192k',
            test_output
        ]
        
        result_ffmpeg = subprocess.run(cmd, capture_output=True, timeout=300)
        if result_ffmpeg.returncode == 0:
            print(f"[OK] Created {test_output}")
        else:
            print(f"[ERROR] Failed: {result_ffmpeg.stderr[:100]}")


if __name__ == '__main__':
    main()
