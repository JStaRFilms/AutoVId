/**
 * B-Roll Diagram Component
 * 
 * Animated diagram display for educational content
 */

interface BRollDiagramProps {
    type: 'flow' | 'hierarchy' | 'process' | 'cycle';
    data: Record<string, unknown>;
    duration?: number;
}

export function BRollDiagram({ type, data, duration = 5 }: BRollDiagramProps) {
    return (
        <div className="bg-white border-2 border-gray-200 p-8 rounded-lg">
            <pre>{JSON.stringify(data, null, 2)}</pre>
        </div>
    );
}
