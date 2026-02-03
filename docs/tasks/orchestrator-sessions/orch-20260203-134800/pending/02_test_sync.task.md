# Task: Create Test Harness for Hierarchical Audio Sync

**Session ID:** orch-20260203-134800  
**Source:** Orchestrator (from implement_hierarchical_audio_sync.task.md)  
**Context:** Testing the hierarchical_sync.py implementation  
**Priority:** P1  
**Dependencies:** 01_implement_sync.task.md (complete)  
**Created At:** 2026-02-03T13:57:00Z

---

## 📋 Objective

Create `src/scripts/test_sync.py` test harness that validates the hierarchical audio sync implementation with synthetic test files.

## 🎯 Scope

**In Scope:**
- Create synthetic audio files with known offsets
- Test basic sync functionality
- Test edge cases (offset near 0, offset near end, different sample rates)
- Validate confidence scoring
- Test CLI interface

**Out of Scope:**
- Integration tests with real camera/external mic files
- Performance benchmarking (out of scope for now)

## 📚 Context

### Testing Strategy
We need to verify that the sync algorithm works correctly by:
1. **Synthetic Test:** Create a test audio file, add known silence padding, verify offset = known value
2. **Edge Case Tests:** Test boundary conditions
3. **Confidence Validation:** Verify PNR thresholds are meaningful

### Required Dependencies
- `numpy` - Array operations
- `soundfile` - WAV file creation
- `scipy.signal` - Test signal generation

## ✅ Definition of Done

- [ ] `src/scripts/test_sync.py` created with:
  - [ ] `generate_synthetic_test_audio()` function (creates audio with known offset)
  - [ ] `test_basic_sync()` - Tests known offset detection
  - [ ] `test_offset_near_zero()` - Edge case: offset ~0
  - [ ] `test_offset_near_end()` - Edge case: offset near file end
  - [ ] `test_different_sample_rates()` - 44.1k vs 48k
  - [ ] `test_confidence_scoring()` - Validates PNR thresholds
  - [ ] `run_all_tests()` - Test runner with summary
- [ ] All tests pass successfully
- [ ] Documentation of expected results

## 📁 Expected Artifacts

| File | Purpose |
|------|---------|
| `src/scripts/test_sync.py` | Test harness for sync validation |

## 🚫 Constraints

- ONLY perform the work outlined above
- Do NOT modify `hierarchical_sync.py`
- Do NOT test with real camera/external mic files (out of scope)
- Signal completion using `attempt_completion` tool
- Create result file in completed folder

---

## Test Design

### 1. Synthetic Audio Generation
```python
def generate_synthetic_test_audio(
    output_path: str,
    original_audio: str = None,
    offset_seconds: float = 60.0,
    sample_rate: int = 48000
) -> str:
    """
    Generate test audio with known temporal offset.
    
    Creates a copy of original audio with silence prepended.
    The known offset equals the silence duration.
    """
    # Load original audio or generate synthetic tone
    # Add silence padding at start (offset_seconds)
    # Save as WAV
    return output_path
```

### 2. Test Cases

| Test | Offset | Expected | Description |
|------|--------|----------|-------------|
| basic | 60.0s | ±0.5s | Standard offset detection |
| near_zero | 0.5s | ±0.1s | Small offset near start |
| near_end | 3500s | ±5.0s | Large offset near end (60min file) |
| sr_mismatch | 60.0s | ±0.5s | 44.1k vs 48k sample rates |

### 3. Validation Criteria
- Offset detection within ±5% of known value for coarse pass
- Offset detection within ±0.1s for fine pass
- Confidence score > 5.0 for clean synthetic audio

---

## Implementation Template

```python
#!/usr/bin/env python3
"""
Test harness for hierarchical audio sync.

Tests the sync algorithm with synthetic audio files containing known offsets.
"""

import os
import tempfile
import numpy as np
import soundfile as sf


def generate_synthetic_test_audio(
    base_audio_path: str = None,
    offset_seconds: float = 60.0,
    output_path: str = None,
    sample_rate: int = 48000
) -> str:
    """
    Generate synthetic audio file with known temporal offset.
    
    Args:
        base_audio_path: Path to base audio file (optional)
        offset_seconds: Amount of silence to prepend
        output_path: Output file path
        sample_rate: Sample rate for generated audio
        
    Returns:
        Path to generated test file
    """
    if output_path is None:
        output_path = f"test_offset_{offset_seconds:.1f}s.wav"
    
    if base_audio_path and os.path.exists(base_audio_path):
        # Load existing audio
        y, sr = sf.read(base_audio_path)
        if sr != sample_rate:
            # Would need resampling
            pass
    else:
        # Generate synthetic speech-like audio (mix of tones)
        duration_sec = 30.0
        t = np.linspace(0, duration_sec, int(duration_sec * sample_rate))
        
        # Create speech-like pattern (varying tones)
        y = np.sin(2 * np.pi * 440 * t)  # Base tone
        y += 0.5 * np.sin(2 * np.pi * 880 * t)  # Harmonic
        y *= 0.3  # Normalize amplitude
        
        # Add envelope variations (simulate speech syllables)
        envelope = 0.5 + 0.5 * np.sin(2 * np.pi * 4 * t)  # 4 Hz syllabic
        y *= envelope
    
    # Add silence at start (the known offset)
    silence_samples = int(offset_seconds * sample_rate)
    silence = np.zeros(silence_samples)
    y_padded = np.concatenate([silence, y])
    
    # Save
    sf.write(output_path, y_padded, sample_rate)
    return output_path


def test_basic_sync():
    """Test basic offset detection with 60 second offset."""
    # Create test files
    camera_path = generate_synthetic_test_audio(offset_seconds=0)
    external_path = generate_synthetic_test_audio(offset_seconds=60.0)
    
    # Import and run sync
    from hierarchical_sync import sync_audio
    
    result = sync_audio(camera_path, external_path)
    
    # Validate
    assert abs(result["offset_seconds"] - 60.0) < 0.1, f"Expected ~60s, got {result['offset_seconds']}"
    assert result["confidence"] > 3.0, f"Confidence too low: {result['confidence']}"
    
    # Cleanup
    os.remove(camera_path)
    os.remove(external_path)
    
    print("✓ Basic sync test passed")


def run_all_tests():
    """Run all test cases."""
    print("=" * 60)
    print("HIERARCHICAL AUDIO SYNC - TEST SUITE")
    print("=" * 60)
    
    tests = [
        ("Basic Offset (60s)", test_basic_sync),
        # Add more tests...
    ]
    
    passed = 0
    failed = 0
    
    for name, test_fn in tests:
        print(f"\nRunning: {name}")
        try:
            test_fn()
            passed += 1
        except Exception as e:
            print(f"✗ FAILED: {e}")
            failed += 1
    
    print("\n" + "=" * 60)
    print(f"Results: {passed} passed, {failed} failed")
    print("=" * 60)
    
    return failed == 0


if __name__ == "__main__":
    success = run_all_tests()
    exit(0 if success else 1)
```

---

*Generated by vibe-orchestrator mode*
