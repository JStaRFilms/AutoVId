/**
 * B-Roll Code Component
 * 
 * Animated code snippet display for technical content
 * Features typing animation effect with cursor blink
 */

import { useCurrentFrame, useVideoConfig } from 'remotion';

interface BRollCodeProps {
    code: string;
    language?: string;
    duration?: number;
    theme?: 'dark' | 'light';
    showLineNumbers?: boolean;
}

export function BRollCode({
    code,
    language = 'typescript',
    duration = 5,
    theme = 'dark',
    showLineNumbers = true
}: BRollCodeProps) {
    const frame = useCurrentFrame();
    const { durationInFrames } = useVideoConfig();

    // Calculate typing progress (0 to 1)
    const progress = Math.min(frame / (durationInFrames * 0.8), 1);

    // Calculate visible characters based on progress
    const visibleChars = Math.floor(code.length * progress);
    const visibleCode = code.substring(0, visibleChars);

    // Cursor blink effect (blinks every 15 frames)
    const showCursor = Math.floor(frame / 15) % 2 === 0;

    // Split code into lines for line number support
    const lines = visibleCode.split('\n');

    const isDark = theme === 'dark';
    const bgColor = isDark ? 'bg-[#1e1e1e]' : 'bg-[#f8f8f8]';
    const textColor = isDark ? 'text-green-400' : 'text-[#2d2d2d]';
    const lineNumColor = isDark ? 'text-gray-600' : 'text-gray-400';
    const cursorColor = isDark ? 'bg-green-400' : 'bg-[#2d2d2d]';

    return (
        <div className={`w-full h-full ${bgColor} p-8 font-mono overflow-hidden`}>
            {/* Window header for VS Code look */}
            <div className="flex items-center gap-2 mb-4">
                <div className="w-3 h-3 rounded-full bg-red-500" />
                <div className="w-3 h-3 rounded-full bg-yellow-500" />
                <div className="w-3 h-3 rounded-full bg-green-500" />
                <span className={`ml-2 text-sm ${isDark ? 'text-gray-400' : 'text-gray-500'}`}>
                    {language}
                </span>
            </div>

            {/* Code content with line numbers */}
            <pre className={`text-lg leading-relaxed ${textColor}`}>
                <code>
                    {lines.map((line, index) => (
                        <div key={index} className="flex">
                            {showLineNumbers && (
                                <span className={`w-8 text-right mr-4 select-none ${lineNumColor}`}>
                                    {index + 1}
                                </span>
                            )}
                            <span>{line}</span>
                            {index === lines.length - 1 && showCursor && (
                                <span className={`${cursorColor} ml-1 animate-pulse`} />
                            )}
                        </div>
                    ))}
                </code>
            </pre>
        </div>
    );
}
