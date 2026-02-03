"""
Hierarchical Audio Sync Implementation

A coarse-to-fine envelope correlation system for synchronizing long-duration
audio recordings without shared timecode or sync markers.

Algorithm:
1. Coarse pass: Extract envelopes at 100 Hz and cross-correlate
2. Fine pass: Use soundfile random-access to correlate high-res windows
3. Confidence: Peak-to-Noise Ratio (PNR) calculation

Usage:
    python hierarchical_sync.py <camera_audio> <external_audio>

Output:
    {
        "offset_seconds": float,
        "confidence": float,
        "method": str,
        "debug_info": dict
    }
"""

import argparse
import logging
from pathlib import Path
from typing import Any, Dict, Tuple

import librosa
import numpy as np
import scipy.signal
import soundfile as sf

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)


# Configuration constants
COARSE_SR: int = 100  # Hz - Sample rate for envelope extraction
FINE_WINDOW_SEC: float = 20.0  # Duration for fine alignment window
SEARCH_BUFFER_SEC: float = 5.0  # Safety buffer around coarse estimate
FINE_SR: int = 48000  # Hz - Working sample rate for fine pass


def _extract_envelope(path: str, target_sr: int) -> np.ndarray:
    """
    Extract amplitude envelope from audio file at low sample rate.
    
    Args:
        path: Path to audio file
        target_sr: Target sample rate for resampling
        
    Returns:
        Rectified envelope with DC component removed
    """
    # Load audio at low SR (memory efficient)
    y, _ = librosa.load(path, sr=target_sr, mono=True)
    
    # Rectification: absolute value captures energy profile
    env = np.abs(y)
    
    # DC removal: center around zero
    env = env - np.mean(env)
    
    return env


def _read_slice(
    path: str, start_sec: float, dur_sec: float, target_sr: int
) -> np.ndarray:
    """
    Read a slice of audio using librosa (supports m4a, mp3, wav, etc).
    
    Args:
        path: Path to audio file
        start_sec: Start time in seconds
        dur_sec: Duration in seconds
        target_sr: Target sample rate for resampling
        
    Returns:
        Audio slice as mono numpy array
    """
    # Use librosa.load with offset and duration params
    # This works with all formats that ffmpeg/audioread supports (m4a, mp3, etc)
    y, _ = librosa.load(
        path, 
        sr=target_sr, 
        mono=True, 
        offset=start_sec, 
        duration=dur_sec
    )
    
    return y


def sync_audio(path_cam: str, path_ext: str) -> Dict[str, Any]:
    """
    Synchronize two audio tracks using hierarchical envelope correlation.
    
    This function finds the temporal offset between camera audio and external
    microphone audio by:
    1. Computing low-resolution envelope correlation (coarse estimate)
    2. Refining with high-resolution correlation (fine estimate)
    3. Calculating confidence based on peak-to-noise ratio
    
    Args:
        path_cam: Path to camera audio file (reference)
        path_ext: Path to external microphone audio file (to be shifted)
        
    Returns:
        Dictionary containing:
        - offset_seconds: How much to shift external audio to align (float)
        - confidence: Peak-to-noise ratio indicating sync quality (float)
        - method: Description of algorithm used (str)
        - debug_info: Additional diagnostic information (dict)
    """
    # Validate input files
    cam_path = Path(path_cam)
    ext_path = Path(path_ext)
    
    if not cam_path.exists():
        raise FileNotFoundError(f"Camera audio file not found: {path_cam}")
    if not ext_path.exists():
        raise FileNotFoundError(f"External audio file not found: {path_ext}")
    
    logger.info(f"Camera audio: {cam_path.name}")
    logger.info(f"External audio: {ext_path.name}")
    
    # --- Step 1: Coarse Envelope Alignment ---
    logger.info(f"[COARSE] Loading envelopes at {COARSE_SR} Hz...")
    
    env_cam = _extract_envelope(path_cam, COARSE_SR)
    env_ext = _extract_envelope(path_ext, COARSE_SR)
    
    logger.info(f"[COARSE] Camera envelope: {len(env_cam)} samples")
    logger.info(f"[COARSE] External envelope: {len(env_ext)} samples")
    
    # Cross-correlate envelopes
    corr_coarse = scipy.signal.correlate(env_cam, env_ext, mode="full")
    lags_coarse = scipy.signal.correlation_lags(
        len(env_cam), len(env_ext), mode="full"
    )
    
    # Find peak
    peak_idx_coarse = np.argmax(corr_coarse)
    coarse_offset_samples = lags_coarse[peak_idx_coarse]
    coarse_offset_sec = coarse_offset_samples / COARSE_SR
    
    logger.info(f"[COARSE] Estimated offset: {coarse_offset_sec:.2f}s")
    
    # --- Step 2: Fine Resolution Alignment ---
    logger.info(f"[FINE] Refining with {FINE_WINDOW_SEC}s window...")
    
    # Get external file duration
    ext_duration = librosa.get_duration(path=path_ext)
    cam_duration = librosa.get_duration(path=path_cam)
    
    logger.info(f"[FINE] External duration: {ext_duration:.2f}s")
    logger.info(f"[FINE] Camera duration: {cam_duration:.2f}s")
    
    # Select probe from middle of External file (avoid start/end silence)
    t_start_ext = min(ext_duration / 2, 300)  # 5 mins or middle
    
    # Calculate search window in Camera based on coarse estimate
    t_center_cam_pred = t_start_ext + coarse_offset_sec
    t_start_cam_search = max(0, t_center_cam_pred - (SEARCH_BUFFER_SEC / 2))
    search_duration = FINE_WINDOW_SEC + SEARCH_BUFFER_SEC
    
    # Handle edge case: search window exceeds camera file
    if t_start_cam_search + search_duration > cam_duration:
        search_duration = cam_duration - t_start_cam_search
        logger.warning(
            f"[FINE] Adjusted search duration to {search_duration:.2f}s "
            "to stay within file bounds"
        )
    
    # Validate we have enough samples
    if search_duration < FINE_WINDOW_SEC / 2:
        raise ValueError(
            f"Search window too small ({search_duration:.2f}s). "
            "Files may be too short or offset is invalid."
        )
    
    # Read high-resolution slices using random-access
    logger.info(f"[FINE] Reading probe from external at {t_start_ext:.2f}s")
    y_ext_probe = _read_slice(path_ext, t_start_ext, FINE_WINDOW_SEC, FINE_SR)
    
    logger.info(
        f"[FINE] Reading search window from camera at {t_start_cam_search:.2f}s"
    )
    y_cam_search = _read_slice(
        path_cam, t_start_cam_search, search_duration, FINE_SR
    )
    
    # Z-score normalization for better correlation
    eps = 1e-9
    y_ext_probe_norm = (y_ext_probe - np.mean(y_ext_probe)) / (
        np.std(y_ext_probe) + eps
    )
    y_cam_search_norm = (y_cam_search - np.mean(y_cam_search)) / (
        np.std(y_cam_search) + eps
    )
    
    # Fine cross-correlation
    corr_fine = scipy.signal.correlate(
        y_cam_search_norm, y_ext_probe_norm, mode="valid"
    )
    
    # Find peak in fine correlation
    peak_idx_fine = np.argmax(corr_fine)
    peak_val = corr_fine[peak_idx_fine]
    
    # Calculate final offset
    match_time_cam = t_start_cam_search + (peak_idx_fine / FINE_SR)
    final_offset_sec = match_time_cam - t_start_ext
    
    # --- Step 3: Confidence Calculation (PNR) ---
    rms_noise = np.sqrt(np.mean(corr_fine**2))
    confidence = peak_val / (rms_noise + eps)
    
    # Log results
    logger.info(f"[RESULT] Final offset: {final_offset_sec:.4f}s")
    logger.info(f"[RESULT] Confidence (PNR): {confidence:.2f}")
    
    # Interpret confidence
    if confidence > 5.0:
        logger.info("[RESULT] Sync quality: EXCELLENT")
    elif confidence > 3.0:
        logger.info("[RESULT] Sync quality: GOOD")
    elif confidence > 2.0:
        logger.info("[RESULT] Sync quality: MODERATE - manual verification recommended")
    else:
        logger.warning("[RESULT] Sync quality: LOW - consider alternative method")
    
    return {
        "offset_seconds": float(final_offset_sec),
        "confidence": float(confidence),
        "method": "hierarchical_envelope_correlation",
        "debug_info": {
            "coarse_offset_sec": float(coarse_offset_sec),
            "fine_peak_val": float(peak_val),
            "fine_rms_noise": float(rms_noise),
            "t_start_ext_probe": float(t_start_ext),
            "t_start_cam_search": float(t_start_cam_search),
            "search_duration_sec": float(search_duration),
            "config": {
                "coarse_sr": COARSE_SR,
                "fine_window_sec": FINE_WINDOW_SEC,
                "search_buffer_sec": SEARCH_BUFFER_SEC,
                "fine_sr": FINE_SR,
            },
        },
    }


def main() -> None:
    """CLI entry point for hierarchical audio sync."""
    parser = argparse.ArgumentParser(
        description="Synchronize two audio tracks using hierarchical "
        "envelope correlation. Finds the offset between camera audio and "
        "external microphone recordings without shared timecode."
    )
    parser.add_argument(
        "camera",
        help="Path to camera audio file (reference)",
    )
    parser.add_argument(
        "external",
        help="Path to external audio file (to be shifted)",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Enable debug logging",
    )
    parser.add_argument(
        "-j",
        "--json",
        action="store_true",
        help="Output result as JSON",
    )
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
        logger.debug("Debug logging enabled")
    
    try:
        result = sync_audio(args.camera, args.external)
        
        if args.json:
            import json
            
            # Add readable format for output
            output = {
                "offset_seconds": result["offset_seconds"],
                "confidence": result["confidence"],
                "method": result["method"],
                "debug_info": result["debug_info"],
            }
            print(json.dumps(output, indent=2))
        else:
            print("\n" + "=" * 50)
            print("AUDIO SYNC RESULT")
            print("=" * 50)
            print(f"Offset:     {result['offset_seconds']:+.4f} seconds")
            print(f"Confidence: {result['confidence']:.2f} (PNR)")
            print(f"Method:     {result['method']}")
            print("=" * 50 + "\n")
            
            # Interpretation
            offset = result["offset_seconds"]
            if offset > 0:
                print(
                    f"→ Shift external audio FORWARD by {offset:.2f}s "
                    "to align with camera"
                )
            else:
                print(
                    f"→ Shift external audio BACKWARD by {abs(offset):.2f}s "
                    "to align with camera"
                )
    
    except FileNotFoundError as e:
        logger.error(f"File not found: {e}")
        raise SystemExit(1)
    except ValueError as e:
        logger.error(f"Invalid input: {e}")
        raise SystemExit(1)
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        if args.verbose:
            raise
        raise SystemExit(1)


if __name__ == "__main__":
    main()
