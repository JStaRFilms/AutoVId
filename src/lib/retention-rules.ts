/**
 * Retention Rules Engine
 * 
 * Implements YouTube retention psychology for video editing decisions
 */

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
}

export interface WordTimestamp {
    word: string;
    start: number;
    end: number;
    confidence: number;
}

export interface EditDecision {
    timestamp: number;
    action: 'cut' | 'broll' | 'punchin' | 'pattern_interrupt';
    reason: string;
    confidence: number;
}

// Built-in retention rules based on YouTube psychology
export const BUILTIN_RULES: RetentionRule[] = [
    {
        id: 'hook-rule',
        name: 'Hook Rule',
        description: 'Keep the first 15 seconds tight with no cuts',
        apply: (context) => {
            const decisions: EditDecision[] = [];
            if (context.currentPosition < 15) {
                decisions.push({
                    timestamp: 0,
                    action: 'cut',
                    reason: 'Hook: Keep opening tight',
                    confidence: 0.9,
                });
            }
            return decisions;
        },
    },
    {
        id: 'cut-interval-rule',
        name: 'Cut Interval Rule',
        description: 'Cut every 3-5 seconds to maintain engagement',
        apply: (context) => {
            const decisions: EditDecision[] = [];
            const interval = 4; // Average 4 seconds between cuts
            for (let pos = 15; pos < context.duration; pos += interval) {
                decisions.push({
                    timestamp: pos,
                    action: 'cut',
                    reason: 'Cut interval: Maintain pacing',
                    confidence: 0.7,
                });
            }
            return decisions;
        },
    },
    {
        id: 'pattern-interrupt-rule',
        name: 'Pattern Interrupt Rule',
        description: 'Insert B-roll or visual change every 45-60 seconds',
        apply: (context) => {
            const decisions: EditDecision[] = [];
            const interval = 50;
            for (let pos = 45; pos < context.duration; pos += interval) {
                decisions.push({
                    timestamp: pos,
                    action: 'pattern_interrupt',
                    reason: 'Pattern interrupt: Prevent viewer fatigue',
                    confidence: 0.8,
                });
            }
            return decisions;
        },
    },
    {
        id: 'loop-architecture-rule',
        name: 'Loop Architecture Rule',
        description: 'End sections with questions or teasers for next segment',
        apply: (context) => {
            const decisions: EditDecision[] = [];
            // Look for question marks or transitional phrases
            context.timestamps.forEach((ts, i) => {
                if (ts.word.includes('?') || ts.word.toLowerCase().includes('next')) {
                    decisions.push({
                        timestamp: ts.start,
                        action: 'broll',
                        reason: 'Loop architecture: Tease next segment',
                        confidence: 0.6,
                    });
                }
            });
            return decisions;
        },
    },
];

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
