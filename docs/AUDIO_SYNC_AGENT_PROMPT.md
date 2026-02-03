# Audio Synchronization Problem - Multi-Agent Consultation Prompt

**Use this prompt to consult multiple AI agents about solving your audio sync challenge. Each agent should provide 3 solution options with implementation details.**

---

## The Problem

I need to synchronize two audio tracks that were recorded separately and started minutes apart:

### Track 1 (Camera Audio)
- Recorded from video camera
- Contains ambient room tone + speech
- Clean, single-channel or stereo
- Duration: ~30-60 minutes

### Track 2 (External Audio)
- Recorded from separate device (Zoom, OBS, etc.)
- Same content (speech) but different quality/encoding
- Also contains the same speech/audio content
- Duration: Similar but may vary
- **NOT timestamp-linked** to Track 1
- Started minutes apart from Track 1

### The Goal
Find the temporal offset between these two audio tracks so I can:
- Align them perfectly in time
- Use the better-quality external audio as the primary source
- Maintain sync throughout the recording

### Key Constraint
- **NO synchronization markers** (claps, tones, etc.)
- **NO timestamp metadata** linking the files
- **MUST work by matching the actual audio content** (voice/speech patterns)

---

## Your Stack
- **Language:** Python
- **Libraries available:** librosa, scipy, numpy, whisper, vosk, pydub, soundfile, etc.
- **Processing environment:** Local development (no cloud API dependencies preferred)

---

## What I Need From You

For **each of 3 solution approaches**, provide:

### 1. Solution Name & Approach
Brief description of the technique

### 2. How It Works
Technical explanation of the algorithm/method

### 3. Python Implementation Outline
- Key libraries/functions to use
- Pseudocode for main steps
- Expected complexity (O(n) considerations)

### 4. Pros & Cons
Why this might work / what could go wrong

### 5. Implementation Effort
- Estimated complexity (1-10)
- Estimated time to implement

### 6. Evaluation Metrics
How to measure if this solution is working

---

## Solution Approach Categories to Consider

Please cover these 3 distinct approaches:

### Option A: **Cross-Correlation / Signal Matching**
Traditional DSP approach using waveform alignment

### Option B: **Speech Recognition + Text Alignment**
Convert to text, align transcriptions, extract timing

### Option C: **Feature-Based / Machine Learning**
Audio embeddings, neural approaches, or hybrid methods

*(You may propose alternative categories if you have better ideas)*

---

## Specific Technical Considerations

1. **Performance at scale:** Audio is 30-60 minutes, full cross-correlation is expensive
2. **Computational efficiency:** Need to handle large files without OOM
3. **Robustness to differences:** Audio may have:
   - Different sample rates (48k vs 44.1k vs 32k)
   - Different encoding/bitrates
   - Room reverb differences
   - Slight pitch variations
4. **Starting point:** External audio may have ~5-15 minute offset

---

## Deliverable Format

```
=== SOLUTION 1: [Name] ===

**Approach:** [1-2 sentence summary]

**How It Works:**
[Detailed explanation]

**Python Implementation:**
```python
# Key imports
import numpy as np
import librosa

# Main steps:
1. [Step 1]
2. [Step 2]
3. [Step 3]
```

**Pros:**
- ✅ [Advantage 1]
- ✅ [Advantage 2]

**Cons:**
- ❌ [Limitation 1]
- ❌ [Limitation 2]

**Complexity:** [1-10]
**Est. Implementation Time:** [Hours/Days]

**Evaluation:**
- Test by: [How to verify it works]
- Success criteria: [What "good enough" looks like]

=== SOLUTION 2: [Name] ===
[Same format]

=== SOLUTION 3: [Name] ===
[Same format]

---

## What Has Already Been Tried (And Failed)

> [!WARNING]
> These approaches did NOT work well - please don't suggest variations of these without explaining why yours would be different.

### 1. Basic Cross-Correlation (`scipy.signal.correlate`)
- **Problem:** With multi-minute offsets, this becomes computationally intractable
- **Problem:** Noise floor makes peak detection unreliable

### 2. Chunked Cross-Correlation (sliding windows)
- **Problem:** Matching arbitrary chunks often found false positives
- **Problem:** No reliable way to pick "representative" chunks

### 3. Audio Fingerprinting (Chromaprint/Dejavu style)
- **Problem:** Designed for song matching, not speech
- **Problem:** Speech doesn't produce stable fingerprints like music

---

## Sample File Information

For testing, you can assume:
- **Camera audio:** WAV/MP4, 48kHz, stereo or mono
- **External audio:** WAV/MP3, 44.1kHz or 48kHz, mono
- **Total duration:** 30-60 minutes each
- **Offset range:** 0 to 15 minutes (external started later)
- **Content:** Talking head video (continuous speech with brief pauses)

---

## Expected Output

```python
# Your solution should return something like:
{
    "offset_seconds": 342.5,      # External lags camera by this much
    "confidence": 0.87,           # How sure are we?
    "method": "speech_alignment", # Which technique worked
    "debug_info": {...}           # Any useful diagnostics
}
```

---

## Bonus: Additional Recommendations

Any other thoughts on:
- Libraries I should explore
- Papers or resources to read
- Common pitfalls to avoid
- Alternative approaches I haven't considered

---

**Send me your best 3 solutions with implementation details!**
