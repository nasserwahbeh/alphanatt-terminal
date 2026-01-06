"use client";

import { useEffect, useState, useMemo } from "react";
import { motion } from "framer-motion";
import { Coins, ArrowLeft, RefreshCw, TrendingDown, TrendingUp, Minus, Maximize2, Minimize2 } from "lucide-react";
import Link from "next/link";
import ChartGate from "@/components/ChartGate";
import { API_BASE_URL } from "@/config/api";
import {
    ComposedChart,
    Line,
    Area,
    XAxis,
    YAxis,
    Tooltip,
    ResponsiveContainer,
    ReferenceLine,
    ReferenceArea,
} from "recharts";

interface DCASignal {
    zscore: number;
    label: string;
    signal_type: string;
    color: string;
}

interface DCAData {
    current_price: number;
    confirmed_date: string;
    signal: DCASignal;
    zscore_history: Array<{ date: string; zscore: number; price: number }>;
    last_updated: string;
}

export default function DCAPage() {
    const [data, setData] = useState<DCAData | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);

    // Fullscreen and zoom state
    const [isFullscreen, setIsFullscreen] = useState(false);
    const [refAreaLeft, setRefAreaLeft] = useState<string | null>(null);
    const [refAreaRight, setRefAreaRight] = useState<string | null>(null);
    const [zoomLeft, setZoomLeft] = useState<string | null>(null);
    const [zoomRight, setZoomRight] = useState<string | null>(null);

    const fetchData = async () => {
        setLoading(true);
        try {
            const res = await fetch(`${API_BASE_URL}/api/dca/data`);
            if (!res.ok) throw new Error(`HTTP ${res.status}: ${res.statusText}`);
            const json = await res.json();
            setData(json);
            setError(null);
        } catch (err) {
            setError(err instanceof Error ? err.message : "Unknown error");
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        fetchData();
    }, []);

    const getSignalIcon = (signal_type: string) => {
        switch (signal_type) {
            case "BUY":
                return <TrendingDown className="w-5 h-5" />;
            case "SELL":
                return <TrendingUp className="w-5 h-5" />;
            default:
                return <Minus className="w-5 h-5" />;
        }
    };

    // Get the latest Z-score from the history to ensure consistency
    const currentZScore = data?.zscore_history?.length
        ? data.zscore_history[data.zscore_history.length - 1].zscore
        : data?.signal.zscore || 0;

    // Filter out flat data at start (where zscore is 0 or near 0 for extended periods)
    const filteredHistory = useMemo(() => {
        if (!data?.zscore_history) return [];
        // Find first index where zscore is non-zero (not flat)
        const firstNonFlatIdx = data.zscore_history.findIndex((d, i) => {
            if (Math.abs(d.zscore) > 0.1) return true;
            // Check if next 5 values are also flat
            const nextFive = data.zscore_history.slice(i, i + 5);
            return nextFive.some(x => Math.abs(x.zscore) > 0.1);
        });
        return firstNonFlatIdx > 0 ? data.zscore_history.slice(firstNonFlatIdx) : data.zscore_history;
    }, [data?.zscore_history]);

    // Zoomed data based on selection
    const zoomedData = useMemo(() => {
        if (!zoomLeft || !zoomRight || !filteredHistory.length) return filteredHistory;
        const leftIdx = filteredHistory.findIndex(d => d.date === zoomLeft);
        const rightIdx = filteredHistory.findIndex(d => d.date === zoomRight);
        if (leftIdx === -1 || rightIdx === -1) return filteredHistory;
        const start = Math.min(leftIdx, rightIdx);
        const end = Math.max(leftIdx, rightIdx);
        return filteredHistory.slice(start, end + 1);
    }, [filteredHistory, zoomLeft, zoomRight]);

    // Zoom handlers
    const handleMouseDown = (e: any) => {
        if (e && e.activeLabel) {
            setRefAreaLeft(e.activeLabel);
            setRefAreaRight(e.activeLabel);
        }
    };

    const handleMouseMove = (e: any) => {
        if (refAreaLeft && e && e.activeLabel) {
            setRefAreaRight(e.activeLabel);
        }
    };

    const handleMouseUp = () => {
        if (refAreaLeft && refAreaRight && refAreaLeft !== refAreaRight) {
            const leftIdx = filteredHistory.findIndex(d => d.date === refAreaLeft);
            const rightIdx = filteredHistory.findIndex(d => d.date === refAreaRight);
            if (leftIdx !== -1 && rightIdx !== -1) {
                const [newLeft, newRight] = leftIdx <= rightIdx
                    ? [refAreaLeft, refAreaRight]
                    : [refAreaRight, refAreaLeft];
                setZoomLeft(newLeft);
                setZoomRight(newRight);
            }
        }
        setRefAreaLeft(null);
        setRefAreaRight(null);
    };

    const handleZoomReset = () => {
        setZoomLeft(null);
        setZoomRight(null);
    };

    const isZoomed = zoomLeft !== null && zoomRight !== null;

    const CustomTooltip = ({ active, payload, label }: any) => {
        if (active && payload && payload.length) {
            const point = payload[0]?.payload;
            const z = point?.zscore || 0;
            const color = z <= -1.5 ? "#22d3ee" : z >= 1.5 ? "#f97316" : "#64748b";
            return (
                <div className="bg-black/95 border border-white/10 rounded-lg p-3 backdrop-blur-sm">
                    <p className="text-xs text-white mb-1">{label}</p>
                    <p className="text-sm font-semibold" style={{ color }}>
                        Z-Score: {z.toFixed(2)}
                    </p>
                    <p className="text-sm text-white">
                        Price: ${point?.price?.toLocaleString()}
                    </p>
                </div>
            );
        }
        return null;
    };

    return (
        <div className="min-h-screen px-4 py-6 md:px-8 lg:px-12">
            <div className="max-w-7xl mx-auto">
                {/* Header */}
                {/* Header */}
                <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.4 }}
                    className="mb-4"
                >
                    <div className="flex items-center justify-between">
                        <Link
                            href="/"
                            className="inline-flex items-center gap-2 text-white hover:text-[#95d5b2] transition-colors text-sm"
                        >
                            <ArrowLeft className="w-3 h-3" />
                            <span>Back</span>
                        </Link>
                        <div className="flex items-center gap-3">
                            <div className="live-indicator text-xs px-3 py-1.5">
                                <div className="live-dot w-2 h-2" />
                                <span>Live</span>
                            </div>
                            <button
                                onClick={fetchData}
                                disabled={loading}
                                className="p-2 rounded-lg bg-white/5 border border-white/10 hover:bg-white/10 transition-all"
                            >
                                <RefreshCw className={`w-4 h-4 text-white ${loading ? "animate-spin" : ""}`} />
                            </button>
                        </div>
                    </div>
                </motion.div>

                {/* Loading/Error */}
                {loading && !data && (
                    <div className="glass-card p-12 text-center">
                        <div className="animate-pulse text-2xl mb-2">📊</div>
                        <p className="text-white text-sm">Loading DCA data...</p>
                    </div>
                )}

                {error && (
                    <div className="glass-card p-4 border-red-500/30 mb-4 text-sm">
                        <p className="text-red-400">Error: {error}</p>
                    </div>
                )}

                {/* Main Content - Wrapped in ChartGate */}
                {data && (
                    <ChartGate accessLevel="premium" chartName="DCA Engine">
                        <motion.div
                            initial={{ opacity: 0, y: 10 }}
                            animate={{ opacity: 1, y: 0 }}
                            transition={{ duration: 0.4, delay: 0.1 }}
                            className="space-y-3"
                        >
                            {/* Top Row: Signal Card + Price */}
                            <div className="grid grid-cols-12 gap-3">
                                {/* Signal Card - Large */}
                                <div
                                    className="col-span-5 glass-card p-4 flex items-center gap-4"
                                    style={{
                                        borderColor: data.signal.color,
                                        boxShadow: `0 0 30px ${data.signal.color}20`
                                    }}
                                >
                                    <div
                                        className="w-14 h-14 rounded-xl flex items-center justify-center"
                                        style={{ backgroundColor: `${data.signal.color}20` }}
                                    >
                                        <span style={{ color: data.signal.color }}>
                                            {getSignalIcon(data.signal.signal_type)}
                                        </span>
                                    </div>
                                    <div>
                                        <div className="text-[10px] uppercase tracking-wider text-white mb-0.5">
                                            Signal
                                        </div>
                                        <div className="text-xl font-bold" style={{ color: data.signal.color }}>
                                            {data.signal.label}
                                        </div>
                                        <div className="text-xs text-white">
                                            {data.signal.signal_type === "BUY" ? "Accumulate BTC" :
                                                data.signal.signal_type === "SELL" ? "Consider reducing" : "Hold position"}
                                        </div>
                                    </div>
                                </div>

                                {/* Z-Score - Using latest from history */}
                                <div
                                    className="col-span-3 glass-card p-4 text-center"
                                    style={{
                                        borderColor: data.signal.color,
                                    }}
                                >
                                    <div className="text-[10px] uppercase tracking-wider text-white/60 mb-1">Composite Z-Score</div>
                                    <div className="text-3xl font-bold" style={{ color: data.signal.color }}>
                                        {currentZScore.toFixed(2)}
                                    </div>
                                    <div className="text-[10px] text-white mt-0.5">
                                        Confirmed {data.confirmed_date}
                                    </div>
                                </div>

                                {/* BTC Price */}
                                <div className="col-span-4 glass-card p-4 text-center">
                                    <div className="text-[10px] uppercase tracking-wider text-white mb-1">BTC Price</div>
                                    <div className="text-2xl font-bold text-white">
                                        ${data.current_price.toLocaleString()}
                                    </div>
                                    <div className="text-[10px] text-white mt-0.5">Confirmed Close</div>
                                </div>
                            </div>

                            {/* Fullscreen Modal */}
                            {isFullscreen && (
                                <div
                                    className="fixed inset-0 z-50 bg-black/95 backdrop-blur-md flex flex-col"
                                    onClick={(e) => {
                                        if (e.target === e.currentTarget) setIsFullscreen(false);
                                    }}
                                >
                                    <div className="flex items-center justify-between p-4 border-b border-white/10">
                                        <div className="flex items-center gap-3">
                                            <h3 className="text-lg font-semibold text-white">Z-Score History</h3>
                                            <div className="flex items-center gap-3 text-[10px]">
                                                <div className="flex items-center gap-1">
                                                    <div className="w-2 h-2 rounded-full bg-cyan-400" />
                                                    <span className="text-white">Undervalued</span>
                                                </div>
                                                <div className="flex items-center gap-1">
                                                    <div className="w-2 h-2 rounded-full bg-orange-400" />
                                                    <span className="text-white">Overvalued</span>
                                                </div>
                                                <div className="flex items-center gap-1">
                                                    <div className="w-6 h-0.5 bg-[#52b788]/40" />
                                                    <span className="text-white">BTC Price</span>
                                                </div>
                                            </div>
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
                                    <div
                                        className="flex-1 p-4 relative"
                                        onDoubleClick={handleZoomReset}
                                    >
                                        <div className="absolute inset-0 flex items-center justify-center pointer-events-none z-0">
                                            <span className="text-[120px] font-bold text-white/[0.06] tracking-wider">
                                                AlphaNatt
                                            </span>
                                        </div>
                                        <div className="relative z-10 w-full h-full">
                                            <ResponsiveContainer width="100%" height="100%">
                                                <ComposedChart
                                                    data={zoomedData}
                                                    onMouseDown={handleMouseDown}
                                                    onMouseMove={handleMouseMove}
                                                    onMouseUp={handleMouseUp}
                                                >
                                                    <defs>
                                                        <linearGradient id="zscoreGradientUpFS" x1="0" y1="0" x2="0" y2="1">
                                                            <stop offset="5%" stopColor="#f97316" stopOpacity={0.3} />
                                                            <stop offset="95%" stopColor="#f97316" stopOpacity={0} />
                                                        </linearGradient>
                                                        <linearGradient id="zscoreGradientDownFS" x1="0" y1="1" x2="0" y2="0">
                                                            <stop offset="5%" stopColor="#22d3ee" stopOpacity={0.3} />
                                                            <stop offset="95%" stopColor="#22d3ee" stopOpacity={0} />
                                                        </linearGradient>
                                                    </defs>
                                                    <XAxis
                                                        dataKey="date"
                                                        stroke="#475569"
                                                        fontSize={11}
                                                        tickFormatter={(value) => value.slice(5, 10)}
                                                        interval="preserveStartEnd"
                                                    />
                                                    <YAxis
                                                        yAxisId="left"
                                                        stroke="#475569"
                                                        fontSize={11}
                                                        domain={[-3, 3]}
                                                        ticks={[-3, -1.5, 0, 1.5, 3]}
                                                    />
                                                    <YAxis
                                                        yAxisId="right"
                                                        orientation="right"
                                                        stroke="#78716c"
                                                        fontSize={10}
                                                        tickFormatter={(value) => `$${(value / 1000).toFixed(0)}k`}
                                                        domain={["dataMin", "dataMax"]}
                                                        axisLine={false}
                                                        tickLine={false}
                                                        width={50}
                                                    />
                                                    <Tooltip content={<CustomTooltip />} />
                                                    <ReferenceLine yAxisId="left" y={1.5} stroke="#f97316" strokeDasharray="3 3" strokeOpacity={0.5} />
                                                    <ReferenceLine yAxisId="left" y={0} stroke="#475569" strokeDasharray="3 3" />
                                                    <ReferenceLine yAxisId="left" y={-1.5} stroke="#22d3ee" strokeDasharray="3 3" strokeOpacity={0.5} />
                                                    <Line
                                                        yAxisId="right"
                                                        type="monotone"
                                                        dataKey="price"
                                                        stroke="#52b788"
                                                        strokeWidth={1.5}
                                                        strokeOpacity={0.4}
                                                        dot={false}
                                                    />
                                                    <Area
                                                        yAxisId="left"
                                                        type="monotone"
                                                        dataKey="zscore"
                                                        stroke="none"
                                                        fill="url(#zscoreGradientDownFS)"
                                                    />
                                                    <Line
                                                        yAxisId="left"
                                                        type="monotone"
                                                        dataKey="zscore"
                                                        stroke="#ffffff"
                                                        strokeWidth={2}
                                                        dot={false}
                                                    />
                                                    {refAreaLeft && refAreaRight && (
                                                        <ReferenceArea
                                                            x1={refAreaLeft}
                                                            x2={refAreaRight}
                                                            strokeOpacity={0.3}
                                                            fill="rgba(78, 205, 196, 0.3)"
                                                            fillOpacity={0.3}
                                                        />
                                                    )}
                                                </ComposedChart>
                                            </ResponsiveContainer>
                                        </div>
                                    </div>
                                </div>
                            )}

                            {/* Z-Score Chart */}
                            <div className="glass-card p-4 relative overflow-hidden">
                                <div className="absolute inset-0 flex items-center justify-center pointer-events-none z-0">
                                    <span className="text-[60px] font-bold text-white/[0.06] tracking-wider">
                                        AlphaNatt
                                    </span>
                                </div>

                                <div className="flex items-center justify-between mb-2">
                                    <h3 className="text-sm font-semibold text-white">Z-Score History</h3>
                                    <div className="flex items-center gap-3 text-[10px]">
                                        <div className="flex items-center gap-1">
                                            <div className="w-2 h-2 rounded-full bg-cyan-400" />
                                            <span className="text-white">Undervalued (&lt;-1.5)</span>
                                        </div>
                                        <div className="flex items-center gap-1">
                                            <div className="w-2 h-2 rounded-full bg-orange-400" />
                                            <span className="text-white">Overvalued (&gt;1.5)</span>
                                        </div>
                                        <div className="flex items-center gap-1">
                                            <div className="w-6 h-0.5 bg-[#52b788]/40" />
                                            <span className="text-white">BTC Price</span>
                                        </div>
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
                                </div>

                                <div className="h-[280px] relative z-10" onDoubleClick={handleZoomReset}>
                                    <ResponsiveContainer width="100%" height="100%">
                                        <ComposedChart
                                            data={zoomedData}
                                            onMouseDown={handleMouseDown}
                                            onMouseMove={handleMouseMove}
                                            onMouseUp={handleMouseUp}
                                        >
                                            <defs>
                                                <linearGradient id="zscoreGradientUp" x1="0" y1="0" x2="0" y2="1">
                                                    <stop offset="5%" stopColor="#f97316" stopOpacity={0.3} />
                                                    <stop offset="95%" stopColor="#f97316" stopOpacity={0} />
                                                </linearGradient>
                                                <linearGradient id="zscoreGradientDown" x1="0" y1="1" x2="0" y2="0">
                                                    <stop offset="5%" stopColor="#22d3ee" stopOpacity={0.3} />
                                                    <stop offset="95%" stopColor="#22d3ee" stopOpacity={0} />
                                                </linearGradient>
                                            </defs>
                                            <XAxis
                                                dataKey="date"
                                                stroke="#475569"
                                                fontSize={10}
                                                tickFormatter={(value) => value.slice(5, 10)}
                                                interval="preserveStartEnd"
                                            />
                                            <YAxis
                                                yAxisId="left"
                                                stroke="#475569"
                                                fontSize={10}
                                                domain={[-3, 3]}
                                                ticks={[-3, -1.5, 0, 1.5, 3]}
                                            />
                                            <YAxis
                                                yAxisId="right"
                                                orientation="right"
                                                stroke="#78716c"
                                                fontSize={9}
                                                tickFormatter={(value) => `$${(value / 1000).toFixed(0)}k`}
                                                domain={["dataMin", "dataMax"]}
                                                axisLine={false}
                                                tickLine={false}
                                                width={45}
                                            />
                                            <Tooltip content={<CustomTooltip />} />

                                            {/* Reference zones */}
                                            <ReferenceLine yAxisId="left" y={1.5} stroke="#f97316" strokeDasharray="3 3" strokeOpacity={0.5} />
                                            <ReferenceLine yAxisId="left" y={0} stroke="#475569" strokeDasharray="3 3" />
                                            <ReferenceLine yAxisId="left" y={-1.5} stroke="#22d3ee" strokeDasharray="3 3" strokeOpacity={0.5} />

                                            {/* BTC Price overlay - subtle */}
                                            <Line
                                                yAxisId="right"
                                                type="monotone"
                                                dataKey="price"
                                                stroke="#52b788"
                                                strokeWidth={1}
                                                strokeOpacity={0.35}
                                                dot={false}
                                            />

                                            {/* Fill area */}
                                            <Area
                                                yAxisId="left"
                                                type="monotone"
                                                dataKey="zscore"
                                                stroke="none"
                                                fill="url(#zscoreGradientDown)"
                                            />

                                            {/* Main line */}
                                            <Line
                                                yAxisId="left"
                                                type="monotone"
                                                dataKey="zscore"
                                                stroke="#ffffff"
                                                strokeWidth={1.5}
                                                dot={false}
                                            />

                                            {/* Zoom selection area */}
                                            {refAreaLeft && refAreaRight && (
                                                <ReferenceArea
                                                    x1={refAreaLeft}
                                                    x2={refAreaRight}
                                                    strokeOpacity={0.3}
                                                    fill="rgba(78, 205, 196, 0.3)"
                                                    fillOpacity={0.3}
                                                />
                                            )}
                                        </ComposedChart>
                                    </ResponsiveContainer>
                                </div>
                            </div>

                            {/* Zone Explanation */}
                            <div className="grid grid-cols-3 gap-3">
                                <div className="glass-card p-3 border-cyan-500/20">
                                    <div className="flex items-center gap-2 mb-1">
                                        <TrendingDown className="w-4 h-4 text-cyan-400" />
                                        <span className="text-sm font-medium text-cyan-400">Undervalued</span>
                                    </div>
                                    <div className="text-[10px] text-white">
                                        Z-Score &lt; -1.5 • Statistically cheap • Optimal DCA zone
                                    </div>
                                </div>
                                <div className="glass-card p-3 border-[#52b788]/20">
                                    <div className="flex items-center gap-2 mb-1">
                                        <Minus className="w-4 h-4 text-[#52b788]" />
                                        <span className="text-sm font-medium text-[#52b788]">Fair Value</span>
                                    </div>
                                    <div className="text-[10px] text-white">
                                        -1.5 &lt; Z &lt; 1.5 • Normal range • Hold or regular DCA
                                    </div>
                                </div>
                                <div className="glass-card p-3 border-orange-500/20">
                                    <div className="flex items-center gap-2 mb-1">
                                        <TrendingUp className="w-4 h-4 text-orange-400" />
                                        <span className="text-sm font-medium text-orange-400">Overvalued</span>
                                    </div>
                                    <div className="text-[10px] text-white">
                                        Z-Score &gt; 1.5 • Statistically expensive • Consider taking profits
                                    </div>
                                </div>
                            </div>

                            {/* Description Section */}
                            <motion.div
                                initial={{ opacity: 0, y: 10 }}
                                animate={{ opacity: 1, y: 0 }}
                                transition={{ duration: 0.4, delay: 0.2 }}
                                className="p-4 rounded-xl border border-white/10 bg-black/30"
                            >
                                <h3 className="text-sm font-semibold text-white mb-2">DCA Engine Explained</h3>
                                <p className="text-xs text-slate-400 mb-3">
                                    The DCA Engine combines multiple valuation models (Rainbow Chart, Power Law, Realized Price bands) into a composite Z-score.
                                    This helps identify optimal times to accumulate Bitcoin based on statistical valuation.
                                </p>

                                <h4 className="text-xs font-semibold text-white/80 mb-1">How It Works:</h4>
                                <ul className="text-[11px] text-slate-400 space-y-1 mb-3">
                                    <li><span className="text-white/70">Z-Score:</span> Measures how many standard deviations price is from fair value</li>
                                    <li><span className="text-white/70">Confirmed Close:</span> Uses daily close to avoid intraday noise</li>
                                    <li><span className="text-white/70">Multi-Model:</span> Combines multiple valuation approaches for robustness</li>
                                </ul>

                                <h4 className="text-xs font-semibold text-white/80 mb-1">Signal Interpretation:</h4>
                                <ul className="text-[11px] space-y-1">
                                    <li><span className="text-cyan-400">Z &lt; -1.5:</span> <span className="text-slate-400">Statistically undervalued - optimal DCA buying zone</span></li>
                                    <li><span className="text-[#52b788]">-1.5 &lt; Z &lt; 1.5:</span> <span className="text-slate-400">Fair value range - hold or regular DCA</span></li>
                                    <li><span className="text-orange-400">Z &gt; 1.5:</span> <span className="text-slate-400">Statistically overvalued - consider reducing exposure</span></li>
                                </ul>
                            </motion.div>
                        </motion.div>
                    </ChartGate>
                )}
            </div>
        </div>
    );
}
