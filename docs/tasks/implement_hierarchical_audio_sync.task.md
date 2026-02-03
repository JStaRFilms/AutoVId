# 🎯 Task: Implement Hierarchical Envelope Correlation Audio Sync

**Objective:** Build a robust audio synchronization system that finds the temporal offset between camera audio and external mic audio using a coarse-to-fine cross-correlation strategy.  
**Priority:** High  
**Scope:** Replace the failing `robust_sync.py` with a working implementation based on multi-agent research consensus.

---

## 📋 Problem Context

We have two audio tracks:
- **Track 1 (Camera):** Audio from video camera, contains ambient room + speech
- **Track 2 (External):** Separate mic/recorder, same speech but started **minutes apart**

**Constraints:**
- ❌ NO sync markers (claps, tones)
- ❌ NO timestamp metadata
- ✅ MUST match by audio content (voice patterns)
- Files are 30-60 minutes long
- Offset could be 0-15 minutes

**What Has Failed:**
- Basic `scipy.signal.correlate` on full signals → OOM / too slow
- Chunked cross-correlation → false positives
- Audio fingerprinting (Chromaprint) → designed for music, not speech

---

## 🏗️ The Solution: Hierarchical Envelope Correlation

**Core Insight:** Instead of correlating $10^8$ samples, we correlate envelopes at 100Hz (~360k samples), then refine at full resolution on a 20-second window.

### Algorithm Overview

```
┌─────────────────────────────────────────────────────────────┐
│  COARSE PASS (100 Hz)                                       │
│  ├─ Load both files as amplitude envelopes at 100 Hz        │
│  ├─ Cross-correlate envelopes (fast, ~360k samples)         │
│  └─ Get approximate offset (±5ms accuracy)                  │
├─────────────────────────────────────────────────────────────┤
│  FINE PASS (48 kHz)                                         │
│  ├─ Load only 20-second window around coarse offset         │
│  ├─ Cross-correlate high-res slices                         │
│  └─ Get sample-accurate offset                              │
├─────────────────────────────────────────────────────────────┤
│  CONFIDENCE CHECK                                           │
│  ├─ Calculate Peak-to-Noise Ratio (PNR)                     │
│  └─ Return offset + confidence score                        │
└─────────────────────────────────────────────────────────────┘
```

---

## 📁 Files to Create/Modify

| File | Action | Purpose |
|------|--------|---------|
| `src/scripts/hierarchical_sync.py` | **CREATE** | Main sync implementation |
| `src/scripts/test_sync.py` | **CREATE** | Test harness with known-offset files |
| `src/scripts/robust_sync.py` | **ARCHIVE** → `docs/legacy/robust_sync.py.bak` | Old failing implementation (keep for comparison)

---

## ✅ Implementation Checklist

### Phase 1: Core Implementation
- [ ] Create `hierarchical_sync.py` with the `sync_audio()` function
- [ ] Implement envelope extraction (load at 100Hz, rectify, remove DC)
- [ ] Implement coarse cross-correlation using `scipy.signal.correlate`
- [ ] Implement fine-pass using `soundfile` for random-access reading
- [ ] Return structured result: `{ offset_seconds, confidence, method, debug_info }`

### Phase 2: Memory Optimization
- [ ] Use `librosa.load(..., sr=100)` for coarse pass (NOT full file)
- [ ] Use `soundfile.read(start=, stop=)` for fine pass (random access)
- [ ] Never load full 48kHz files into RAM
- [ ] Add logging to track memory usage

### Phase 3: Robustness
- [ ] Handle edge cases (offset near 0, offset near end)
- [ ] Handle sample rate mismatches (resample if needed)
- [ ] Add Voice Activity Detection (VAD) to pick "active" window for fine pass
- [ ] Implement multiple-probe validation (check offset at 2-3 locations)

### Phase 4: Clock Drift Detection (Bonus - Critical for Long Recordings)
- [ ] Run sync at probe point A (e.g., 5 min mark)
- [ ] Run sync at probe point B (e.g., 55 min mark)
- [ ] Calculate drift factor: `drift_rate = (offset_end - offset_start) / time_elapsed`
- [ ] If drift > 0.001 (100ppm), apply `librosa.effects.time_stretch()` to correct

### Phase 5: Testing & CLI
- [ ] Create test script with known-offset synthetic files
- [ ] Add CLI interface with argparse
- [ ] Test with real camera + external mic files
- [ ] Document usage in docstrings

---

## 🔧 Reference Implementation

Use this as your starting point (from Gemini Deep Research):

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

## ✅ Success Criteria

### Functional
- [ ] Returns correct offset for test files with known delay
- [ ] Works on 60-minute files without OOM
- [ ] Confidence score > 5.0 for clean audio pairs
- [ ] **Confidence interpretation:**
  - `> 5.0` = High confidence ✓ (good match)
  - `2.0–5.0` = Medium (verify manually)
  - `< 2.0` = Low (try Whisper fallback)
- [ ] Handles sample rate mismatches (48k vs 44.1k)

### Performance
- [ ] Coarse pass completes in < 5 seconds
- [ ] Fine pass completes in < 10 seconds
- [ ] Peak memory usage < 1GB

### Code Quality
- [ ] Type hints on all functions
- [ ] Docstrings with Args/Returns
- [ ] No hardcoded paths
- [ ] Logging at INFO level

---

## 🧪 Test Plan

1. **Synthetic Test:** Take a clean audio file, pad with 300s silence, verify offset = 300
2. **Real Test:** Use actual camera + external mic recordings
3. **Edge Cases:** 
   - Offset near 0
   - Offset > 10 minutes
   - Different sample rates
   - Noisy camera audio

---

## 📚 Research References

- [geminiDeepResearch.md](file:///c:/CreativeOS/01_Projects/Code/Personal_Stuff/2026-02-02_AutoVId/docs/Research/geminiDeepResearch.md) - Full technical spec
- [aistudio.google.com.md](file:///c:/CreativeOS/01_Projects/Code/Personal_Stuff/2026-02-02_AutoVId/docs/Research/aistudio.google.com.md) - Alternative implementation
- [Chatgpt.md](file:///c:/CreativeOS/01_Projects/Code/Personal_Stuff/2026-02-02_AutoVId/docs/Research/Chatgpt.md) - DTW/MFCC alternatives

---

## 🚀 Getting Started

1. Read this task completely
2. Review the research files in `docs/Research/`
3. Copy the reference implementation to `src/scripts/hierarchical_sync.py`
4. Run initial test with synthetic offset
5. Iterate until confidence threshold is met
6. Report results

---

*Generated by /vibe-spawnTask workflow*
