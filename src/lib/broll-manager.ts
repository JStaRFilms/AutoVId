/**
 * B-Roll Manager (FR-006)
 * 
 * Manages B-roll sourcing with priority: Screen Recordings > Remotion Renders > Pexels API
 * Matches B-roll to transcript topics and respects free tier limits.
 */

import * as fs from 'fs';
import * as path from 'path';
import { loadConfig, getConfig } from './config';

// ============================================================================
// Type Definitions
// ============================================================================

export type BrollSource = 'screen' | 'remotion' | 'pexels';

export interface BrollRequirement {
    timestamp: number;
    duration: number;
    topic: string;
    keywords?: string[];
}

export interface BrollMatch {
    source: BrollSource;
    path: string;
    url?: string;
    timestamp: number;
    duration: number;
    topic: string;
    confidence: number;
}

export interface BrollSearchResult {
    requirements: BrollRequirement[];
    matches: BrollMatch[];
    unmatched: BrollRequirement[];
    pexelsRequestsUsed: number;
}

export interface PexelsVideo {
    id: number;
    url: string;
    image: string;
    duration: number;
    video_files: Array<{
        id: number;
        quality: string;
        file_type: string;
        width: number;
        height: number;
        link: string;
    }>;
}

export interface PexelsSearchResponse {
    page: number;
    per_page: number;
    total_results: number;
    videos: PexelsVideo[];
}

// ============================================================================
// B-Roll Manager Class
// ============================================================================

export class BrollManager {
    private config: ReturnType<typeof getConfig>;
    private pexelsApiKey?: string;
    private pexelsRequestsThisMonth: number = 0;
    private readonly pexelsMonthlyLimit: number = 2000; // Free tier limit

    constructor(pexelsApiKey?: string) {
        this.config = getConfig();
        this.pexelsApiKey = pexelsApiKey || process.env.PEXELS_API_KEY;
    }

    /**
     * Find B-roll for a single requirement
     */
    async findBroll(requirement: BrollRequirement): Promise<BrollMatch[]> {
        const matches: BrollMatch[] = [];

        // Priority 1: Screen recordings
        const screenMatch = await this.findScreenRecording(requirement);
        if (screenMatch) {
            matches.push(screenMatch);
            return matches; // Prefer screen recordings
        }

        // Priority 2: Remotion pre-renders
        const remotionMatch = await this.findRemotionRender(requirement);
        if (remotionMatch) {
            matches.push(remotionMatch);
            return matches;
        }

        // Priority 3: Pexels stock footage (if under limit)
        if (this.pexelsApiKey && this.pexelsRequestsThisMonth < this.pexelsMonthlyLimit) {
            const pexelsMatch = await this.searchPexels(requirement);
            if (pexelsMatch) {
                matches.push(pexelsMatch);
                this.pexelsRequestsThisMonth++;
            }
        }

        return matches;
    }

    /**
     * Process multiple B-roll requirements
     */
    async processRequirements(requirements: BrollRequirement[]): Promise<BrollSearchResult> {
        const matches: BrollMatch[] = [];
        const unmatched: BrollRequirement[] = [];

        for (const requirement of requirements) {
            const foundMatches = await this.findBroll(requirement);
            if (foundMatches.length > 0) {
                matches.push(...foundMatches);
            } else {
                unmatched.push(requirement);
            }
        }

        return {
            requirements,
            matches,
            unmatched,
            pexelsRequestsUsed: this.pexelsRequestsThisMonth
        };
    }

    /**
     * Priority 1: Search screen recordings folder
     */
    private async findScreenRecording(requirement: BrollRequirement): Promise<BrollMatch | null> {
        const screenDir = 'assets/screen-recordings';

        if (!fs.existsSync(screenDir)) {
            return null;
        }

        // Search for matching files by filename or metadata
        const files = this.scanDirectory(screenDir);
        const searchTerms = [requirement.topic, ...(requirement.keywords || [])].map(t => t.toLowerCase());

        // Find best matching file
        let bestMatch: { file: string; score: number } | null = null;

        for (const file of files) {
            const fileName = path.basename(file).toLowerCase();
            const score = this.calculateMatchScore(fileName, searchTerms);

            if (score > 0 && (!bestMatch || score > bestMatch.score)) {
                bestMatch = { file, score };
            }
        }

        if (bestMatch) {
            return {
                source: 'screen',
                path: bestMatch.file,
                timestamp: requirement.timestamp,
                duration: requirement.duration,
                topic: requirement.topic,
                confidence: bestMatch.score
            };
        }

        return null;
    }

    /**
     * Priority 2: Search Remotion renders folder
     */
    private async findRemotionRender(requirement: BrollRequirement): Promise<BrollMatch | null> {
        const remotionDir = 'assets/remotion-renders';

        if (!fs.existsSync(remotionDir)) {
            return null;
        }

        const files = this.scanDirectory(remotionDir);
        const searchTerms = [requirement.topic, ...(requirement.keywords || [])].map(t => t.toLowerCase());

        let bestMatch: { file: string; score: number } | null = null;

        for (const file of files) {
            const fileName = path.basename(file).toLowerCase();
            const score = this.calculateMatchScore(fileName, searchTerms);

            if (score > 0 && (!bestMatch || score > bestMatch.score)) {
                bestMatch = { file, score };
            }
        }

        if (bestMatch) {
            return {
                source: 'remotion',
                path: bestMatch.file,
                timestamp: requirement.timestamp,
                duration: requirement.duration,
                topic: requirement.topic,
                confidence: bestMatch.score
            };
        }

        return null;
    }

    /**
     * Priority 3: Search Pexels API (free tier: 2000 requests/month)
     */
    private async searchPexels(requirement: BrollRequirement): Promise<BrollMatch | null> {
        if (!this.pexelsApiKey) {
            return null;
        }

        // Check if we're under the monthly limit
        if (this.pexelsRequestsThisMonth >= this.pexelsMonthlyLimit) {
            console.warn('Pexels monthly limit reached (2000 requests)');
            return null;
        }

        try {
            const searchQuery = this.buildSearchQuery(requirement);
            const response = await fetch(
                `https://api.pexels.com/videos/search?query=${encodeURIComponent(searchQuery)}&per_page=5`,
                {
                    headers: {
                        Authorization: this.pexelsApiKey
                    }
                }
            );

            if (!response.ok) {
                console.error('Pexels API error:', response.statusText);
                return null;
            }

            const data: PexelsSearchResponse = await response.json();

            if (data.videos && data.videos.length > 0) {
                // Find best matching video by duration
                const bestVideo = data.videos.reduce((best, video) => {
                    const durationDiff = Math.abs(video.duration - requirement.duration);
                    const bestDiff = Math.abs(best.duration - requirement.duration);
                    return durationDiff < bestDiff ? video : best;
                });

                const videoFile = bestVideo.video_files.find(f => f.quality === 'hd') || bestVideo.video_files[0];

                return {
                    source: 'pexels',
                    path: bestVideo.image, // Thumbnail
                    url: videoFile?.link,
                    timestamp: requirement.timestamp,
                    duration: requirement.duration,
                    topic: requirement.topic,
                    confidence: 0.7
                };
            }
        } catch (error) {
            console.error('Pexels search error:', error);
        }

        return null;
    }

    // ============================================================================
    // Utility Methods
    // ============================================================================

    /**
     * Scan directory for video files
     */
    private scanDirectory(dir: string): string[] {
        const files: string[] = [];
        const extensions = ['.mp4', '.mov', '.avi', '.webm', '.mkv'];

        const scan = (directory: string) => {
            if (!fs.existsSync(directory)) return;

            const entries = fs.readdirSync(directory, { withFileTypes: true });

            for (const entry of entries) {
                const fullPath = path.join(directory, entry.name);

                if (entry.isDirectory()) {
                    scan(fullPath);
                } else if (extensions.includes(path.extname(entry.name).toLowerCase())) {
                    files.push(fullPath);
                }
            }
        };

        scan(dir);
        return files;
    }

    /**
     * Calculate match score between filename and search terms
     */
    private calculateMatchScore(fileName: string, searchTerms: string[]): number {
        let score = 0;
        const normalizedFileName = fileName.toLowerCase();
        const extension = path.extname(fileName);
        const baseName = path.basename(fileName, extension).toLowerCase();

        for (const term of searchTerms) {
            if (baseName.includes(term)) {
                score += 1;
                // Exact match bonus
                if (baseName === term) {
                    score += 2;
                }
            }
            // Check for partial matches
            const termParts = term.split(/[\s-_]+/);
            for (const part of termParts) {
                if (part.length > 2 && baseName.includes(part)) {
                    score += 0.5;
                }
            }
        }

        return score;
    }

    /**
     * Build search query for Pexels
     */
    private buildSearchQuery(requirement: BrollRequirement): string {
        const keywords = [
            requirement.topic,
            ...(requirement.keywords || [])
        ].slice(0, 3); // Limit to 3 terms

        return keywords.join(' ');
    }

    /**
     * Get Pexels usage stats
     */
    getPexelsUsage(): { used: number; limit: number; remaining: number } {
        return {
            used: this.pexelsRequestsThisMonth,
            limit: this.pexelsMonthlyLimit,
            remaining: this.pexelsMonthlyLimit - this.pexelsRequestsThisMonth
        };
    }

    /**
     * Reset Pexels usage counter (call at start of new month)
     */
    resetPexelsUsage(): void {
        this.pexelsRequestsThisMonth = 0;
    }
}

// ============================================================================
// Standalone Functions
// ============================================================================

/**
 * Create B-roll requirements from transcript analysis
 */
export function createBrollRequirementsFromTranscript(
    timestamps: Array<{ start: number; end: number; word: string }>,
    topics: string[],
    defaultDuration: number = 5
): BrollRequirement[] {
    const requirements: BrollRequirement[] = [];

    // Create requirements at topic transition points
    for (const topic of topics) {
        // Find a good insertion point for this topic
        const suitablePoint = timestamps.find(ts => {
            const word = ts.word.toLowerCase();
            return word.includes(topic.toLowerCase()) ||
                topic.toLowerCase().includes(word);
        });

        if (suitablePoint) {
            requirements.push({
                timestamp: suitablePoint.start,
                duration: defaultDuration,
                topic,
                keywords: topic.split(/[\s-_]+/)
            });
        }
    }

    return requirements;
}

/**
 * Export B-roll matches to JSON
 */
export function exportBrollMatches(
    result: BrollSearchResult,
    outputPath: string
): void {
    const output = {
        ...result,
        exportedAt: new Date().toISOString(),
        pexelsUsage: {
            used: result.pexelsRequestsUsed,
            limit: 2000,
            remaining: 2000 - result.pexelsRequestsUsed
        }
    };

    const dir = path.dirname(outputPath);
    if (!fs.existsSync(dir)) {
        fs.mkdirSync(dir, { recursive: true });
    }

    fs.writeFileSync(outputPath, JSON.stringify(output, null, 2));
}

// ============================================================================
// Main entry point for CLI
// ============================================================================

if (require.main === module) {
    const args = process.argv.slice(2);
    const topic = args[0] || 'technology';
    const duration = parseInt(args[1]) || 5;

    console.log(`Searching for B-roll: "${topic}" (${duration}s)...`);

    const manager = new BrollManager(process.env.PEXELS_API_KEY);

    const requirement: BrollRequirement = {
        timestamp: 0,
        duration,
        topic,
        keywords: topic.split(/[\s-_]+/)
    };

    manager.processRequirements([requirement]).then(result => {
        console.log(`\nSearch Results:`);
        console.log(`- Matches found: ${result.matches.length}`);
        console.log(`- Unmatched: ${result.unmatched.length}`);
        console.log(`- Pexels requests used: ${result.pexelsRequestsUsed}`);

        if (result.matches.length > 0) {
            console.log('\nMatches:');
            for (const match of result.matches) {
                console.log(`  - [${match.source}] ${match.topic} (${match.duration}s) - ${match.path}`);
            }
        }
    }).catch(console.error);
}
