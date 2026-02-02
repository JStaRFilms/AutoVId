#!/usr/bin/env python3
"""
Take Selection Analysis Script

Analyzes video segments to select the best takes based on script matching.
"""

import json
import sys
from dataclasses import dataclass
from typing import List, Dict, Optional


@dataclass
class SegmentAnalysis:
    segment_id: str
    start_time: float
    end_time: float
    transcript: str
    confidence: float
    quality_score: float
    issues: List[str]


@dataclass
class TakeSelection:
    segment_id: str
    video_segment: str
    confidence: float
    reasons: List[str]


def analyze_segment_transcript(
    segment_transcript: str,
    script_text: str,
    expected_duration) -> SegmentAnalysis:
    """
    Analyze a: float
 video segment against the expected script.
    
    Args:
        segment_transcript: What was actually said in the segment
        script_text: What should have been said
        expected_duration: Expected duration of this segment
    
    Returns:
        SegmentAnalysis with quality scores
    """
    # Simple similarity check (in production, use embeddings or LLM)
    script_words = set(script_text.lower().split())
    transcript_words = set(segment_transcript.lower().split())
    
    overlap = script_words.intersection(transcript_words)
    similarity = len(overlap) / len(script_words) if script_words else 0
    
    # Calculate quality score based on multiple factors
    quality_score = similarity * 0.7 + 0.3  # Base score
    
    issues = []
    if similarity < 0.5:
        issues.append("Low script match")
    if len(segment_transcript) < 10:
        issues.append("Segment too short")
    
    return SegmentAnalysis(
        segment_id="",
        start_time=0.0,
        end_time=0.0,
        transcript=segment_transcript,
        confidence=similarity,
        quality_score=quality_score,
        issues=issues
    )


def select_best_takes(
    segments: List[Dict],
    script_text: str
) -> List[TakeSelection]:
    """
    Select the best take for each segment from multiple options.
    
    Args:
        segments: List of segment dictionaries with multiple take options
        script_text: Expected script text
    
    Returns:
        List of TakeSelection with chosen takes
    """
    selections = []
    
    for segment in segments:
        segment_id = segment.get('id', '')
        takes = segment.get('takes', [])
        
        if not takes:
            continue
        
        best_take = None
        best_score = -1.0
        
        for take in takes:
            analysis = analyze_segment_transcript(
                take.get('transcript', ''),
                script_text,
                take.get('duration', 0.0)
            )
            
            if analysis.quality_score > best_score:
                best_score = analysis.quality_score
                best_take = {
                    'take_id': take.get('id'),
                    'confidence': analysis.confidence,
                    'reasons': analysis.issues
                }
        
        if best_take:
            selections.append(TakeSelection(
                segment_id=segment_id,
                video_segment=best_take['take_id'],
                confidence=best_take['confidence'],
                reasons=best_take['reasons']
            ))
    
    return selections


def main():
    if len(sys.argv) < 2:
        print("Usage: python analyze-take.py <segments_json>")
        sys.exit(1)
    
    segments_json = sys.argv[1]
    
    try:
        segments = json.loads(segments_json)
    except json.JSONDecodeError:
        # Assume it's a file path
        with open(segments_json, 'r', encoding='utf-8') as f:
            segments = json.load(f)
    
    script_text = ""
    if len(sys.argv) > 2:
        script_text = sys.argv[2]
    
    selections = select_best_takes(segments, script_text)
    
    print(json.dumps([
        {
            'segment_id': s.segment_id,
            'video_segment': s.video_segment,
            'confidence': s.confidence,
            'reasons': s.reasons
        }
        for s in selections
    ], indent=2))


if __name__ == '__main__':
    main()
