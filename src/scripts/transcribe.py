#!/usr/bin/env python3
"""
Transcription Script

Uses Groq Whisper API for fast transcription with word-level timestamps.
Supports local Whisper as fallback.
"""

import os
import json
import sys
import time
from dataclasses import dataclass, asdict
from typing import List, Optional
from pathlib import Path

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # dotenv not installed, will try environment variables only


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


def get_groq_api_key() -> Optional[str]:
    """Get Groq API key from environment or config file."""
    # Check environment variable
    api_key = os.environ.get('GROQ_API_KEY')
    if api_key:
        return api_key
    
    # Check config file
    config_path = os.path.expanduser('~/.autovid/config.json')
    if os.path.exists(config_path):
        try:
            with open(config_path, 'r') as f:
                config = json.load(f)
                return config.get('groq_api_key')
        except Exception:
            pass
    
    return None


def transcribe_groq(
    audio_path: str,
    api_key: str,
    model: str = "whisper-large-v3-turbo",
    max_retries: int = 3
) -> TranscriptionResult:
    """
    Transcribe audio using Groq Whisper API.
    
    Args:
        audio_path: Path to audio file
        api_key: Groq API key
        model: Whisper model to use
        max_retries: Number of retry attempts
    
    Returns:
        TranscriptionResult with text and word timestamps
    """
    import requests
    
    url = "https://api.groq.com/openai/v1/audio/transcriptions"
    
    headers = {
        "Authorization": f"Bearer {api_key}"
    }
    
    # Check file exists and get size
    if not os.path.exists(audio_path):
        return TranscriptionResult(
            text='',
            words=[],
            language='en',
            duration=0.0,
            success=False,
            error=f'Audio file not found: {audio_path}'
        )
    
    file_size = os.path.getsize(audio_path)
    if file_size > 25 * 1024 * 1024:  # 25MB limit
        return TranscriptionResult(
            text='',
            words=[],
            language='en',
            duration=0.0,
            success=False,
            error='Audio file too large (>25MB). Groq limit.'
        )
    
    data = {
        "model": model,
        "response_format": "verbose_json",
        "language": "en",
        "timestamp_granularities[]": "word"
    }
    
    last_error = None
    
    for attempt in range(max_retries):
        try:
            # Open file fresh for each attempt
            with open(audio_path, "rb") as audio_file:
                files = {
                    "file": (os.path.basename(audio_path), audio_file, "audio/*")
                }
                
                response = requests.post(url, headers=headers, files=files, data=data, timeout=120)
            
            if response.status_code == 200:
                result = response.json()
                
                # Extract word-level timestamps
                words = []
                for w in result.get("words", []):
                    words.append(WordTimestamp(
                        word=w.get("word", ""),
                        start=w.get("start", 0.0),
                        end=w.get("end", 0.0),
                        confidence=w.get("probability", 1.0)
                    ))
                
                return TranscriptionResult(
                    text=result.get("text", ""),
                    words=words,
                    language=result.get("language", "en"),
                    duration=result.get("duration", 0.0),
                    success=True,
                    error=None
                )
            
            elif response.status_code == 429:
                # Rate limited - wait and retry
                wait_time = (attempt + 1) * 10  # Wait longer each attempt
                if attempt < max_retries - 1:
                    time.sleep(wait_time)
                    continue
                else:
                    last_error = "Rate limited (429). Groq free tier limit: 20 RPM"
            
            elif response.status_code == 401:
                last_error = "Invalid API key"
            
            else:
                try:
                    error_msg = response.json().get("error", {}).get("message", "Unknown error")
                except:
                    error_msg = response.text
                last_error = f"API error ({response.status_code}): {error_msg}"
        
        except requests.exceptions.ConnectionError as e:
            last_error = f"Connection error: {str(e)}"
            if attempt < max_retries - 1:
                time.sleep(2)
                continue
        
        except requests.exceptions.Timeout:
            last_error = "Request timed out"
            if attempt < max_retries - 1:
                time.sleep(5)
                continue
        
        except Exception as e:
            last_error = f"Error: {str(e)}"
            break
    
    return TranscriptionResult(
        text='',
        words=[],
        language='en',
        duration=0.0,
        success=False,
        error=last_error or "Transcription failed"
    )


def transcribe_local(
    audio_path: str,
    model: str = "base"
) -> TranscriptionResult:
    """
    Transcribe audio using local Whisper as fallback.
    
    Args:
        audio_path: Path to audio file
        model: Whisper model size (tiny, base, small, medium, large)
    
    Returns:
        TranscriptionResult with text and word timestamps
    """
    try:
        import subprocess
        
        cmd = [
            'whisper', audio_path,
            '--model', model,
            '--output_format', 'json',
            '--word_timestamps', 'True'
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
        
        # Whisper outputs JSON to a file
        json_path = audio_path
        for ext in ['.mp3', '.wav', '.m4a', '.flac', '.ogg']:
            if audio_path.lower().endswith(ext):
                json_path = audio_path[:-len(ext)] + '.json'
                break
        else:
            json_path = audio_path + '.json'
        
        if not os.path.exists(json_path):
            return TranscriptionResult(
                text='',
                words=[],
                language='en',
                duration=0.0,
                success=False,
                error='Whisper did not produce output file'
            )
        
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        words = []
        for segment in data.get('segments', []):
            for w in segment.get('words', []):
                words.append(WordTimestamp(
                    word=w.get('word', ''),
                    start=w.get('start', 0.0),
                    end=w.get('end', 0.0),
                    confidence=w.get('probability', 1.0)
                ))
        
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
            error='Local Whisper transcription timed out'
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


def transcribe_audio(
    audio_path: str,
    api_key: Optional[str] = None,
    prefer_api: bool = True
) -> TranscriptionResult:
    """
    Transcribe audio, trying Groq API first, then local Whisper.
    
    Args:
        audio_path: Path to audio file
        api_key: Optional Groq API key (auto-detected if not provided)
        prefer_api: If True, try API first; if False, use local Whisper only
    
    Returns:
        TranscriptionResult with text and word timestamps
    """
    # Try API if key available and preferred
    if prefer_api:
        if not api_key:
            api_key = get_groq_api_key()
        
        if api_key:
            print("Using Groq Whisper API...")
            result = transcribe_groq(audio_path, api_key)
            if result.success:
                return result
            else:
                print(f"API failed: {result.error}, falling back to local Whisper")
        else:
            print("No Groq API key found, using local Whisper")
    
    # Fallback to local Whisper
    print("Using local Whisper...")
    return transcribe_local(audio_path)


def export_transcript(result: TranscriptionResult, output_path: str) -> bool:
    """
    Export transcription result to JSON file.
    
    Args:
        result: TranscriptionResult to export
        output_path: Path for output JSON file
    
    Returns:
        True if successful, False otherwise
    """
    try:
        output = {
            "text": result.text,
            "language": result.language,
            "duration": result.duration,
            "words": [asdict(w) for w in result.words],
            "success": result.success,
            "error": result.error
        }
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(output, f, indent=2)
        
        return True
    except Exception:
        return False


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print("Usage: python transcribe.py <audio_path> [output_path] [--local]")
        print("  audio_path: Path to audio file")
        print("  output_path: Optional output path (default: transcript.json)")
        print("  --local: Use local Whisper instead of Groq API")
        sys.exit(1)
    
    audio_path = sys.argv[1]
    output_path = sys.argv[2] if len(sys.argv) > 2 else "transcript.json"
    use_local = '--local' in sys.argv
    
    result = transcribe_audio(audio_path, prefer_api=not use_local)
    
    # Output result as JSON
    output_data = {
        'success': result.success,
        'text': result.text,
        'language': result.language,
        'duration': result.duration,
        'word_count': len(result.words),
        'error': result.error
    }
    
    print(json.dumps(output_data, indent=2))
    
    # Export to file
    if export_transcript(result, output_path):
        print(f"\nTranscript exported to: {output_path}")
    else:
        print(f"\nFailed to export transcript to: {output_path}")
        sys.exit(1)
    
    if not result.success:
        sys.exit(1)


if __name__ == '__main__':
    main()
