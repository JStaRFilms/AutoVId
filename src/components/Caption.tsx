/**
 * Caption Component
 * 
 * TikTok-style kinetic typography caption overlay
 * Displays text with word-by-word animation and emphasis word highlighting
 * Integration with retention engine for emphasis word detection
 */

import { useCurrentFrame, useVideoConfig } from 'remotion';

export interface CaptionProps {
    /**
     * The caption text to display
     */
    text: string;

    /**
     * Words to highlight with emphasis styling
     * Typically provided by the retention engine
     */
    emphasisWords?: string[];

    /**
     * Start time in seconds for when the caption should appear
     */
    startTime?: number;

    /**
     * Duration in seconds for how long the caption stays on screen
     */
    duration?: number;

    /**
     * Vertical position from the bottom (0-100)
     */
    positionFromBottom?: number;

    /**
     * Maximum width of the caption container (percentage)
     */
    maxWidth?: number;

    /**
     * Font size scale multiplier
     */
    fontSize?: number;

    /**
     * Whether to show the background overlay
     */
    showBackground?: boolean;

    /**
     * Custom background opacity (0-1)
     */
    backgroundOpacity?: number;

    /**
     * Theme: dark or light mode
     */
    theme?: 'dark' | 'light';

    /**
     * Word display delay in milliseconds
     * Lower = faster word-by-word display
     */
    wordDelay?: number;
}

export function Caption({
    text,
    emphasisWords = [],
    startTime = 0,
    duration = 3,
    positionFromBottom = 15,
    maxWidth = 80,
    fontSize = 1,
    showBackground = true,
    backgroundOpacity = 0.7,
    theme = 'dark',
    wordDelay = 50
}: CaptionProps) {
    const frame = useCurrentFrame();
    const { fps } = useVideoConfig();

    // Calculate animation progress
    const startFrame = startTime * fps;
    const durationFrames = duration * fps;
    const progress = Math.max(0, Math.min(1, (frame - startFrame) / durationFrames));

    // Calculate word reveal progress
    const words = text.split(/\s+/);
    const totalWordDelay = words.length * (wordDelay / 1000) * fps;
    const wordProgress = Math.max(0, Math.min(1, (frame - startFrame) / (durationFrames * 0.7)));

    // Calculate which words are visible
    const visibleWordsCount = Math.floor(words.length * wordProgress);

    // Check if a word is an emphasis word
    const isEmphasisWord = (word: string): boolean => {
        const cleanWord = word.toLowerCase().replace(/[^\w]/g, '');
        return emphasisWords.some(ew =>
            ew.toLowerCase().replace(/[^\w]/g, '') === cleanWord
        );
    };

    const isDark = theme === 'dark';
    const bgColor = isDark ? 'rgba(0, 0, 0, ' : 'rgba(255, 255, 255, ';
    const textColor = isDark ? 'text-white' : 'text-slate-900';
    const emphasisColor = '#fbbf24'; // Yellow-400
    const glowColor = 'rgba(251, 191, 36, 0.5)';

    return (
        <div
            className="absolute left-1/2 -translate-x-1/2 flex flex-wrap justify-center"
            style={{
                bottom: `${positionFromBottom}%`,
                maxWidth: `${maxWidth}%`,
                padding: showBackground ? '16px 24px' : '0',
                backgroundColor: showBackground ? `${bgColor}${backgroundOpacity})` : 'transparent',
                borderRadius: showBackground ? '12px' : '0',
                gap: '8px',
                opacity: progress,
                transform: progress > 0
                    ? 'translateX(-50%) scale(1)'
                    : 'translateX(-50%) scale(0.9)',
                transition: 'opacity 0.3s ease-out, transform 0.3s ease-out'
            }}
        >
            {words.map((word, index) => {
                const isVisible = index <= visibleWordsCount;
                const isEmphasized = isEmphasisWord(word);

                return (
                    <span
                        key={index}
                        className={`inline-block transition-all duration-200 ${textColor}`}
                        style={{
                            opacity: isVisible ? 1 : 0,
                            transform: isVisible
                                ? isEmphasized
                                    ? 'scale(1.15)'
                                    : 'scale(1)'
                                : 'scale(0.8)',
                            fontSize: `${fontSize}rem`,
                            fontWeight: isEmphasized ? 700 : 400,
                            color: isEmphasized ? emphasisColor : undefined,
                            textShadow: isEmphasized
                                ? `0 0 12px ${glowColor}, 0 0 24px ${glowColor}`
                                : 'none',
                            transitionProperty: 'opacity, transform',
                            transitionDuration: '0.2s ease-out',
                            transitionDelay: `${index * wordDelay}ms`
                        }}
                    >
                        {word}
                    </span>
                );
            })}
        </div>
    );
}

/**
 * Caption group for displaying multiple caption lines
 */
export interface CaptionGroupProps {
    captions: Array<{
        text: string;
        emphasisWords?: string[];
        startTime: number;
        duration?: number;
    }>;
    positionFromBottom?: number;
    theme?: 'dark' | 'light';
}

export function CaptionGroup({
    captions,
    positionFromBottom = 15,
    theme = 'dark'
}: CaptionGroupProps) {
    return (
        <div className="absolute left-0 right-0 flex justify-center pointer-events-none">
            {captions.map((caption, index) => (
                <Caption
                    key={index}
                    text={caption.text}
                    emphasisWords={caption.emphasisWords}
                    startTime={caption.startTime}
                    duration={caption.duration}
                    positionFromBottom={positionFromBottom - (index * 8)}
                    theme={theme}
                    showBackground={true}
                    backgroundOpacity={0.6}
                />
            ))}
        </div>
    );
}
