# Task: Implement Hierarchical Audio Sync Core

**Session ID:** orch-20260203-134800  
**Source:** Orchestrator (from implement_hierarchical_audio_sync.task.md)  
**Context:** Replacing failing robust_sync.py with hierarchical envelope correlation  
**Priority:** P0  
**Dependencies:** None  
**Created At:** 2026-02-03T13:49:00Z

---

## 📋 Objective

Create `src/scripts/hierarchical_sync.py` implementing a hierarchical envelope correlation audio synchronization system.

## 🎯 Scope

**In Scope:**
- Implement `sync_audio()` function with coarse-to-fine correlation
- Envelope extraction at 100 Hz for coarse pass
- Fine pass at full sample rate (48 kHz)
- Memory optimization using random-access reads
- Confidence scoring (PNR)
- CLI interface with argparse
- Type hints and docstrings

**Out of Scope:**
- Clock drift correction (bonus feature)
- VAD-based window selection (bonus feature)
- Whisper fallback (future enhancement)

## 📚 Context

### The Problem
We have two audio tracks:
- **Track 1 (Camera):** Audio from video camera with ambient room + speech
- **Track 2 (External):** Separate mic/recorder with same speech started minutes apart

**Constraints:**
- NO sync markers (claps, tones)
- NO timestamp metadata
- MUST match by audio content
- Files are 30-60 minutes long
- Offset could be 0-15 minutes

### Previous Failures
- Basic `scipy.signal.correlate` on full signals → OOM / too slow
- Chunked cross-correlation → false positives

### The Solution
Hierarchical envelope correlation:
1. Coarse pass: Correlate envelopes at 100 Hz (~360k samples for 60 min file)
2. Fine pass: Correlate high-res 20-second window around coarse offset
3. Confidence: Peak-to-Noise Ratio (PNR)

## ✅ Definition of Done

- [ ] `src/scripts/hierarchical_sync.py` created with:
  - [ ] `sync_audio(path_cam, path_ext)` function
  - [ ] Envelope extraction (100 Hz, rectify, remove DC)
  - [ ] Coarse cross-correlation using `scipy.signal.correlate`
  - [ ] Fine-pass using `soundfile` random-access reads
  - [ ] Structured return: `{offset_seconds, confidence, method, debug_info}`
- [ ] CLI interface: `python hierarchical_sync.py <camera> <external>`
- [ ] Type hints on all functions
- [ ] Docstrings with Args/Returns
- [ ] Logging at INFO level
- [ ] Memory efficient (never loads full 48kHz files)
- [ ] Handles sample rate mismatches
- [ ] Handles edge cases (offset near 0, near end)

## 📁 Expected Artifacts

| File | Purpose |
|------|---------|
| `src/scripts/hierarchical_sync.py` | Main sync implementation |

## 🚫 Constraints

- ONLY perform the work outlined above
- Do NOT deviate from the specified scope
- Signal completion using `attempt_completion` tool
- Create result file in completed folder

---

## Reference Implementation

Use this as your starting point (from geminiDeepResearch.md):

```python
import numpy as np
import scipy.signal
import librosa
import soundfile as sf

def sync_audio(path_cam: str, path_ext: str) -> dict:
    """
    Hierarchical envelope correlation for audio sync.
    
    Args:
        path_cam: Path to camera audio (reference)
        path_ext: Path to external mic audio (to be shifted)
    
    Returns:
        {
            "offset_seconds": float,  # How much to shift external
            "confidence": float,      # Peak-to-noise ratio
            "method": str,
            "debug_info": dict
        }
    """
    
    # --- Configuration ---
    COARSE_SR = 100        # Target SR for coarse envelope matching (Hz)
    FINE_WINDOW_SEC = 20   # Duration of window for fine alignment
    SEARCH_BUFFER_SEC = 5  # Safety buffer around coarse estimate
    FINE_SR = 48000        # Working SR for precision step

    # --- Step 1: Coarse Envelope Alignment ---
    print(f"[COARSE] Loading envelopes at {COARSE_SR} Hz...")
    
    # Load at low SR directly (memory efficient)
    env_cam, _ = librosa.load(path_cam, sr=COARSE_SR, mono=True)
    env_ext, _ = librosa.load(path_ext, sr=COARSE_SR, mono=True)
    
    # Envelope extraction: rectify + remove DC
    env_cam = np.abs(env_cam) - np.mean(np.abs(env_cam))
    env_ext = np.abs(env_ext) - np.mean(np.abs(env_ext))
    
    # Cross-correlate
    corr_coarse = scipy.signal.correlate(env_cam, env_ext, mode='full')
    lags_coarse = scipy.signal.correlation_lags(len(env_cam), len(env_ext), mode='full')
    
    # Find peak
    peak_idx_coarse = np.argmax(corr_coarse)
    coarse_offset_samples = lags_coarse[peak_idx_coarse]
    coarse_offset_sec = coarse_offset_samples / COARSE_SR
    
    print(f"[COARSE] Estimated offset: {coarse_offset_sec:.2f}s")
    
    # --- Step 2: Fine Resolution Alignment ---
    print(f"[FINE] Refining with {FINE_WINDOW_SEC}s window...")
    
    ext_duration = librosa.get_duration(path=path_ext)
    
    # Take probe from middle of External file
    t_start_ext = min(ext_duration / 2, 300)  # 5 mins in or middle
    
    # Predicted Camera position
    t_center_cam_pred = t_start_ext + coarse_offset_sec
    t_start_cam_search = max(0, t_center_cam_pred - (SEARCH_BUFFER_SEC / 2))
    search_duration = FINE_WINDOW_SEC + SEARCH_BUFFER_SEC
    
    # Random-access read (memory efficient)
    def read_slice(path, start_sec, dur_sec, target_sr):
        info = sf.info(path)
        file_sr = info.samplerate
        start_samp = int(start_sec * file_sr)
        stop_samp = int((start_sec + dur_sec) * file_sr)
        y, _ = sf.read(path, start=start_samp, stop=stop_samp, always_2d=False)
        if y.ndim > 1:
            y = np.mean(y, axis=1)
        if file_sr != target_sr:
            y = librosa.resample(y, orig_sr=file_sr, target_sr=target_sr)
        return y

    y_ext_probe = read_slice(path_ext, t_start_ext, FINE_WINDOW_SEC, FINE_SR)
    y_cam_search = read_slice(path_cam, t_start_cam_search, search_duration, FINE_SR)
    
    # Normalize (Z-score)
    y_ext_probe = (y_ext_probe - np.mean(y_ext_probe)) / (np.std(y_ext_probe) + 1e-9)
    y_cam_search = (y_cam_search - np.mean(y_cam_search)) / (np.std(y_cam_search) + 1e-9)

    # Fine correlation
    corr_fine = scipy.signal.correlate(y_cam_search, y_ext_probe, mode='valid')
    peak_idx_fine = np.argmax(corr_fine)
    peak_val = corr_fine[peak_idx_fine]
    
    # Calculate final offset
    match_time_cam = t_start_cam_search + (peak_idx_fine / FINE_SR)
    final_offset_sec = match_time_cam - t_start_ext
    
    # Confidence: Peak-to-Noise Ratio
    rms_noise = np.sqrt(np.mean(corr_fine**2))
    confidence = peak_val / (rms_noise + 1e-9)
    
    print(f"[RESULT] Final offset: {final_offset_sec:.4f}s (confidence: {confidence:.2f})")

    return {
        "offset_seconds": float(final_offset_sec),
        "confidence": float(confidence),
        "method": "hierarchical_envelope_correlation",
        "debug_info": {
            "coarse_offset": coarse_offset_sec,
            "fine_peak_val": float(peak_val),
            "fine_rms_noise": float(rms_noise)
        }
    }


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Sync two audio tracks")
    parser.add_argument("camera", help="Path to camera audio")
    parser.add_argument("external", help="Path to external audio")
    args = parser.parse_args()
    
    result = sync_audio(args.camera, args.external)
    print(f"\n✅ Offset: {result['offset_seconds']:.4f} seconds")
    print(f"📊 Confidence: {result['confidence']:.2f}")
```

---

*Generated by vibe-orchestrator mode*
