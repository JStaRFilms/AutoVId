#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test Script for Onboard Audio Workflow

Tests the modified pipeline with onboard camera audio (no external audio sync).

Usage:
    python test_onboard_audio.py
    python test_onboard_audio.py --video "E:/01_Footage/A-Roll/C0111.MP4" --output "output/onboard_test"

Exit Codes:
    0 - Success (all expected outputs generated)
    1 - Failure (video not found, pipeline failed, or missing outputs)
"""

import io
import sys

# Force UTF-8 encoding for Windows
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional


# Standard video locations to search
STANDARD_VIDEO_LOCATIONS = [
    "E:/01_Footage/A-Roll/C0111.MP4",
    "E:/01_Footage/A-Roll/c0111.mp4",
    "E:/01_Footage/C0111.MP4",
    "E:/01_Footage/c0111.mp4",
    "D:/01_Footage/A-Roll/C0111.MP4",
    "D:/01_Footage/A-Roll/c0111.mp4",
    "C:/Footage/A-Roll/C0111.MP4",
    "./C0111.MP4",
    "./c0111.mp4",
    "../C0111.MP4",
    "../c0111.mp4",
]

# Expected output files
EXPECTED_OUTPUTS = [
    "transcript.json",
    "edit_decisions.json",
    # Either final.mp4 or timeline.xml should exist
]

OPTIONAL_OUTPUTS = [
    "final.mp4",
    "timeline.xml",
]


class TestResult:
    """Tracks test execution results."""
    
    def __init__(self):
        self.start_time: datetime = datetime.now()
        self.end_time: Optional[datetime] = None
        self.video_path: Optional[str] = None
        self.output_dir: Optional[str] = None
        self.pipeline_success: bool = False
        self.output_files: dict = {}
        self.errors: list = []
        self.warnings: list = []
    
    @property
    def duration(self) -> str:
        if self.end_time:
            delta = self.end_time - self.start_time
            return f"{delta.seconds}s"
        return "N/A"
    
    def to_dict(self) -> dict:
        return {
            "start_time": self.start_time.isoformat(),
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "duration": self.duration,
            "video_path": self.video_path,
            "output_dir": self.output_dir,
            "pipeline_success": self.pipeline_success,
            "output_files": self.output_files,
            "errors": self.errors,
            "warnings": self.warnings,
        }


def find_video_file(video_path_arg: Optional[str]) -> Optional[str]:
    """
    Find the video file. Use provided path or search standard locations.
    
    Args:
        video_path_arg: Optional user-provided video path
        
    Returns:
        Path to video file if found, None otherwise
    """
    if video_path_arg:
        path = Path(video_path_arg)
        if path.exists():
            return str(path.absolute())
        print(f"[WARN] Provided video path not found: {video_path_arg}")
    
    # Search standard locations
    for location in STANDARD_VIDEO_LOCATIONS:
        path = Path(location)
        if path.exists():
            print(f"[OK] Found video at: {location}")
            return str(path.absolute())
    
    return None


def run_pipeline(video_path: str, output_dir: str) -> bool:
    """
    Run the pipeline with --video-only flag.
    
    Args:
        video_path: Path to input video file
        output_dir: Output directory for results
        
    Returns:
        True if pipeline succeeded, False otherwise
    """
    print("\n" + "="*60)
    print("Running Pipeline with --video-only flag")
    print("="*60)
    
    # Build command
    script_dir = Path(__file__).parent / "src" / "scripts"
    pipeline_script = script_dir / "run-pipeline.py"
    
    if not pipeline_script.exists():
        # Try relative path from current directory
        pipeline_script = Path.cwd() / "src" / "scripts" / "run-pipeline.py"
    
    if not pipeline_script.exists():
        print(f"[FAIL] Pipeline script not found at: {pipeline_script}")
        return False
    
    cmd = [
        sys.executable,
        str(pipeline_script),
        "--input", video_path,
        "--video-only",
        "--output", output_dir,
    ]
    
    print(f"Command: {' '.join(cmd)}")
    print("-" * 40)
    
    try:
        result = subprocess.run(
            cmd,
            capture_output=False,  # Show output in real-time
            text=True,
            timeout=3600,  # 1 hour timeout
        )
        return result.returncode == 0
    except subprocess.TimeoutExpired:
        print("[FAIL] Pipeline timed out (1 hour limit)")
        return False
    except Exception as e:
        print(f"[FAIL] Error running pipeline: {e}")
        return False


def verify_outputs(output_dir: str, result: TestResult) -> bool:
    """
    Verify expected output files were generated.
    
    Args:
        output_dir: Directory to check for outputs
        result: TestResult to populate with findings
        
    Returns:
        True if all critical outputs exist, False otherwise
    """
    print("\n" + "="*60)
    print("Verifying Output Files")
    print("="*60)
    
    output_path = Path(output_dir)
    all_critical_present = True
    
    # Check critical outputs
    for filename in EXPECTED_OUTPUTS:
        filepath = output_path / filename
        exists = filepath.exists()
        result.output_files[filename] = {
            "path": str(filepath),
            "exists": exists,
            "size_bytes": filepath.stat().st_size if exists else 0,
        }
        
        if exists:
            size_mb = filepath.stat().st_size / (1024 * 1024)
            print(f"[OK] {filename}: {size_mb:.2f} MB")
        else:
            print(f"[FAIL] {filename}: NOT FOUND")
            all_critical_present = False
    
    # Check optional outputs
    for filename in OPTIONAL_OUTPUTS:
        filepath = output_path / filename
        exists = filepath.exists()
        result.output_files[filename] = {
            "path": str(filepath),
            "exists": exists,
            "size_bytes": filepath.stat().st_size if exists else 0,
        }
        
        if exists:
            size_mb = filepath.stat().st_size / (1024 * 1024)
            print(f"[OK] {filename}: {size_mb:.2f} MB")
        else:
            print(f"[WARN] {filename}: NOT FOUND (optional)")
            result.warnings.append(f"Optional output {filename} not found")
    
    return all_critical_present


def create_run_log(result: TestResult) -> str:
    """
    Create a run log file with test results.
    
    Args:
        result: TestResult with all test information
        
    Returns:
        Path to created log file
    """
    if result.output_dir is None:
        # Use default output directory if not set
        result.output_dir = "output/onboard_test"
    
    output_dir = Path(result.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    log_file = output_dir / "test_run_log.json"
    
    log_data = result.to_dict()
    log_data["summary"] = {
        "test_passed": result.pipeline_success and all(
            result.output_files.get(f, {}).get("exists", False)
            for f in EXPECTED_OUTPUTS
        ),
        "critical_outputs_found": all(
            result.output_files.get(f, {}).get("exists", False)
            for f in EXPECTED_OUTPUTS
        ),
    }
    
    with open(log_file, 'w', encoding='utf-8') as f:
        json.dump(log_data, f, indent=2)
    
    return str(log_file)


def print_summary(result: TestResult) -> bool:
    """
    Print final test summary.
    
    Args:
        result: TestResult with all test information
        
    Returns:
        True if test passed, False otherwise
    """
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    
    print(f"Video: {result.video_path}")
    print(f"Output: {result.output_dir}")
    print(f"Duration: {result.duration}")
    print(f"Pipeline: {'PASS' if result.pipeline_success else 'FAIL'}")
    
    print("\nOutput Files:")
    all_outputs_found = True
    for filename, info in result.output_files.items():
        status = "[OK]" if info["exists"] else "[FAIL]"
        size_str = f"{info['size_bytes'] / (1024*1024):.2f} MB" if info["exists"] else "N/A"
        print(f"  {status} {filename}: {size_str}")
        if not info["exists"]:
            all_outputs_found = False
    
    print("\nErrors:")
    if result.errors:
        for error in result.errors:
            print(f"  [FAIL] {error}")
    else:
        print("  [OK] No errors")
    
    print("\nWarnings:")
    if result.warnings:
        for warning in result.warnings:
            print(f"  [WARN] {warning}")
    else:
        print("  [OK] No warnings")
    
    # Determine overall test result
    test_passed = (
        result.pipeline_success and
        all(result.output_files.get(f, {}).get("exists", False) for f in EXPECTED_OUTPUTS)
    )
    
    print("\n" + "="*60)
    if test_passed:
        print("✅ TEST PASSED")
    else:
        print("❌ TEST FAILED")
    print("="*60 + "\n")
    
    return test_passed


def main():
    """Main entry point for test script."""
    parser = argparse.ArgumentParser(
        description="Test script for onboard audio workflow",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python test_onboard_audio.py
  python test_onboard_audio.py --video "E:/01_Footage/A-Roll/C0111.MP4"
  python test_onboard_audio.py --video "C0111.MP4" --output "output/my_test"
        """
    )
    parser.add_argument(
        "--video", "-v",
        help="Path to video file (default: search standard locations)"
    )
    parser.add_argument(
        "--output", "-o",
        default="output/onboard_test",
        help="Output directory for test results (default: output/onboard_test)"
    )
    
    args = parser.parse_args()
    
    result = TestResult()
    
    print("="*60)
    print("ONBOARD AUDIO WORKFLOW TEST")
    print(f"Started: {result.start_time.isoformat()}")
    print("="*60)
    
    # Step 1: Find video file
    print("\n[1/4] Locating video file...")
    video_path = find_video_file(args.video)
    
    if not video_path:
        print("[FAIL] Video file not found in any standard location")
        print("Please provide video path with --video flag")
        result.errors.append("Video file not found")
        result.end_time = datetime.now()
        log_file = create_run_log(result)
        print(f"\nRun log saved to: {log_file}")
        print_summary(result)
        sys.exit(1)
    
    result.video_path = video_path
    print(f"Using video: {video_path}")
    
    # Step 2: Prepare output directory
    print("\n[2/4] Preparing output directory...")
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    result.output_dir = str(output_dir.absolute())
    print(f"Output directory: {result.output_dir}")
    
    # Step 3: Run pipeline
    print("\n[3/4] Running pipeline...")
    result.pipeline_success = run_pipeline(video_path, result.output_dir)
    
    if not result.pipeline_success:
        result.errors.append("Pipeline execution failed")
        result.end_time = datetime.now()
        log_file = create_run_log(result)
        print(f"\nRun log saved to: {log_file}")
        print_summary(result)
        sys.exit(1)
    
    print("[OK] Pipeline execution completed")
    
    # Step 4: Verify outputs
    print("\n[4/4] Verifying outputs...")
    outputs_valid = verify_outputs(result.output_dir, result)
    
    if not outputs_valid:
        result.errors.append("Required output files missing")
        result.end_time = datetime.now()
        log_file = create_run_log(result)
        print(f"\nRun log saved to: {log_file}")
        print_summary(result)
        sys.exit(1)
    
    result.end_time = datetime.now()
    
    # Create run log
    log_file = create_run_log(result)
    print(f"\nRun log saved to: {log_file}")
    
    # Print summary and exit
    test_passed = print_summary(result)
    sys.exit(0 if test_passed else 1)


if __name__ == "__main__":
    main()
