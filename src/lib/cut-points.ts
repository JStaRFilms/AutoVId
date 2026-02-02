/**
 * Intelligent Cut Points Generator (FR-005)
 * 
 * Generates cut points every 3-5 seconds and pattern interrupts every 45-60 seconds.
 * Exports cut schedule as JSON for video editing.
 */

import * as fs from 'fs';
import * as path from 'path';
import { loadConfig, getConfig } from './config';

// ============================================================================
// Type Definitions
// ============================================================================

export type CutPointType = 'cut' | 'punchin' | 'pattern_interrupt';

export interface CutPoint {
    timestamp: number;
    type: CutPointType;
    duration: number;
    reason: string;
    confidence: number;
}

export interface CutSchedule {
    version: string;
    generatedAt: string;
    videoDuration: number;
    cutPoints: CutPoint[];
    statistics: {
        totalCutPoints: number;
        cuts: number;
        punchins: number;
        patternInterrupts: number;
        averageCutInterval: number;
    };
}

export interface CutPointsOptions {
    minCutInterval?: number;  // Default: 3 seconds
    maxCutInterval?: number;  // Default: 5 seconds
    minPatternInterrupt?: number;  // Default: 45 seconds
    maxPatternInterrupt?: number;  // Default: 60 seconds
    punchinDuration?: number;  // Default: 2000ms
    patternInterruptDuration?: number;  // Default: 3000ms
    hookProtectedSeconds?: number;  // Default: 15 seconds
}

// ============================================================================
// Cut Points Generator
// ============================================================================

/**
 * Generate cut points for a video based on retention rules
 */
export function generateCutPoints(
    videoDuration: number,
    options: CutPointsOptions = {}
): CutPoint[] {
    const config = getConfig();

    // Merge options with defaults
    const opts: Required<CutPointsOptions> = {
        minCutInterval: options.minCutInterval ?? 3,
        maxCutInterval: options.maxCutInterval ?? 5,
        minPatternInterrupt: options.minPatternInterrupt ?? 45,
        maxPatternInterrupt: options.maxPatternInterrupt ?? 60,
        punchinDuration: options.punchinDuration ?? 2000,
        patternInterruptDuration: options.patternInterruptDuration ?? 3000,
        hookProtectedSeconds: options.hookProtectedSeconds ?? 15,
    };

    const cutPoints: CutPoint[] = [];
    let lastCutTime = 0;
    let cutIntervals: number[] = [];

    // Generate regular cut points (3-5 seconds) - after hook period
    let currentTime = opts.hookProtectedSeconds;

    while (currentTime < videoDuration - opts.minCutInterval) {
        // Randomize interval within 3-5 second range
        const interval = opts.minCutInterval + Math.random() * (opts.maxCutInterval - opts.minCutInterval);
        const nextCutTime = currentTime + interval;

        if (nextCutTime < videoDuration) {
            const cutPoint: CutPoint = {
                timestamp: Math.round(nextCutTime * 100) / 100,
                type: 'punchin',
                duration: opts.punchinDuration,
                reason: `Punch-in cut at ${nextCutTime.toFixed(1)}s (interval: ${interval.toFixed(1)}s)`,
                confidence: 0.85
            };

            cutPoints.push(cutPoint);
            cutIntervals.push(interval);
            lastCutTime = nextCutTime;
            currentTime = nextCutTime;
        }
    }

    // Generate pattern interrupts (45-60 seconds)
    let interruptTime = opts.minPatternInterrupt;

    while (interruptTime < videoDuration) {
        // Randomize within 45-60 second range for variety
        const randomInterrupt = opts.minPatternInterrupt + Math.random() * (opts.maxPatternInterrupt - opts.minPatternInterrupt);
        const nextInterruptTime = interruptTime + (randomInterrupt - opts.minPatternInterrupt);

        if (nextInterruptTime < videoDuration) {
            const interruptPoint: CutPoint = {
                timestamp: Math.round(nextInterruptTime * 100) / 100,
                type: 'pattern_interrupt',
                duration: opts.patternInterruptDuration,
                reason: `Pattern interrupt at ${nextInterruptTime.toFixed(1)}s - Prevent viewer fatigue`,
                confidence: 0.9
            };

            cutPoints.push(interruptPoint);
            interruptTime = nextInterruptTime;
        }
    }

    // Sort by timestamp
    return cutPoints.sort((a, b) => a.timestamp - b.timestamp);
}

/**
 * Generate cut points from transcript timestamps
 */
export function generateCutPointsFromTranscript(
    timestamps: Array<{ start: number; end: number; word: string }>,
    options: CutPointsOptions = {}
): CutPoint[] {
    const config = getConfig();

    if (timestamps.length === 0) {
        return [];
    }

    const videoDuration = timestamps[timestamps.length - 1].end;
    const rawCutPoints = generateCutPoints(videoDuration, options);

    // Snap cut points to nearest transcript timestamp
    return rawCutPoints.map(cutPoint => {
        const nearestTimestamp = timestamps.find(ts => ts.start >= cutPoint.timestamp);

        if (nearestTimestamp) {
            return {
                ...cutPoint,
                timestamp: nearestTimestamp.start,
                reason: `${cutPoint.reason} (snapped to "${nearestTimestamp.word}")`
            };
        }

        return cutPoint;
    });
}

// ============================================================================
// JSON Export
// ============================================================================

/**
 * Export cut schedule to JSON file
 */
export function exportCutSchedule(
    cutPoints: CutPoint[],
    videoDuration: number,
    outputPath: string
): CutSchedule {
    const schedule = createCutSchedule(cutPoints, videoDuration);

    // Ensure directory exists
    const dir = path.dirname(outputPath);
    if (!fs.existsSync(dir)) {
        fs.mkdirSync(dir, { recursive: true });
    }

    fs.writeFileSync(outputPath, JSON.stringify(schedule, null, 2));

    return schedule;
}

/**
 * Create a cut schedule object
 */
export function createCutSchedule(
    cutPoints: CutPoint[],
    videoDuration: number
): CutSchedule {
    const cuts = cutPoints.filter(cp => cp.type === 'cut');
    const punchins = cutPoints.filter(cp => cp.type === 'punchin');
    const patternInterrupts = cutPoints.filter(cp => cp.type === 'pattern_interrupt');

    // Calculate average cut interval
    let totalInterval = 0;
    let intervalCount = 0;
    for (let i = 1; i < cutPoints.length; i++) {
        if (cutPoints[i].type !== 'pattern_interrupt' && cutPoints[i - 1].type !== 'pattern_interrupt') {
            totalInterval += cutPoints[i].timestamp - cutPoints[i - 1].timestamp;
            intervalCount++;
        }
    }
    const averageCutInterval = intervalCount > 0 ? totalInterval / intervalCount : 0;

    return {
        version: '1.0.0',
        generatedAt: new Date().toISOString(),
        videoDuration,
        cutPoints,
        statistics: {
            totalCutPoints: cutPoints.length,
            cuts: cuts.length,
            punchins: punchins.length,
            patternInterrupts: patternInterrupts.length,
            averageCutInterval: Math.round(averageCutInterval * 100) / 100
        }
    };
}

// ============================================================================
// Utility Functions
// ============================================================================

/**
 * Get cut points within a time range
 */
export function getCutPointsInRange(
    cutPoints: CutPoint[],
    startTime: number,
    endTime: number
): CutPoint[] {
    return cutPoints.filter(cp => cp.timestamp >= startTime && cp.timestamp <= endTime);
}

/**
 * Get next cut point after a given time
 */
export function getNextCutPoint(
    cutPoints: CutPoint[],
    currentTime: number
): CutPoint | null {
    const futurePoints = cutPoints.filter(cp => cp.timestamp > currentTime);
    return futurePoints.length > 0 ? futurePoints[0] : null;
}

/**
 * Get cut point type counts
 */
export function getCutPointStats(cutPoints: CutPoint[]): Record<CutPointType, number> {
    return {
        cut: cutPoints.filter(cp => cp.type === 'cut').length,
        punchin: cutPoints.filter(cp => cp.type === 'punchin').length,
        pattern_interrupt: cutPoints.filter(cp => cp.type === 'pattern_interrupt').length
    };
}

// ============================================================================
// Main entry point for CLI
// ============================================================================

if (require.main === module) {
    const args = process.argv.slice(2);
    const duration = parseFloat(args[0]) || 300; // Default 5 minutes
    const outputPath = args[1] || 'cut-schedule.json';

    console.log(`Generating cut points for ${duration}s video...`);

    const cutPoints = generateCutPoints(duration);
    const schedule = exportCutSchedule(cutPoints, duration, outputPath);

    console.log(`\nCut Schedule Generated:`);
    console.log(`- Total cut points: ${schedule.statistics.totalCutPoints}`);
    console.log(`- Punch-ins: ${schedule.statistics.punchins}`);
    console.log(`- Pattern interrupts: ${schedule.statistics.patternInterrupts}`);
    console.log(`- Average cut interval: ${schedule.statistics.averageCutInterval}s`);
    console.log(`\nExported to: ${outputPath}`);
}
