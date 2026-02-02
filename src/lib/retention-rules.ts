/**
 * Retention Rules Engine
 * 
 * Implements YouTube retention psychology for video editing decisions
 * Integrates with LLM for semantic analysis and YouTube Brain knowledge base
 */

import {
    analyzeWithLLM,
    analyzeTranscript,
    LLMOptions
} from './llm';

// ============================================================================
// Type Definitions
// ============================================================================

export type EditAction = 'cut' | 'broll' | 'punchin' | 'pattern_interrupt' | 'caption';

export interface RetentionRule {
    id: string;
    name: string;
    description: string;
    apply: (context: RetentionContext) => EditDecision[];
}

export interface RetentionContext {
    transcript: string;
    timestamps: WordTimestamp[];
    duration: number;
    currentPosition: number;
    script?: string;
}

export interface WordTimestamp {
    word: string;
    start: number;
    end: number;
    confidence: number;
}

export interface EditDecision {
    timestamp: number;
    action: EditAction;
    reason: string;
    confidence: number;
}

export interface RetentionAnalysis {
    decisions: EditDecision[];
    hookQuality: { score: number; feedback: string };
    retentionWarnings: { timestamp: number; issue: string; severity: 'low' | 'medium' | 'high' }[];
    discAnalysis: { dominant: string; influential: string; conscientious: string; steady: string };
}

export interface LLMSuggestion {
    cut_points: Array<{ timestamp: number; reason: string }>;
    broll_requirements: Array<{ timestamp: number; duration: number; topic: string }>;
    emphasis_words: string[];
    hook_quality: { score: number; feedback: string };
    retention_warnings: Array<{ timestamp: number; issue: string; severity: 'low' | 'medium' | 'high' }>;
    disc_analysis: { dominant: string; influential: string; conscientious: string; steady: string };
}

// ============================================================================
// Hook Structure Analysis (0:00-0:45)
// ============================================================================

/**
 * Analyze hook structure in first 45 seconds
 */
export function analyzeHookStructure(
    context: RetentionContext
): EditDecision[] {
    const decisions: EditDecision[] = [];
    const hookEnd = 45; // First 45 seconds

    // Find words in the first 45 seconds
    const hookWords = context.timestamps.filter(ts => ts.start < hookEnd);
    const hookText = hookWords.map(ts => ts.word).join(' ');

    // Check for hook elements
    const hasScrollStopper = /\b(secret|warning|challenge|truth|finally|amazing|insane|incredible)\b/i.test(hookText);
    const hasStakes = /\b(cost|price| consequence|lose|miss| risk|danger)\b/i.test(hookText);
    const hasPromise = /\b(step|simple|easy|learn|discover|master)\b/i.test(hookText);

    // Score the hook
    let hookScore = 0;
    let feedback: string[] = [];

    if (hasScrollStopper) {
        hookScore += 0.3;
        feedback.push('✓ Scroll-stopper detected');
    } else {
        feedback.push('✗ Missing scroll-stopper elements');
    }

    if (hasStakes) {
        hookScore += 0.3;
        feedback.push('✓ Stakes/context detected');
    } else {
        feedback.push('✗ Missing stakes/context');
    }

    if (hasPromise) {
        hookScore += 0.3;
        feedback.push('✓ Payoff promise detected');
    } else {
        feedback.push('✗ Missing payoff promise');
    }

    // If hook is weak, suggest starting with B-roll
    if (hookScore < 0.6) {
        decisions.push({
            timestamp: 0,
            action: 'broll',
            reason: `Hook quality low (${(hookScore * 100).toFixed(0)}%). Start with engaging B-roll: ${feedback.join(', ')}`,
            confidence: 0.85
        });
    } else {
        decisions.push({
            timestamp: 0,
            action: 'cut',
            reason: `Hook quality good (${(hookScore * 100).toFixed(0)}%). Keep tight: ${feedback.join(', ')}`,
            confidence: 0.9
        });
    }

    return decisions;
}

// ============================================================================
// DISC Layering Detection
// ============================================================================

/**
 * Analyze DISC personality types in content
 */
export function analyzeDISCAnalysis(
    context: RetentionContext
): { decisions: EditDecision[]; analysis: { dominant: string; influential: string; conscientious: string; steady: string } } {
    const decisions: EditDecision[] = [];
    const text = context.timestamps.map(ts => ts.word).join(' ');

    // Detect DISC patterns
    const hasDominant = /\b(result|bottom.line|conclusion|winning|success|achieve|proven|guarantee)\b/i.test(text);
    const hasInfluential = /\b(story|amazing|incredible|love|feel|excited|passion|journey)\b/i.test(text);
    const hasConscientious = /\b(data|research|fact|statistic|evidence|study|prove|according)\b/i.test(text);
    const hasSteady = /\b(step.by.step|follow|process|method|guide|together|support)\b/i.test(text);

    const analysis = {
        dominant: hasDominant ? 'High - Results-focused' : 'Low - Add results-driven language',
        influential: hasInfluential ? 'High - Story/emotion focused' : 'Low - Add storytelling elements',
        conscientious: hasConscientious ? 'High - Data/logic focused' : 'Low - Add evidence',
        steady: hasSteady ? 'High - Step-by-step focused' : 'Low - Add guidance elements'
    };

    // Suggest B-roll for dominant sections
    if (hasDominant) {
        decisions.push({
            timestamp: 5,
            action: 'broll',
            reason: 'D-type content detected - Visual payoff/results needed',
            confidence: 0.8
        });
    }

    // Suggest patterns for influential sections
    if (hasInfluential) {
        decisions.push({
            timestamp: 10,
            action: 'pattern_interrupt',
            reason: 'I-type content detected - Add emotion-driven cut',
            confidence: 0.75
        });
    }

    return { decisions, analysis };
}

// ============================================================================
// Loop Architecture (30-second cycles)
// ============================================================================

/**
 * Analyze loop architecture for 30-second content cycles
 */
export function analyzeLoopArchitecture(
    context: RetentionContext
): EditDecision[] {
    const decisions: EditDecision[] = [];
    const cycleLength = 30; // 30-second cycles

    for (let pos = cycleLength; pos < context.duration; pos += cycleLength) {
        // Find the closest word timestamp to this position
        const cycleEnd = context.timestamps.find(ts => ts.start >= pos);
        const cycleStart = context.timestamps.find(ts => ts.start >= pos - cycleLength);

        if (cycleEnd && cycleStart) {
            const cycleText = context.timestamps
                .filter(ts => ts.start >= cycleStart.start && ts.start <= cycleEnd.start)
                .map(ts => ts.word)
                .join(' ');

            // Check for loop elements
            const hasOpenLoop = /\b(what.if|why|how|imagine|think about|wonder)\b/i.test(cycleText);
            const hasBridge = /\b(now|next|then|after|finally|result)\b/i.test(cycleText);
            const hasPayoff = /\b(because|so|therefore|that's why|result)\b/i.test(cycleText);

            if (!hasOpenLoop || !hasBridge || !hasPayoff) {
                decisions.push({
                    timestamp: cycleEnd.start,
                    action: 'broll',
                    reason: `Loop cycle incomplete at ${pos}s - ${!hasOpenLoop ? 'Missing open loop. ' : ''}${!hasBridge ? 'Missing bridge. ' : ''}${!hasPayoff ? 'Missing payoff.' : ''}`,
                    confidence: 0.7
                });
            } else {
                decisions.push({
                    timestamp: cycleEnd.start,
                    action: 'pattern_interrupt',
                    reason: `Loop cycle complete at ${pos}s - Good pacing`,
                    confidence: 0.8
                });
            }
        }
    }

    return decisions;
}

// ============================================================================
// Cut Points (3-5 second intervals)
// ============================================================================

/**
 * Generate cut points at 3-5 second intervals
 */
export function generateCutPoints(
    context: RetentionContext
): EditDecision[] {
    const decisions: EditDecision[] = [];
    const minCutInterval = 3;
    const maxCutInterval = 5;
    let lastCutTime = 15; // Don't cut in first 15 seconds (hook)

    // Find words at cut intervals
    for (let pos = lastCutTime + minCutInterval; pos < context.duration; pos += minCutInterval) {
        // Randomize slightly within 3-5 second range
        const nextCut = pos + Math.random() * (maxCutInterval - minCutInterval);

        if (nextCut < context.duration) {
            const cutPoint = context.timestamps.find(ts => ts.start >= nextCut);

            if (cutPoint) {
                decisions.push({
                    timestamp: cutPoint.start,
                    action: 'cut',
                    reason: `Cut interval (${(nextCut - lastCutTime).toFixed(1)}s) - Maintain pacing`,
                    confidence: 0.7
                });
                lastCutTime = nextCut;
            }
        }
    }

    return decisions;
}

// ============================================================================
// Pattern Interrupts (45-60 second intervals)
// ============================================================================

/**
 * Generate pattern interrupts at 45-60 second intervals
 */
export function generatePatternInterrupts(
    context: RetentionContext
): EditDecision[] {
    const decisions: EditDecision[] = [];
    const minInterruptInterval = 45;
    const maxInterruptInterval = 60;

    for (let pos = minInterruptInterval; pos < context.duration; pos += maxInterruptInterval) {
        const interruptPoint = context.timestamps.find(ts => ts.start >= pos);

        if (interruptPoint) {
            decisions.push({
                timestamp: interruptPoint.start,
                action: 'pattern_interrupt',
                reason: 'Pattern interrupt - Prevent viewer fatigue',
                confidence: 0.8
            });
        }
    }

    return decisions;
}

// ============================================================================
// Built-in Retention Rules
// ============================================================================

export const BUILTIN_RULES: RetentionRule[] = [
    {
        id: 'hook-rule',
        name: 'Hook Rule',
        description: 'Analyze and optimize first 45 seconds',
        apply: analyzeHookStructure,
    },
    {
        id: 'disc-rule',
        name: 'DISC Layering Rule',
        description: 'Detect and optimize DISC personality patterns',
        apply: (context) => analyzeDISCAnalysis(context).decisions,
    },
    {
        id: 'loop-rule',
        name: 'Loop Architecture Rule',
        description: 'Ensure 30-second content cycles with open loops',
        apply: analyzeLoopArchitecture,
    },
    {
        id: 'cut-interval-rule',
        name: 'Cut Interval Rule',
        description: 'Cut every 3-5 seconds to maintain engagement',
        apply: generateCutPoints,
    },
    {
        id: 'pattern-interrupt-rule',
        name: 'Pattern Interrupt Rule',
        description: 'Insert visual change every 45-60 seconds',
        apply: generatePatternInterrupts,
    },
];

// ============================================================================
// LLM-Powered Retention Engine
// ============================================================================

export class RetentionEngine {
    private llmOptions: LLMOptions;

    constructor(llmOptions: LLMOptions = {}) {
        this.llmOptions = llmOptions;
    }

    /**
     * Analyze transcript and generate edit decisions using LLM
     */
    async analyzeWithLLM(
        transcript: string,
        script: string,
        rules: string[] = []
    ): Promise<RetentionAnalysis> {
        // Build comprehensive prompt with YouTube psychology
        const prompt = this.buildAnalysisPrompt(transcript, script, rules);

        try {
            const response = await analyzeTranscript(transcript, rules, this.llmOptions);

            // Parse JSON response
            const suggestion = JSON.parse(response) as LLMSuggestion;

            // Convert to EditDecision array
            const decisions = this.generateDecisions(suggestion);

            return {
                decisions,
                hookQuality: suggestion.hook_quality,
                retentionWarnings: suggestion.retention_warnings,
                discAnalysis: suggestion.disc_analysis
            };
        } catch (error) {
            console.error('LLM analysis failed:', error);
            // Fallback to rule-based analysis
            return this.analyzeWithRules(transcript, [], script);
        }
    }

    /**
     * Analyze using built-in rules (no LLM)
     */
    analyzeWithRules(
        transcript: string,
        timestamps: WordTimestamp[] = [],
        script: string = ''
    ): RetentionAnalysis {
        const context: RetentionContext = {
            transcript,
            timestamps,
            duration: this.estimateDuration(timestamps, transcript),
            currentPosition: 0,
            script
        };

        const allDecisions: EditDecision[] = [];

        // Apply all built-in rules
        for (const rule of BUILTIN_RULES) {
            const decisions = rule.apply(context);
            allDecisions.push(...decisions);
        }

        // Sort by timestamp
        const sortedDecisions = allDecisions.sort((a, b) => a.timestamp - b.timestamp);

        return {
            decisions: sortedDecisions,
            hookQuality: { score: 0.5, feedback: 'Rule-based analysis' },
            retentionWarnings: [],
            discAnalysis: { dominant: 'Not analyzed', influential: 'Not analyzed', conscientious: 'Not analyzed', steady: 'Not analyzed' }
        };
    }

    /**
     * Build analysis prompt for LLM
     */
    private buildAnalysisPrompt(
        transcript: string,
        script: string,
        additionalRules: string[]
    ): string {
        return `
You are an expert YouTube editor following the AutoVId methodology.

## YOUR KNOWLEDGE BASE:

### Hook Structure (0:00-0:45)
- First 5 seconds: Scroll-stopper (Ego Trap, Challenge, Action, Secret, Warning, Story)
- 5-15 seconds: Context & Stakes (Cost of Inaction)
- 15-30 seconds: Input Bias ("I spent X doing Y")
- 30-45 seconds: Payoff Promise ("3 simple steps...")

### DISC Layering
- D (Dominant): Bottom line, results, winning, success
- I (Influential): Story, emotion, excitement, journey
- C (Conscientious): Data, logic, evidence, facts
- S (Steady): Step-by-step, guidance, support

### Loop Cycle (Every 30 seconds)
1. Open Loop (question, knowledge gap)
2. Content (DISC layered)
3. 30-Second Snap
4. Payoff
5. Bridge (open next loop)

### Edit Rules
- Cut every 3-5 seconds
- Pattern interrupt every 45-60 seconds
- Remove filler words (um, ah, you know)
- Add B-roll for emphasis

## TASK
Analyze this transcript and script, then return JSON:

### Script:
${script}

### Transcript:
${transcript}

${additionalRules.length > 0 ? `### Additional Rules:\n${additionalRules.join('\n')}` : ''}

## OUTPUT FORMAT:
{
  "cut_points": [{"timestamp": number, "reason": "string"}],
  "broll_requirements": [{"timestamp": number, "duration": number, "topic": "string"}],
  "emphasis_words": ["word1", "word2"],
  "hook_quality": {"score": number, "feedback": "string"},
  "retention_warnings": [{"timestamp": number, "issue": "string", "severity": "low|medium|high"}],
  "disc_analysis": {"dominant": "string", "influential": "string", "conscientious": "string", "steady": "string"}
}

Only return valid JSON, no other text.
        `.trim();
    }

    /**
     * Generate EditDecision array from LLM suggestions
     */
    private generateDecisions(suggestion: LLMSuggestion): EditDecision[] {
        const decisions: EditDecision[] = [];

        // Generate cut points
        for (const point of suggestion.cut_points || []) {
            decisions.push({
                timestamp: point.timestamp,
                action: 'cut',
                reason: point.reason,
                confidence: 0.85
            });
        }

        // Generate B-roll requirements
        for (const broll of suggestion.broll_requirements || []) {
            decisions.push({
                timestamp: broll.timestamp,
                action: 'broll',
                reason: `B-roll topic: ${broll.topic} (${broll.duration}s)`,
                confidence: 0.8
            });
        }

        // Generate emphasis words for captions
        for (const word of suggestion.emphasis_words || []) {
            decisions.push({
                timestamp: 0,
                action: 'caption',
                reason: `Emphasis word: ${word}`,
                confidence: 0.75
            });
        }

        // Generate pattern interrupts
        for (const warning of suggestion.retention_warnings || []) {
            if (warning.severity === 'high') {
                decisions.push({
                    timestamp: warning.timestamp,
                    action: 'pattern_interrupt',
                    reason: `Pattern interrupt: ${warning.issue}`,
                    confidence: 0.9
                });
            }
        }

        return decisions.sort((a, b) => a.timestamp - b.timestamp);
    }

    /**
     * Estimate duration from word count or timestamps
     */
    private estimateDuration(timestamps: WordTimestamp[], transcript: string): number {
        if (timestamps.length > 0) {
            const lastTimestamp = timestamps[timestamps.length - 1];
            return lastTimestamp.end;
        }

        // Estimate: ~150 words per minute
        const wordCount = transcript.split(/\s+/).length;
        return (wordCount / 150) * 60;
    }
}

// ============================================================================
// Utility Functions
// ============================================================================

export function applyRetentionRules(
    context: RetentionContext,
    rules: RetentionRule[] = BUILTIN_RULES
): EditDecision[] {
    const allDecisions: EditDecision[] = [];

    for (const rule of rules) {
        const decisions = rule.apply(context);
        allDecisions.push(...decisions);
    }

    // Sort by timestamp
    return allDecisions.sort((a, b) => a.timestamp - b.timestamp);
}

export function getDefaultRetentionRules(): RetentionRule[] {
    return [...BUILTIN_RULES];
}

/**
 * Create retention engine with LLM support
 */
export function createRetentionEngine(llmOptions?: LLMOptions): RetentionEngine {
    return new RetentionEngine(llmOptions);
}
