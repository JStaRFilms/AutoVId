# Builder Prompt

## Stack-Specific Instructions

### Tech Stack
- **Orchestration:** TypeScript + Node.js
- **AI/LLM:** Vercel AI SDK with Groq (primary) and OpenRouter (fallback)
- **Video Processing:** Python + FFmpeg
- **Animated Graphics:** Remotion (React-based)
- **Configuration:** JSON (no database)

### Setup Requirements

1. **Install Dependencies:**
   ```bash
   npm install ai-sdk @ai-sdk/groq @ai-sdk/openrouter
   pip install requests numpy
   npm install -g @remotion/cli
   ```

2. **Environment Variables:**
   Copy `.env.example` and fill in:
   ```
   GROQ_API_KEY=your_groq_key
   OPENROUTER_API_KEY=your_openrouter_key
   ```

3. **FFmpeg:**
   - Must be installed and in PATH
   - Verify: `ffmpeg -version`

4. **Configuration:**
   Create `autovid.config.json` with your asset paths:
   ```json
   {
     "assets": {
       "music_library": "path/to/your/music",
       "sfx_library": "path/to/your/sfx",
       "screen_recordings": "path/to/screens"
     }
   }
   ```

### Key Knowledge Sources

**Retention Rules Grounded In:**
- [`docs/📁 YouTube Brain/📂 Processed_Notes/Workflow/Phase 3.md`](docs/📁%20YouTube%20Brain/📂%20Processed_Notes/Workflow/Phase%203.md) - Hook structure, DISC layering, Loop Architecture
- [`docs/📁 YouTube Brain/📝 01-Prompt/Transcription Extraction Prompt.md`](docs/📁%20YouTube%20Brain/📝%2001-Prompt/Transcription%20Extraction%20Prompt.md) - Cut logic
- [`docs/📁 YouTube Brain/📝 01-Prompt/Video QA Prompt.md`](docs/📁%20YouTube%20Brain/📝%2001-Prompt/Video%20QA%20Prompt.md) - Quality audit criteria

## MUS Priority Order

### Phase 1: Foundation (Start Here)
1. **FR-012:** Global Asset Configuration
2. **FR-013:** LLM Provider Switching (Vercel AI SDK)
3. **FR-004:** Retention Rules Engine

### Phase 2: Core Scripts
4. **FR-001:** Audio-Video Sync
5. **FR-002:** Transcription & Word Timestamps
6. **FR-003:** Take Selection

### Phase 3: Intelligence & Editing
7. **FR-005:** Intelligent Cut Points
8. **FR-009:** Voice Command Detection

### Phase 4: Creative Components
9. **FR-007:** Animated B-Roll Components (Remotion)
10. **FR-008:** Kinetic Typography

### Phase 5: Assembly & Export
11. **FR-006:** B-Roll Insertion
12. **FR-010:** FFmpeg Assembly Pipeline
13. **FR-011:** Resolve XML Export

### Phase 6: Future (After MUS)
- FR-014: Progress Tracking
- FR-015: Multi-Provider B-Roll
- FR-016: Quality Audit
- FR-017: Project Templates
- FR-018: Batch Processing

## Special Considerations

### Cost Optimization
- Use Groq Whisper API free tier (20 RPM)
- Use Groq LLM for inference (free tier)
- Fallback to OpenRouter only if needed
- Cache transcription results

### Folder Structure Adaptability
- Scripts must work with your existing folder structure
- Use `autovid.config.json` for paths
- No new folder structure imposed on projects

### No Database
- All data stored in JSON files
- Project metadata in `00_Notes/`
- Transcripts in `00_Notes/transcript.json`
- Edit decisions in `00_Notes/edit_decisions.json`

## Quality Standards

Follow [`docs/Coding_Guidelines.md`](docs/Coding_Guidelines.md) for:
- TypeScript conventions
- Python conventions
- Error handling
- Logging
- Testing requirements

## Verification

After implementing each feature:
1. Run TypeScript compilation: `npx tsc --noEmit`
2. Test Python scripts individually
3. Verify FFmpeg is accessible
4. Check config loading works

*Good luck building AutoVId!*
