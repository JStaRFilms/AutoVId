import numpy as np
import wave
import sys

def load_wav(path):
    with wave.open(path, 'rb') as wf:
        frames = wf.readframes(wf.getnframes())
        data = np.frombuffer(frames, dtype=np.int16).astype(np.float32)
        sr = wf.getframerate()
        # Normalize
        if np.max(np.abs(data)) > 0:
            data = data / np.max(np.abs(data))
        return data, sr

# Extract first 3 minutes from video audio
print("Extracting video audio...")
import subprocess
subprocess.run([
    'ffmpeg', '-y', '-i', '01_Footage/A-Roll/C0111.MP4',
    '-t', '180', '-vn', '-acodec', 'pcm_s16le', '-ar', '16000', '-ac', '1',
    'output/vid_test.wav'
], capture_output=True)

# Extract first 3 minutes from separate audio
print("Extracting separate audio...")
subprocess.run([
    'ffmpeg', '-y', '-i', '01_Footage/Audio/Design video.m4a',
    '-t', '180', '-acodec', 'pcm_s16le', '-ar', '16000', '-ac', '1',
    'output/aud_test.wav'
], capture_output=True)

print("Loading waveforms...")
vid_data, sr1 = load_wav('output/vid_test.wav')
aud_data, sr2 = load_wav('output/aud_test.wav')

print(f"Video: {len(vid_data)} samples, SR={sr1}")
print(f"Audio: {len(aud_data)} samples, SR={sr2}")
print(f"Video stats: min={vid_data.min():.3f}, max={vid_data.max():.3f}, mean={vid_data.mean():.3f}, std={vid_data.std():.3f}")
print(f"Audio stats: min={aud_data.min():.3f}, max={aud_data.max():.3f}, mean={aud_data.mean():.3f}, std={aud_data.std():.3f}")

print("\nComputing cross-correlation...")
# Normalize
vid_norm = vid_data - np.mean(vid_data)
aud_norm = aud_data - np.mean(aud_data)

# Use full length
correlation = np.correlate(vid_norm, aud_norm, mode='full')
max_idx = np.argmax(correlation)
correlation_max = np.max(correlation)

# Normalize confidence
norm_factor = np.sqrt(np.sum(vid_norm**2) * np.sum(aud_norm**2))
confidence = correlation_max / norm_factor if norm_factor > 0 else 0.0

# Calculate offset
offset_samples = max_idx - len(vid_norm) + 1
offset_seconds = offset_samples / sr1

print(f"\nResults:")
print(f"Offset: {offset_seconds:.2f}s ({offset_samples} samples)")
print(f"Confidence: {confidence:.4f} ({confidence*100:.2f}%)")
print(f"Correlation peak: {correlation_max:.2e}")
print(f"Norm factor: {norm_factor:.2e}")
