"use client";

import { useState, useCallback, ReactNode } from "react";
import { Maximize2, Minimize2 } from "lucide-react";
import { ReferenceArea } from "recharts";

interface ZoomableChartProps {
    children: (props: {
        zoomedData: any[];
        referenceAreaLeft: string | null;
        referenceAreaRight: string | null;
        onMouseDown: (e: any) => void;
        onMouseMove: (e: any) => void;
        onMouseUp: () => void;
        onDoubleClick: () => void;
        ReferenceAreaComponent: ReactNode;
    }) => ReactNode;
    data: any[];
    dataKey: string;
    title: string;
    legend?: ReactNode;
    fullscreenChart: (zoomedData: any[]) => ReactNode;
}

export default function ZoomableChart({
    children,
    data,
    dataKey,
    title,
    legend,
    fullscreenChart,
}: ZoomableChartProps) {
    const [isFullscreen, setIsFullscreen] = useState(false);
    const [refAreaLeft, setRefAreaLeft] = useState<string | null>(null);
    const [refAreaRight, setRefAreaRight] = useState<string | null>(null);
    const [left, setLeft] = useState<string | null>(null);
    const [right, setRight] = useState<string | null>(null);
    const [isSelecting, setIsSelecting] = useState(false);

    // Filter data based on zoom state
    const getZoomedData = useCallback(() => {
        if (!left || !right || !data) return data;

        const leftIndex = data.findIndex((d) => d[dataKey] === left);
        const rightIndex = data.findIndex((d) => d[dataKey] === right);

        if (leftIndex === -1 || rightIndex === -1) return data;

        const startIndex = Math.min(leftIndex, rightIndex);
        const endIndex = Math.max(leftIndex, rightIndex);

        return data.slice(startIndex, endIndex + 1);
    }, [data, dataKey, left, right]);

    const zoomedData = getZoomedData();

    const onMouseDown = useCallback((e: any) => {
        if (e && e.activeLabel) {
            setRefAreaLeft(e.activeLabel);
            setRefAreaRight(e.activeLabel);
            setIsSelecting(true);
        }
    }, []);

    const onMouseMove = useCallback((e: any) => {
        if (isSelecting && e && e.activeLabel) {
            setRefAreaRight(e.activeLabel);
        }
    }, [isSelecting]);

    const onMouseUp = useCallback(() => {
        if (refAreaLeft && refAreaRight && refAreaLeft !== refAreaRight) {
            // Find indices to determine order
            const leftIndex = data.findIndex((d) => d[dataKey] === refAreaLeft);
            const rightIndex = data.findIndex((d) => d[dataKey] === refAreaRight);

            if (leftIndex !== -1 && rightIndex !== -1) {
                const [newLeft, newRight] = leftIndex <= rightIndex
                    ? [refAreaLeft, refAreaRight]
                    : [refAreaRight, refAreaLeft];

                setLeft(newLeft);
                setRight(newRight);
            }
        }

        setRefAreaLeft(null);
        setRefAreaRight(null);
        setIsSelecting(false);
    }, [refAreaLeft, refAreaRight, data, dataKey]);

    const onDoubleClick = useCallback(() => {
        setLeft(null);
        setRight(null);
        setRefAreaLeft(null);
        setRefAreaRight(null);
    }, []);

    const ReferenceAreaComponent = refAreaLeft && refAreaRight ? (
        <ReferenceArea
            x1={refAreaLeft}
            x2={refAreaRight}
            strokeOpacity={0.3}
            fill="rgba(78, 205, 196, 0.3)"
            fillOpacity={0.3}
        />
    ) : null;

    const isZoomed = left !== null && right !== null;

    return (
        <>
            {/* Fullscreen Modal */}
            {isFullscreen && (
                <div
                    className="fixed inset-0 z-50 bg-black/95 backdrop-blur-md flex flex-col"
                    onClick={(e) => {
                        if (e.target === e.currentTarget) setIsFullscreen(false);
                    }}
                >
                    {/* Fullscreen Header */}
                    <div className="flex items-center justify-between p-4 border-b border-white/10">
                        <div className="flex items-center gap-3">
                            <h3 className="text-lg font-semibold text-white">{title}</h3>
                            {legend}
                            {isZoomed && (
                                <span className="text-xs text-cyan-400 ml-4">
                                    Zoomed • Double-click to reset
                                </span>
                            )}
                        </div>
                        <button
                            onClick={() => setIsFullscreen(false)}
                            className="p-2 rounded-lg bg-white/5 border border-white/10 hover:bg-white/10 hover:border-white/20 transition-all"
                            title="Exit Fullscreen"
                        >
                            <Minimize2 className="w-5 h-5 text-slate-300" />
                        </button>
                    </div>

                    {/* Fullscreen Chart */}
                    <div
                        className="flex-1 p-4 relative"
                        onDoubleClick={onDoubleClick}
                    >
                        <div className="absolute inset-0 flex items-center justify-center pointer-events-none z-0">
                            <span className="text-[120px] font-bold text-white/[0.06] tracking-wider">
                                AlphaNatt
                            </span>
                        </div>
                        <div className="relative z-10 w-full h-full">
                            {fullscreenChart(zoomedData)}
                        </div>
                    </div>
                </div>
            )}

            {/* Normal View - renders children with zoom props */}
            <div className="relative">
                {/* Fullscreen Button & Zoom Indicator */}
                <div className="absolute top-0 right-0 z-20 flex items-center gap-2">
                    {isZoomed && (
                        <span className="text-[10px] text-cyan-400">
                            Zoomed • Double-click to reset
                        </span>
                    )}
                    <button
                        onClick={() => setIsFullscreen(true)}
                        className="p-1.5 rounded-lg bg-white/5 border border-white/10 hover:bg-white/10 hover:border-purple-500/30 transition-all"
                        title="View Fullscreen"
                    >
                        <Maximize2 className="w-3.5 h-3.5 text-slate-400 hover:text-purple-400" />
                    </button>
                </div>

                {/* Chart with zoom handlers */}
                <div onDoubleClick={onDoubleClick}>
                    {children({
                        zoomedData,
                        referenceAreaLeft: refAreaLeft,
                        referenceAreaRight: refAreaRight,
                        onMouseDown,
                        onMouseMove,
                        onMouseUp,
                        onDoubleClick,
                        ReferenceAreaComponent,
                    })}
                </div>
            </div>
        </>
    );
}
