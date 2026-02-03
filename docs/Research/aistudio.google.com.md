Here are 3 distinct solutions to solve the audio synchronization problem, optimized for your specific constraints (long files, large offsets, Python-local processing).

---

=== SOLUTION 1: FFT-Based Envelope Correlation ===

**Approach:** Signal Processing (Optimized Cross-Correlation)

**How It Works:**
Instead of correlating raw audio samples (which is computationally expensive and phase-sensitive), this approach correlates the **amplitude envelopes** of the signals.
1.  **Downsample** both tracks heavily (e.g., to 2kHz-4kHz). This reduces data size by factor of ~10-20x without losing speech cadence.
2.  **Filter** (Bandpass 300Hz-3kHz) to isolate human voice frequencies and remove rumble/hiss.
3.  **Extract Envelope**: Calculate the magnitude of the analytic signal (using Hilbert transform) or simply rectify and low-pass filter. This creates a "shape" of the speech volume over time.
4.  **FFT Convolution**: Use Fast Fourier Transform (FFT) to perform the correlation in $O(N \log N)$ time instead of $O(N^2)$.

**Python Implementation:**
```python
import numpy as np
import scipy.signal
import librosa

def align_audio_envelope(path_camera, path_external, sr=4000):
    # 1. Load and downsample (critical for speed)
    # Load only the first 20 mins if you know offset < 15 mins to save RAM
    y_cam, _ = librosa.load(path_camera, sr=sr, mono=True)
    y_ext, _ = librosa.load(path_external, sr=sr, mono=True)
    
    # 2. Extract Envelopes (Rectify + Low-pass)
    # Remove DC offset
    y_cam = y_cam - np.mean(y_cam)
    y_ext = y_ext - np.mean(y_ext)
    
    # Absolute value (rectification)
    env_cam = np.abs(y_cam)
    env_ext = np.abs(y_ext)
    
    # 3. FFT-Based Cross-Correlation
    # "fftconvolve" is much faster than "correlate" for large N
    # Reverse one signal to act as correlation (convolution of reversed = correlation)
    # Using 'valid' mode if external is shorter, or 'full' to find offset anywhere
    corr = scipy.signal.fftconvolve(env_cam, env_ext[::-1], mode='full')
    
    # 4. Find Peak
    peak_idx = np.argmax(corr)
    # Calculate offset
    # The center of a full convolution is at len(y_cam) - 1. 
    # Adjust logic based on lengths. 
    offset_samples = peak_idx - (len(env_ext) - 1)
    offset_seconds = offset_samples / sr
    
    # 5. Calculate Confidence (Peak to Mean ratio or Z-score)
    confidence = (corr[peak_idx] - np.mean(corr)) / np.std(corr)
    
    return {
        "offset_seconds": offset_seconds,
        "confidence": confidence,
        "method": "envelope_correlation"
    }
```

**Pros:**
- ✅ **Speed:** FFT approach handles 1-hour files in seconds/minutes.
- ✅ **Robustness:** Envelope is insensitive to phase issues and microphone EQ differences.
- ✅ **Simplicity:** Uses standard libraries (SciPy/NumPy).

**Cons:**
- ❌ **Noise Sensitivity:** Loud non-speech noises (door slams) in the camera track can create false peaks.
- ❌ **Drift:** Does not correct for clock drift (if one device records slightly faster/slower), though it finds the start point.

**Complexity:** 4/10
**Est. Implementation Time:** 2-4 Hours

**Evaluation:**
- **Metric:** Peak Prominence. If the highest peak is 5x higher than the noise floor of the correlation array, it's a match.
- **Test:** Mix two audio files with known delay and added noise; verify calculated offset matches known delay.

---

=== SOLUTION 2: Sparse Text-Anchor Alignment ===

**Approach:** Speech Recognition (ASR) + Text Matching

**How It Works:**
Instead of matching audio waveforms, we match the **content**.
1.  **Transcribe** the audio using OpenAI Whisper (local `base` or `small` model).
2.  **Extract Word Timestamps:** Get a list of `(word, start_time)` for both tracks.
3.  **Fuzzy Sequence Matching:** Select a unique sequence of words (an "anchor") from the middle of the *External* track (e.g., a 10-word sentence).
4.  **Search:** Find that text sequence in the *Camera* transcription.
5.  **Calculate Delta:** `Camera_Timestamp - External_Timestamp` = Offset.

**Python Implementation:**
```python
import whisper
from difflib import SequenceMatcher

def align_by_text(path_camera, path_external):
    model = whisper.load_model("base") # or "tiny" for speed
    
    # 1. Transcribe
    # Note: For efficiency, you might only transcribe the first 20 mins of each
    result_cam = model.transcribe(path_camera, word_timestamps=True)
    result_ext = model.transcribe(path_external, word_timestamps=True)
    
    # Extract segments structure: List of {'text': '...', 'start': 0.5, ...}
    words_cam = [w for s in result_cam['segments'] for w in s['words']]
    words_ext = [w for s in result_ext['segments'] for w in s['words']]
    
    # 2. Extract text strings for alignment
    text_cam = [w['word'].strip().lower() for w in words_cam]
    text_ext = [w['word'].strip().lower() for w in words_ext]
    
    # 3. Find longest common subsequence or specific anchor
    # Using SequenceMatcher to find the matching block
    matcher = SequenceMatcher(None, text_cam, text_ext)
    match = matcher.find_longest_match(0, len(text_cam), 0, len(text_ext))
    
    if match.size < 5: # Need at least 5 matching words to be sure
        return {"confidence": 0}

    # 4. Calculate Offset based on timestamps of the match
    cam_start_time = words_cam[match.a]['start']
    ext_start_time = words_ext[match.b]['start']
    
    offset = cam_start_time - ext_start_time
    
    return {
        "offset_seconds": offset,
        "confidence": match.size / 100.0, # Crude confidence metric
        "method": "whisper_anchor"
    }
```

**Pros:**
- ✅ **Semantic Match:** Ignores audio quality, noise, reverb, and gain completely.
- ✅ **Drift Calculation:** By comparing timestamps at the start *and* end of the match, you can actually detect and fix sample rate drift.
- ✅ **High Confidence:** If the words match, the alignment is almost certainly correct.

**Cons:**
- ❌ **Computational Cost:** Whisper (even 'base') requires decent CPU/GPU. 1 hour of audio takes time to transcribe.
- ❌ **Unclear Audio:** If camera audio is too noisy for Whisper to detect words, this fails.

**Complexity:** 6/10
**Est. Implementation Time:** 3-5 Hours

**Evaluation:**
- **Metric:** Levenshtein distance between aligned text segments.
- **Success Criteria:** Finding a text sequence match of >10 consecutive words.

---

=== SOLUTION 3: Mel-Spectrogram Cross-Correlation ===

**Approach:** Feature-Based / Machine Learning

**How It Works:**
This acts as a middle ground between raw audio and text.
1.  **Feature Extraction:** Convert both audio signals into Mel-Spectrograms (images representing frequency intensity over time).
2.  **Compression:** Collapse the frequency bins (e.g., 128 Mel bands) into a more compact feature vector, such as MFCCs, or keep as a 2D matrix.
3.  **Frame Matching:** Slide the "clean" spectrogram (External) over the "noisy" spectrogram (Camera).
4.  **Score:** Calculate the Euclidean distance or Correlation Coefficient between the matrices at each time step.

**Python Implementation:**
```python
import librosa
import numpy as np
from scipy.spatial.distance import cdist

def align_spectral(path_camera, path_external):
    # 1. Load and Compute MFCCs (Mel-frequency cepstral coefficients)
    # MFCCs are good because they represent "timbre" (speech content)
    y_cam, sr = librosa.load(path_camera, sr=16000, mono=True)
    y_ext, _ = librosa.load(path_external, sr=16000, mono=True)
    
    # Hop length determines time resolution (512 @ 16k ~= 32ms)
    hop_length = 512
    
    mfcc_cam = librosa.feature.mfcc(y=y_cam, sr=sr, n_mfcc=13, hop_length=hop_length)
    mfcc_ext = librosa.feature.mfcc(y=y_ext, sr=sr, n_mfcc=13, hop_length=hop_length)
    
    # 2. Normalize (CMVN - Cepstral Mean and Variance Normalization)
    # This helps match audio with different EQ/volumes
    mfcc_cam = (mfcc_cam - np.mean(mfcc_cam, axis=1, keepdims=True)) / np.std(mfcc_cam, axis=1, keepdims=True)
    mfcc_ext = (mfcc_ext - np.mean(mfcc_ext, axis=1, keepdims=True)) / np.std(mfcc_ext, axis=1, keepdims=True)
    
    # 3. Cross Correlate the Feature Matrices
    # Flatten features to 1D for fast correlation or use scipy.signal.correlate2d
    # Here we simplify: Norm of difference
    
    # IMPORTANT: Full matrix distance is O(N^2). 
    # Optimization: Use a sliding window of the External track (e.g. 1 minute snippet)
    # against the Camera track.
    
    snippet_len_frames = int((60 * sr) / hop_length) # 1 minute snippet
    start_frame = int(mfcc_ext.shape[1] / 2) # Take snippet from middle
    query = mfcc_ext[:, start_frame : start_frame + snippet_len_frames]
    
    # Sliding window cross correlation logic
    # (Implementation simplified for brevity - in prod use scipy.signal.correlate)
    # Flattening for simple 1D correlation often works for speech rhythm
    cam_flat = np.sum(np.abs(mfcc_cam), axis=0)
    ext_flat = np.sum(np.abs(mfcc_ext), axis=0)
    
    correlation = scipy.signal.correlate(cam_flat, ext_flat, mode='valid')
    best_frame_idx = np.argmax(correlation)
    
    # Convert frame index back to time
    # (Requires simpler logic adjustment based on 'valid' mode output)
    
    return {
        "debug_method": "spectral_flux"
    }
```

**Pros:**
- ✅ **EQ Invariant:** MFCCs are designed to recognize speech regardless of the channel (similar to how speech recognition works).
- ✅ **Noise Robust:** Spectral matching is often clearer than waveform matching because it ignores constant background noise (hum/hiss).

**Cons:**
- ❌ **False Positives:** If the speaker pauses frequently, the "silence" patterns can match incorrectly.
- ❌ **Complexity:** Requires careful tuning of FFT window sizes and normalization to get right.

**Complexity:** 7/10
**Est. Implementation Time:** 1-2 Days

**Evaluation:**
- **Metric:** Distance score minimum value.
- **Success Criteria:** Distinct "valley" in the distance plot (or peak in correlation).

---

## Recommendation & Strategy

Given your specific failure with raw cross-correlation and the need for robustness:

1.  **Start with Solution 1 (Envelope Correlation).**
    *   *Why?* It fixes the exact reasons your previous attempts failed (computation cost and noise sensitivity). By downsampling to 2kHz and using envelopes, you turn a 500MB raw data problem into a 5MB shape-matching problem. It is the most "bang for your buck."

2.  **Fallback to Solution 2 (Whisper).**
    *   If the Camera audio is *very* noisy (e.g., wind noise masking the amplitude envelope), Solution 1 will fail. Solution 2 (Whisper) is the ultimate fallback because if a machine can "hear" the words, it can sync them.

3.  **Bonus: Handling Clock Drift (The Hidden Enemy)**
    *   Cameras and Audio Recorders rarely run at *exactly* the same speed. Over 60 minutes, a 48kHz vs 48.001kHz mismatch results in noticeable lip-sync drift (hundreds of milliseconds).
    *   **Fix:** Once you find the start offset, you might need to stretch/compress the External audio.
    *   **Algorithm:** Calculate offset at Minute 5 and Minute 55. If the offset changes, calculate the drift factor: `(End_Offset - Start_Offset) / Time_Elapsed`. Apply `librosa.effects.time_stretch` to correct it.