/**
 * B-Roll Code Component
 * 
 * Animated code snippet display for technical content
 */

interface BRollCodeProps {
    code: string;
    language?: string;
    duration?: number;
}

export function BRollCode({ code, language = 'typescript', duration = 5 }: BRollCodeProps) {
    return (
        <div className="bg-gray-900 text-green-400 font-mono p-8 rounded-lg">
            <pre>
                <code>{code}</code>
            </pre>
        </div>
    );
}
