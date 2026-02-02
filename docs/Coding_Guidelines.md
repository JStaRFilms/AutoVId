# AutoVId Coding Guidelines

> **THE LAW** — All code MUST follow these guidelines.

## Language Conventions

### TypeScript

- Use TypeScript for all orchestration code (`src/`)
- Use explicit types for function parameters and return values
- Use interfaces over types for object shapes
- Use `const` by default, `let` only when reassignment is necessary
- Use async/await over raw promises
- Use template literals over string concatenation
- Use optional chaining (`?.`) and nullish coalescing (`??`)
- Use descriptive variable names (no single letters except loop indices)

```typescript
// ✅ Good
interface EditDecision {
  timestamp: number;
  action: 'cut' | 'broll' | 'punchin' | 'pattern_interrupt';
  reason: string;
  confidence: number;
}

async function analyzeTranscript(
  transcript: string,
  config: Config
): Promise<EditDecision[]> {
  // ...
}

// ❌ Bad
interface EditDecision { // Using type instead of interface
  timestamp: number;
  action: string; // Not using union type
}

async function analyze(t: string, c: any): Promise<any> { // No explicit types
  // ...
}
```

### Python

- Use Python 3.9+ type hints
- Use `snake_case` for functions and variables
- Use `PascalCase` for classes
- Use `f-strings` over `.format()`
- Use list comprehensions where appropriate
- Use dataclasses for structured data

```python
# ✅ Good
from dataclasses import dataclass
from typing import List

@dataclass
class SyncResult:
    offset_seconds: float
    confidence: float
    method: str

def sync_audio(video_path: str, audio_path: str) -> SyncResult:
    # ...
```

### Configuration Files

- Use JSON for config files (no YAML to avoid extra dependencies)
- Use `.env.example` for environment variable templates
- Validate config at startup, fail fast with clear errors

## Project Structure

```
autovid/
├── src/
│   ├── agents/          # Agent orchestration (TypeScript)
│   │   └── video-editor.ts
│   ├── scripts/         # Processing scripts (Python)
│   │   ├── sync-audio.py
│   │   ├── transcribe.py
│   │   └── analyze-take.py
│   ├── components/      # Remotion components (TypeScript/React)
│   │   ├── BRollCode.tsx
│   │   └── BRollDiagram.tsx
│   ├── lib/             # Core libraries
│   │   ├── llm.ts       # Vercel AI SDK setup
│   │   ├── retention-rules.ts
│   │   ├── config.ts
│   │   └── sync.ts
│   └── index.ts         # Entry point
├── autovid.config.json  # Global config
├── .env.example
├── package.json
└── tsconfig.json
```

## Code Quality Rules

### 1. Error Handling

- Always handle errors gracefully
- Log errors with context (use structured logging)
- Fail fast on configuration errors
- Provide user-friendly error messages

```typescript
// ✅ Good
try {
  const result = await transcribeAudio(audioPath);
  return result;
} catch (error) {
  logger.error({ error, audioPath }, 'Transcription failed');
  throw new TranscriptionError(`Failed to transcribe ${audioPath}: ${error.message}`);
}

// ❌ Bad
try {
  // ...
} catch (e) {
  console.log(e); // No context, swallowed error
}
```

### 2. Logging

- Use structured logging with metadata
- Log at appropriate levels (INFO, WARN, ERROR)
- Don't log sensitive information (API keys, etc.)

### 3. Testing

- Write unit tests for core logic
- Use meaningful test descriptions
- Test edge cases and error conditions

### 4. Documentation

- Document public APIs with JSDoc/TypeDoc
- Keep comments up to date with code
- Use comments to explain "why", not "what"

## LLM Integration Rules

### Vercel AI SDK Usage

- Use the SDK for provider switching (Groq ↔ OpenRouter)
- Set appropriate temperature (0.1-0.3 for analysis)
- Cache responses when possible
- Handle rate limits gracefully

```typescript
import { createGroq } from '@ai-sdk/groq';

const groq = createGroq({ apiKey: process.env.GROQ_API_KEY });

export async function analyzeWithLLM(
  prompt: string,
  options: { temperature?: number } = {}
): Promise<string> {
  const result = await groq('llama-3.3-70b-versatile', {
    prompt,
    temperature: options.temperature ?? 0.3,
  });
  return result.text;
}
```

### Prompt Engineering

- Use system prompts for role definition
- Include examples (few-shot learning) when helpful
- Request JSON output for structured responses
- Ground prompts in the YouTube Brain knowledge base

## File Handling

- Use absolute paths for file operations
- Validate file existence before processing
- Clean up temporary files after processing
- Use streaming for large files

## Performance

- Process videos in chunks when possible
- Use parallel processing for independent tasks
- Cache expensive operations (transcription, LLM calls)
- Monitor memory usage for long-running processes

## Git Conventions

- Use semantic commit messages: `feat:`, `fix:`, `docs:`, `refactor:`
- Keep commits small and focused
- Write meaningful commit messages

## References

- [`docs/GENESIS.md`](docs/GENESIS.md) - Project vision and architecture
- [`docs/Project_Requirements.md`](docs/Project_Requirements.md) - Feature requirements
- [`docs/📁 YouTube Brain/📂 Processed_Notes/Workflow/Phase 3.md`](docs/📁%20YouTube%20Brain/📂%20Processed_Notes/Workflow/Phase%203.md) - Retention rules source
