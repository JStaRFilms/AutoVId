/**
 * B-Roll Diagram Component
 * 
 * Animated diagram display for educational content
 * Features step-by-step reveal animation for flow, hierarchy, process, and cycle types
 */

import { useCurrentFrame, useVideoConfig } from 'remotion';

interface DiagramStep {
    id: string;
    label: string;
    description?: string;
    icon?: string;
}

interface BRollDiagramProps {
    title: string;
    type: 'flow' | 'hierarchy' | 'process' | 'cycle';
    steps: DiagramStep[];
    duration?: number;
    theme?: 'dark' | 'light';
}

export function BRollDiagram({
    title,
    type,
    steps,
    duration = 5,
    theme = 'dark'
}: BRollDiagramProps) {
    const frame = useCurrentFrame();
    const { fps } = useVideoConfig();

    // Calculate reveal progress (one step every 0.8 seconds)
    const revealDelay = fps * 0.8;
    const progress = Math.max(0, (frame - revealDelay) / (steps.length * revealDelay));

    const isDark = theme === 'dark';
    const bgColor = isDark ? 'bg-slate-900' : 'bg-white';
    const textColor = isDark ? 'text-white' : 'text-slate-900';
    const cardBg = isDark ? 'bg-slate-800' : 'bg-slate-100';
    const accentColor = isDark ? 'bg-blue-500' : 'bg-blue-600';
    const connectorColor = isDark ? 'bg-slate-600' : 'bg-slate-300';

    // Render flow diagram (horizontal steps with connectors)
    if (type === 'flow') {
        return (
            <div className={`w-full h-full ${bgColor} p-8 flex flex-col`}>
                <h2 className={`text-2xl font-bold mb-8 ${textColor}`}>{title}</h2>
                <div className="flex-1 flex items-center justify-center">
                    <div className="flex items-center gap-4">
                        {steps.map((step, index) => {
                            const stepProgress = Math.max(0, Math.min(1, progress * steps.length - index));
                            const isVisible = stepProgress > 0;
                            const isComplete = stepProgress >= 1;

                            return (
                                <div key={step.id} className="flex items-center">
                                    {/* Step card */}
                                    <div
                                        className={`${cardBg} rounded-lg p-4 transition-all duration-500`}
                                        style={{
                                            opacity: isVisible ? 1 : 0,
                                            transform: isVisible ? 'translateY(0)' : 'translateY(20px)'
                                        }}
                                    >
                                        <div className={`w-12 h-12 ${accentColor} rounded-full flex items-center justify-center mb-2`}>
                                            <span className="text-white font-bold">{index + 1}</span>
                                        </div>
                                        <h3 className={`font-semibold ${textColor}`}>{step.label}</h3>
                                        {step.description && (
                                            <p className={`text-sm mt-1 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
                                                {step.description}
                                            </p>
                                        )}
                                    </div>

                                    {/* Connector arrow */}
                                    {index < steps.length - 1 && (
                                        <div
                                            className={`w-12 h-1 ${connectorColor} transition-all duration-500`}
                                            style={{
                                                transform: isComplete ? 'scaleX(1)' : 'scaleX(0)',
                                                transformOrigin: 'left'
                                            }}
                                        />
                                    )}
                                </div>
                            );
                        })}
                    </div>
                </div>
            </div>
        );
    }

    // Render hierarchy diagram (vertical tree structure)
    if (type === 'hierarchy') {
        return (
            <div className={`w-full h-full ${bgColor} p-8 flex flex-col`}>
                <h2 className={`text-2xl font-bold mb-8 ${textColor}`}>{title}</h2>
                <div className="flex-1 flex flex-col items-center justify-center gap-4">
                    {steps.map((step, index) => {
                        const stepProgress = Math.max(0, Math.min(1, progress * steps.length - index));
                        const isVisible = stepProgress > 0;

                        return (
                            <div key={step.id} className="flex flex-col items-center">
                                <div
                                    className={`${cardBg} rounded-lg p-4 transition-all duration-500`}
                                    style={{
                                        opacity: isVisible ? 1 : 0,
                                        transform: isVisible ? 'scale(1)' : 'scale(0.8)'
                                    }}
                                >
                                    <div className={`w-10 h-10 ${accentColor} rounded-full flex items-center justify-center mb-2`}>
                                        <span className="text-white font-bold">{index + 1}</span>
                                    </div>
                                    <h3 className={`font-semibold ${textColor}`}>{step.label}</h3>
                                    {step.description && (
                                        <p className={`text-sm mt-1 ${isDark ? 'text-gray-400' : 'text-gray-600'}`}>
                                            {step.description}
                                        </p>
                                    )}
                                </div>

                                {/* Vertical connector */}
                                {index < steps.length - 1 && (
                                    <div
                                        className={`w-0.5 h-8 ${connectorColor} transition-all duration-500`}
                                        style={{
                                            opacity: stepProgress > 0.5 ? 1 : 0
                                        }}
                                    />
                                )}
                            </div>
                        );
                    })}
                </div>
            </div>
        );
    }

    // Render process diagram (circular/process wheel)
    if (type === 'process') {
        const radius = 120;
        const centerX = 200;
        const centerY = 150;

        return (
            <div className={`w-full h-full ${bgColor} p-8 flex flex-col`}>
                <h2 className={`text-2xl font-bold mb-8 ${textColor}`}>{title}</h2>
                <div className="flex-1 flex items-center justify-center">
                    <div className="relative w-[400px] h-[300px]">
                        {/* Center circle */}
                        <div className={`absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-24 h-24 ${accentColor} rounded-full flex items-center justify-center z-10`}>
                            <span className="text-white font-bold text-center">{title}</span>
                        </div>

                        {/* Steps around the circle */}
                        {steps.map((step, index) => {
                            const angle = (index / steps.length) * 2 * Math.PI - Math.PI / 2;
                            const x = centerX + radius * Math.cos(angle);
                            const y = centerY + radius * Math.sin(angle);

                            const stepProgress = Math.max(0, Math.min(1, progress * steps.length - index));
                            const isVisible = stepProgress > 0;

                            return (
                                <div
                                    key={step.id}
                                    className="absolute transition-all duration-500"
                                    style={{
                                        left: `${x}px`,
                                        top: `${y}px`,
                                        opacity: isVisible ? 1 : 0,
                                        transform: isVisible
                                            ? 'translate(-50%, -50%) scale(1)'
                                            : 'translate(-50%, -50%) scale(0.5)'
                                    }}
                                >
                                    <div className={`${cardBg} rounded-lg p-3 text-center min-w-[100px]`}>
                                        <h4 className={`font-semibold text-sm ${textColor}`}>{step.label}</h4>
                                    </div>
                                </div>
                            );
                        })}
                    </div>
                </div>
            </div>
        );
    }

    // Render cycle diagram (circular arrows connecting steps)
    if (type === 'cycle') {
        return (
            <div className={`w-full h-full ${bgColor} p-8 flex flex-col`}>
                <h2 className={`text-2xl font-bold mb-8 ${textColor}`}>{title}</h2>
                <div className="flex-1 flex items-center justify-center">
                    <div className="flex items-center gap-8">
                        {steps.map((step, index) => {
                            const stepProgress = Math.max(0, Math.min(1, progress * steps.length - index));
                            const isVisible = stepProgress > 0;

                            return (
                                <div key={step.id} className="flex items-center">
                                    <div
                                        className={`${cardBg} rounded-full p-6 transition-all duration-500`}
                                        style={{
                                            opacity: isVisible ? 1 : 0,
                                            transform: isVisible ? 'scale(1)' : 'scale(0.5)'
                                        }}
                                    >
                                        <div className={`w-16 h-16 ${accentColor} rounded-full flex items-center justify-center`}>
                                            <span className="text-white font-bold text-xl">{index + 1}</span>
                                        </div>
                                        <h3 className={`mt-2 font-semibold text-center ${textColor}`}>{step.label}</h3>
                                    </div>

                                    {/* Circular arrow */}
                                    {index < steps.length - 1 && (
                                        <div className="flex items-center">
                                            <div
                                                className={`w-16 h-0.5 ${connectorColor} transition-all duration-500`}
                                                style={{
                                                    transform: stepProgress >= 1 ? 'scaleX(1)' : 'scaleX(0)'
                                                }}
                                            />
                                            <span className={`text-2xl ${connectorColor}`}>→</span>
                                        </div>
                                    )}
                                </div>
                            );
                        })}

                        {/* Back to start arrow */}
                        <div className="flex items-center">
                            <span className={`text-2xl ${connectorColor}`}>↺</span>
                        </div>
                    </div>
                </div>
            </div>
        );
    }

    return null;
}
