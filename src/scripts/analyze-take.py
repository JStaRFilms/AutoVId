#!/usr/bin/env python3
"""
Take Selection Analysis Script

Analyzes video segments to select the best takes based on script matching.
Uses fuzzy matching with SequenceMatcher for similarity detection.
"""

import json
import sys
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple
from difflib import SequenceMatcher


class TakeSelectionError(Exception):
    """Raised when no take meets minimum quality threshold."""
    pass


@dataclass
class TakeCandidate:
    """Represents a matching take candidate from the transcript."""
    start_word: int
    end_word: int
    text: str
    similarity: float
    matched_words: List[str] = field(default_factory=list)


@dataclass
class SegmentAnalysis:
    """Analysis result for a segment."""
    segment_id: str
    start_time: float
    end_time: float
    transcript: str
    confidence: float
    quality_score: float
    issues: List[str]


@dataclass
class TakeSelection:
    """Final take selection result."""
    segment_id: str
    video_segment: str
    confidence: float
    reasons: List[str]


def tokenize(text: str) -> List[str]:
    """
    Split text into words, normalize by removing punctuation and lowercasing.
    
    Args:
        text: Raw text to tokenize
        
    Returns:
        List of normalized word tokens
    """
    return [w.lower().strip('.,!?;:()[]{}"\'') for w in text.split()]


def calculate_similarity(text1: str, text2: str) -> float:
    """
    Calculate similarity ratio between two texts using SequenceMatcher.
    
    Args:
        text1: First text
        text2: Second text
        
    Returns:
        Similarity ratio between 0.0 and 1.0
    """
    tokens1 = tokenize(text1)
    tokens2 = tokenize(text2)
    return SequenceMatcher(None, tokens1, tokens2).ratio()


def find_matched_words(script_tokens: List[str], window: List[str]) -> List[str]:
    """
    Find which words from script matched in the window.
    
    Args:
        script_tokens: Tokenized script words
        window: Window of transcript words
        
    Returns:
        List of matched words
    """
    window_lower = [w.lower() for w in window]
    matched = []
    for s_token in script_tokens:
        if s_token in window_lower:
            matched.append(s_token)
    return matched


def find_best_take(
    script: str,
    transcript_words: List[str],
    tolerance: float = 0.7
) -> Tuple[TakeCandidate, float]:
    """
    Find best matching take from transcript for script using sliding window.
    
    Args:
        script: The expected script text
        transcript_words: List of transcript words with timestamps
        tolerance: Minimum similarity threshold (default 0.7)
        
    Returns:
        Tuple of (best_candidate, overall_confidence)
        
    Raises:
        TakeSelectionError: If no take meets minimum quality threshold
    """
    script_tokens = tokenize(script)
    script_length = len(script_tokens)
    
    if script_length == 0:
        raise TakeSelectionError("Script is empty")
    
    if len(transcript_words) < script_length:
        raise TakeSelectionError(
            f"Transcript too short ({len(transcript_words)} words) "
            f"for script ({script_length} words)"
        )
    
    best_candidate: Optional[TakeCandidate] = None
    best_similarity = 0.0
    
    # Slide window over transcript
    for i in range(len(transcript_words) - script_length + 1):
        window = transcript_words[i:i + script_length]
        window_text = ' '.join(window)
        
        similarity = calculate_similarity(script, window_text)
        
        if similarity > best_similarity:
            # Check for acceptable variations
            if similarity >= tolerance:
                best_similarity = similarity
                best_candidate = TakeCandidate(
                    start_word=i,
                    end_word=i + script_length,
                    text=window_text,
                    similarity=similarity,
                    matched_words=find_matched_words(script_tokens, window)
                )
    
    if best_candidate is None:
        raise TakeSelectionError(
            f"No take meets minimum quality threshold (tolerance: {tolerance}). "
            f"Best similarity found: {best_similarity:.2f}"
        )
    
    # Calculate overall confidence
    confidence = best_similarity
    
    return best_candidate, confidence


def analyze_segment_transcript(
    segment_transcript: str,
    script_text: str,
    expected_duration: float
) -> SegmentAnalysis:
    """
    Analyze a video segment against the expected script.
    
    Args:
        segment_transcript: What was actually said in the segment
        script_text: What should have been said
        expected_duration: Expected duration of this segment
    
    Returns:
        SegmentAnalysis with quality scores
    """
    # Use fuzzy matching for similarity check
    similarity = calculate_similarity(script_text, segment_transcript)
    
    # Calculate quality score based on multiple factors
    quality_score = similarity * 0.7 + 0.3  # Base score
    
    issues = []
    if similarity < 0.5:
        issues.append("Low script match")
    if len(segment_transcript) < 10:
        issues.append("Segment too short")
    if similarity < 0.7:
        issues.append(f"Similarity below threshold: {similarity:.2f}")
    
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
    script_text: str,
    tolerance: float = 0.7
) -> List[TakeSelection]:
    """
    Select the best take for each segment from multiple options.
    
    Args:
        segments: List of segment dictionaries with multiple take options,
                 OR list of word strings from transcript
        script_text: Expected script text
        tolerance: Minimum similarity threshold
        
    Returns:
        List of TakeSelection with chosen takes
    """
    selections = []
    
    # Handle empty or None segments
    if not segments:
        return [TakeSelection(
            segment_id="default",
            video_segment="full_transcript",
            confidence=1.0,
            reasons=["No segment data - using full transcript"]
        )]
    
    # Handle case where segments is a list of words (transcript format)
    if isinstance(segments, list) and len(segments) > 0:
        # Check if segments is a list of strings (words from transcript)
        if isinstance(segments[0], str):
            # This is a transcript with word list, not segment data
            # Return empty selections with a placeholder
            return [TakeSelection(
                segment_id="full_transcript",
                video_segment="full_transcript",
                confidence=1.0,
                reasons=["Using full transcript - no segment boundaries defined"]
            )]
    
    for segment in segments:
        # Handle both dict and other types
        if not isinstance(segment, dict):
            continue
            
        segment_id = segment.get('id', '')
        takes = segment.get('takes', [])
        
        if not takes:
            continue
        
        best_take = None
        best_score = -1.0
        
        for take in takes:
            if not isinstance(take, dict):
                continue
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
        
        if best_take and best_take['confidence'] >= tolerance:
            selections.append(TakeSelection(
                segment_id=segment_id,
                video_segment=best_take['take_id'],
                confidence=best_take['confidence'],
                reasons=best_take['reasons']
            ))
        elif best_take:
            # Include low-confidence takes with warning
            selections.append(TakeSelection(
                segment_id=segment_id,
                video_segment=best_take['take_id'],
                confidence=best_take['confidence'],
                reasons=['Low confidence - below threshold'] + best_take['reasons']
            ))
    
    return selections


def find_take_with_indices(
    script: str,
    transcript_words: List[str],
    tolerance: float = 0.7
) -> Dict:
    """
    Find best take with start/end word indices and confidence score.
    
    Args:
        script: Expected script text
        transcript_words: List of transcript word objects with 'word' key
        tolerance: Minimum similarity threshold
        
    Returns:
        Dictionary with best take info and indices
    """
    # Extract just the words if transcript_words contains objects
    words = [w['word'] if isinstance(w, dict) else w for w in transcript_words]
    
    candidate, confidence = find_best_take(script, words, tolerance)
    
    return {
        'start_word': candidate.start_word,
        'end_word': candidate.end_word,
        'text': candidate.text,
        'similarity': candidate.similarity,
        'confidence': confidence,
        'matched_words': candidate.matched_words,
        'meets_threshold': confidence >= tolerance
    }


def main():
    if len(sys.argv) < 2:
        print("Usage: python analyze-take.py <segments_json> [script_text]")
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
    
    try:
        selections = select_best_takes(segments, script_text)
        
        result = [
            {
                'segment_id': s.segment_id,
                'video_segment': s.video_segment,
                'confidence': s.confidence,
                'reasons': s.reasons
            }
            for s in selections
        ]
        
        print(json.dumps(result, indent=2))
        
    except TakeSelectionError as e:
        print(json.dumps({'error': str(e)}, indent=2))
        sys.exit(1)


if __name__ == '__main__':
    main()
