#!/usr/bin/env python3
"""
Transcription Script

Uses Whisper to transcribe audio with word-level timestamps.
"""

import subprocess
import json
import sys
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class WordTimestamp:
    word: str
    start: float
    end: float
    confidence: float


@dataclass
class TranscriptionResult:
    text: str
    words: List[WordTimestamp]
    language: str
    duration: float
    success: bool
    error: Optional[str]


def transcribe_whisper(audio_path: str, model: str = "base") -> TranscriptionResult:
    """
    Transcribe audio using OpenAI Whisper.
    
    Args:
        audio_path: Path to audio file
        model: Whisper model size (tiny, base, small, medium, large)
    
    Returns:
        TranscriptionResult with text and word timestamps
    """
    try:
        cmd = [
            'whisper', audio_path,
            '--model', model,
            '--output_format', 'json',
            '--word_timestamps', 'True'
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
        
        # Whisper outputs JSON to a file, read it
        import os
        json_path = audio_path
        if audio_path.endswith('.mp3'):
            json_path = audio_path[:-4] + '.json'
        elif audio_path.endswith('.wav'):
            json_path = audio_path[:-4] + '.json'
        elif audio_path.endswith('.m4a'):
            json_path = audio_path[:-4] + '.json'
        else:
            json_path = audio_path + '.json'
        
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        words = [
            WordTimestamp(
                word=w['word'],
                start=w['start'],
                end=w['end'],
                confidence=w.get('probability', 1.0)
            )
            for segment in data.get('segments', [])
            for w in segment.get('words', [])
        ]
        
        return TranscriptionResult(
            text=data.get('text', ''),
            words=words,
            language=data.get('language', 'en'),
            duration=data.get('duration', 0.0),
            success=True,
            error=None
        )
        
    except subprocess.TimeoutExpired:
        return TranscriptionResult(
            text='',
            words=[],
            language='en',
            duration=0.0,
            success=False,
            error='Transcription timed out'
        )
    except FileNotFoundError:
        return TranscriptionResult(
            text='',
            words=[],
            language='en',
            duration=0.0,
            success=False,
            error='Whisper not found. Install with: pip install openai-whisper'
        )
    except Exception as e:
        return TranscriptionResult(
            text='',
            words=[],
            language='en',
            duration=0.0,
            success=False,
            error=f'Error: {str(e)}'
        )


def main():
    if len(sys.argv) < 2:
        print("Usage: python transcribe.py <audio_path> [model]")
        sys.exit(1)
    
    audio_path = sys.argv[1]
    model = sys.argv[2] if len(sys.argv) > 2 else "base"
    
    result = transcribe_whisper(audio_path, model)
    
    print(json.dumps({
        'success': result.success,
        'text': result.text,
        'language': result.language,
        'duration': result.duration,
        'words': [
            {
                'word': w.word,
                'start': w.start,
                'end': w.end,
                'confidence': w.confidence
            }
            for w in result.words
        ],
        'error': result.error
    }, indent=2))


if __name__ == '__main__':
    main()
