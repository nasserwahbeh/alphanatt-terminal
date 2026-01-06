"use client";

import { useEffect, useState, useMemo } from "react";
import { motion } from "framer-motion";
import { Activity, RefreshCw, TrendingUp, TrendingDown, Minus, Maximize2, Minimize2 } from "lucide-react";
import { API_BASE_URL } from "@/config/api";
import {
    Line,
    XAxis,
    YAxis,
    Tooltip,
    ResponsiveContainer,
    ReferenceLine,
    Area,
    ComposedChart,
    ReferenceArea,
} from "recharts";

interface ComponentData {
    name: string;
    value: number;
    raw: number;
    interpretation: string;
}

interface HistoricalPoint {
    date: string;
    signal: number;
    regime: string;
    price: number;
}

interface MarketRegimeData {
    components: ComponentData[];
    aggregate_signal: number;
    regime: string;
    historical_data: HistoricalPoint[];
    btc_price: number;
    last_updated: string;
}

// Colors matching TradingView indicator
const COLORS = {
    trending: "#00FFD1",
    mean_reverting: "#FF006E",
    neutral: "#666666",
};

// Thresholds
const TREND_THRESHOLD = 0.25;
const REVERT_THRESHOLD = -0.25;

export default function MarketRegimeChart() {
    const [data, setData] = useState<MarketRegimeData | null>(null);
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
            const res = await fetch(`${API_BASE_URL}/api/market-regime/data`);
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

    // Y-axis range for signal
    const Y_MIN = -1;
    const Y_MAX = 1;
    const Y_RANGE = Y_MAX - Y_MIN;

    // Process chart data
    const chartData = useMemo(() => {
        if (!data) return [];
        return data.historical_data.map((point) => ({
            date: point.date,
            signal: point.signal,
            price: point.price,
        }));
    }, [data]);

    // Zoomed data for chart
    const zoomedChartData = useMemo(() => {
        if (!zoomLeft || !zoomRight) return chartData;
        const leftIdx = chartData.findIndex(d => d.date === zoomLeft);
        const rightIdx = chartData.findIndex(d => d.date === zoomRight);
        if (leftIdx === -1 || rightIdx === -1) return chartData;
        const start = Math.min(leftIdx, rightIdx);
        const end = Math.max(leftIdx, rightIdx);
        return chartData.slice(start, end + 1);
    }, [chartData, zoomLeft, zoomRight]);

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
            const leftIdx = chartData.findIndex(d => d.date === refAreaLeft);
            const rightIdx = chartData.findIndex(d => d.date === refAreaRight);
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

    // Calculate gradient stop percentage from y-value
    const yToPercent = (y: number) => ((Y_MAX - y) / Y_RANGE) * 100;

    const getRegimeIcon = (regime: string) => {
        if (regime === "trending") return <TrendingUp className="w-5 h-5" />;
        if (regime === "mean_reverting") return <TrendingDown className="w-5 h-5" />;
        return <Minus className="w-5 h-5" />;
    };

    const getRegimeColor = (regime: string) => {
        if (regime === "trending") return COLORS.trending;
        if (regime === "mean_reverting") return COLORS.mean_reverting;
        return COLORS.neutral;
    };

    const getSignalColor = (signal: number) => {
        if (signal > TREND_THRESHOLD) return COLORS.trending;
        if (signal < REVERT_THRESHOLD) return COLORS.mean_reverting;
        return COLORS.neutral;
    };

    const getRegimeLabel = (regime: string) => {
        if (regime === "trending") return "Trending";
        if (regime === "mean_reverting") return "Mean Reverting";
        return "Neutral";
    };

    const getInterpretationColor = (interpretation: string) => {
        if (interpretation === "Trending") return COLORS.trending;
        if (interpretation === "Reverting") return COLORS.mean_reverting;
        return COLORS.neutral;
    };

    // Custom tooltip
    const CustomTooltip = ({ active, payload, label }: any) => {
        if (active && payload && payload.length) {
            const signal = payload.find((p: any) => p.dataKey === "signal")?.value;
            const price = payload.find((p: any) => p.dataKey === "price")?.value;
            const signalColor = getSignalColor(signal || 0);
            const regimeName = signal > TREND_THRESHOLD ? "Trending" : signal < REVERT_THRESHOLD ? "Mean Reverting" : "Neutral";

            return (
                <div className="bg-black/95 border border-white/20 rounded-lg p-3 backdrop-blur-sm shadow-xl">
                    <p className="text-[10px] text-white/60 mb-2">{label}</p>
                    <div className="space-y-1">
                        <div className="flex items-center justify-between gap-4">
                            <span className="text-xs text-white/60">Signal:</span>
                            <span className="text-sm font-bold" style={{ color: signalColor }}>
                                {signal?.toFixed(3)}
                            </span>
                        </div>
                        <div className="flex items-center justify-between gap-4">
                            <span className="text-xs text-white/60">Regime:</span>
                            <span className="text-xs font-semibold" style={{ color: signalColor }}>
                                {regimeName}
                            </span>
                        </div>
                        {price && (
                            <div className="flex items-center justify-between gap-4 pt-1 border-t border-white/10">
                                <span className="text-xs text-white/60">BTC:</span>
                                <span className="text-sm font-semibold text-white">
                                    ${price.toLocaleString()}
                                </span>
                            </div>
                        )}
                    </div>
                </div>
            );
        }
        return null;
    };

    // Y-axis ticks
    const yAxisTicks = [-1, -0.5, 0, 0.5, 1];

    // Custom left y-axis tick
    const CustomYAxisTick = ({ x, y, payload }: any) => {
        const value = payload.value;
        return (
            <text x={x} y={y} dy={4} textAnchor="end" fill="#ffffff" fontSize={9}>
                {value.toFixed(1)}
            </text>
        );
    };

    return (
        <div className="p-3 lg:p-4 min-h-full pb-24">
            {/* Header */}
            <motion.div
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.3 }}
                className="mb-2"
            >
                <div className="flex items-center justify-between">
                    <div className="flex items-center gap-3">
                        <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-purple-500/20 to-pink-500/20 border border-purple-500/30 flex items-center justify-center">
                            <Activity className="w-4 h-4 text-purple-400" />
                        </div>
                        <div>
                            <h1 className="text-lg font-bold">
                                <span className="text-purple-400">Market</span>{" "}
                                <span className="text-white">Regime</span>
                            </h1>
                            <p className="text-[9px] text-white/60">
                                Trending vs Mean-Reverting Detection (MRDM)
                            </p>
                        </div>
                    </div>
                    <div className="flex items-center gap-2">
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
                        <button
                            onClick={fetchData}
                            disabled={loading}
                            className="p-1.5 rounded-lg bg-white/5 border border-white/10 hover:bg-white/10 transition-all"
                        >
                            <RefreshCw className={`w-3.5 h-3.5 text-slate-400 ${loading ? "animate-spin" : ""}`} />
                        </button>
                    </div>
                </div>
            </motion.div>

            {/* Loading */}
            {loading && !data && (
                <div className="glass-card p-8 text-center flex items-center justify-center" style={{ height: "calc(100vh - 220px)", minHeight: "400px" }}>
                    <div>
                        <RefreshCw className="w-8 h-8 text-cyan-400 animate-spin mx-auto mb-3" />
                        <p className="text-slate-400 text-sm">Calculating Market Regime...</p>
                    </div>
                </div>
            )}

            {/* Error */}
            {error && (
                <div className="glass-card p-3 border-red-500/30 mb-2 text-sm">
                    <p className="text-red-400">Error: {error}</p>
                </div>
            )}

            {/* Main Content */}
            {data && (
                <>
                    {/* Compact Signal Card */}
                    <motion.div
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.3, delay: 0.1 }}
                        className="glass-card p-2 mb-2"
                    >
                        <div className="flex items-center justify-between">
                            <div className="flex items-center gap-3">
                                <div
                                    className="w-10 h-10 rounded-xl flex items-center justify-center"
                                    style={{ backgroundColor: `${getRegimeColor(data.regime)}20` }}
                                >
                                    <span style={{ color: getRegimeColor(data.regime) }}>
                                        {getRegimeIcon(data.regime)}
                                    </span>
                                </div>
                                <div>
                                    <div className="text-[8px] uppercase tracking-wider text-slate-500">
                                        Current Regime
                                    </div>
                                    <div
                                        className="text-xl font-bold"
                                        style={{ color: getRegimeColor(data.regime) }}
                                    >
                                        {getRegimeLabel(data.regime)}
                                    </div>
                                </div>
                            </div>
                            <div className="text-right">
                                <div className="text-[8px] uppercase tracking-wider text-slate-500">
                                    Aggregate Signal
                                </div>
                                <div
                                    className="text-2xl font-bold"
                                    style={{ color: getRegimeColor(data.regime) }}
                                >
                                    {data.aggregate_signal.toFixed(3)}
                                </div>
                                <div className="text-[8px] text-slate-500 mt-0.5">
                                    BTC ${data.btc_price.toLocaleString()}
                                </div>
                            </div>
                        </div>
                    </motion.div>

                    {/* Fullscreen Modal */}
                    {isFullscreen && chartData.length > 0 && (
                        <div
                            className="fixed inset-0 z-50 bg-black/95 backdrop-blur-md flex flex-col"
                            onClick={(e) => {
                                if (e.target === e.currentTarget) setIsFullscreen(false);
                            }}
                        >
                            <div className="flex items-center justify-between p-4 border-b border-white/10">
                                <div className="flex items-center gap-3">
                                    <h3 className="text-lg font-semibold text-white">Market Regime</h3>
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
                                <ResponsiveContainer width="100%" height="100%">
                                    <ComposedChart
                                        data={zoomedChartData}
                                        margin={{ top: 15, right: 55, bottom: 25, left: 35 }}
                                        onMouseDown={handleMouseDown}
                                        onMouseMove={handleMouseMove}
                                        onMouseUp={handleMouseUp}
                                    >
                                        <defs>
                                            <linearGradient id="regimeGradientFS" x1="0" y1="0" x2="0" y2="1">
                                                <stop offset={`${yToPercent(1)}%`} stopColor={COLORS.trending} stopOpacity={0.5} />
                                                <stop offset={`${yToPercent(0)}%`} stopColor={COLORS.neutral} stopOpacity={0.2} />
                                                <stop offset={`${yToPercent(-1)}%`} stopColor={COLORS.mean_reverting} stopOpacity={0.5} />
                                            </linearGradient>
                                            <linearGradient id="regimeStrokeFS" x1="0" y1="0" x2="0" y2="1">
                                                <stop offset={`${yToPercent(1)}%`} stopColor={COLORS.trending} />
                                                <stop offset={`${yToPercent(0)}%`} stopColor={COLORS.neutral} />
                                                <stop offset={`${yToPercent(-1)}%`} stopColor={COLORS.mean_reverting} />
                                            </linearGradient>
                                        </defs>
                                        <XAxis dataKey="date" stroke="#444" fontSize={11} interval="preserveStartEnd" />
                                        <YAxis yAxisId="left" stroke="#444" fontSize={11} domain={[Y_MIN, Y_MAX]} ticks={yAxisTicks} />
                                        <YAxis yAxisId="right" orientation="right" stroke="#888" fontSize={11} domain={["dataMin", "dataMax"]} scale="log" tickFormatter={(v) => v >= 1000 ? `$${(v / 1000).toFixed(0)}K` : `$${v.toFixed(0)}`} />
                                        <Tooltip content={<CustomTooltip />} />
                                        <ReferenceLine yAxisId="left" y={0} stroke="#666" strokeDasharray="4 4" />
                                        <ReferenceLine yAxisId="left" y={TREND_THRESHOLD} stroke={COLORS.trending} strokeDasharray="4 4" />
                                        <ReferenceLine yAxisId="left" y={REVERT_THRESHOLD} stroke={COLORS.mean_reverting} strokeDasharray="4 4" />
                                        <Area yAxisId="left" type="monotone" dataKey="signal" stroke="url(#regimeStrokeFS)" strokeWidth={2} fill="url(#regimeGradientFS)" baseValue={0} />
                                        <Line yAxisId="right" type="monotone" dataKey="price" stroke="#ffffff" strokeWidth={2} dot={false} connectNulls />
                                        {refAreaLeft && refAreaRight && (
                                            <ReferenceArea x1={refAreaLeft} x2={refAreaRight} stroke="rgba(78, 205, 196, 0.8)" strokeWidth={1} fill="rgba(78, 205, 196, 0.2)" fillOpacity={0.3} />
                                        )}
                                    </ComposedChart>
                                </ResponsiveContainer>
                            </div>
                        </div>
                    )}

                    {/* Main Chart - VWAP Style */}
                    {chartData.length > 0 && (
                        <motion.div
                            initial={{ opacity: 0, y: 10 }}
                            animate={{ opacity: 1, y: 0 }}
                            transition={{ duration: 0.3, delay: 0.2 }}
                            className="rounded-xl overflow-hidden border border-white/10 relative mb-4"
                            style={{ backgroundColor: "#0d0d0d", height: "350px" }}
                            onDoubleClick={handleZoomReset}
                        >
                            {/* Left Gradient Bar */}
                            <div
                                className="absolute top-[15px] bottom-[50px] w-[2px] z-20 rounded-sm"
                                style={{
                                    left: "94px",
                                    background: `linear-gradient(to bottom, ${COLORS.trending} 0%, ${COLORS.trending} 37.5%, ${COLORS.neutral} 37.5%, ${COLORS.neutral} 62.5%, ${COLORS.mean_reverting} 62.5%, ${COLORS.mean_reverting} 100%)`
                                }}
                            />

                            {/* AlphaNatt Watermark */}
                            <div className="absolute inset-0 flex items-center justify-center pointer-events-none z-10">
                                <span className="text-[40px] font-bold text-white/[0.06] tracking-widest uppercase">
                                    AlphaNatt
                                </span>
                            </div>

                            <div className="h-full w-full">
                                <ResponsiveContainer width="100%" height="100%">
                                    <ComposedChart
                                        data={zoomedChartData}
                                        margin={{ top: 15, right: 55, bottom: 25, left: 35 }}
                                        onMouseDown={handleMouseDown}
                                        onMouseMove={handleMouseMove}
                                        onMouseUp={handleMouseUp}
                                    >
                                        <defs>
                                            {/* Fill gradient - cyan top, gray middle, magenta bottom */}
                                            <linearGradient id="regimeGradient" x1="0" y1="0" x2="0" y2="1">
                                                <stop offset={`${yToPercent(1)}%`} stopColor={COLORS.trending} stopOpacity={0.5} />
                                                <stop offset={`${yToPercent(TREND_THRESHOLD)}%`} stopColor={COLORS.trending} stopOpacity={0.4} />
                                                <stop offset={`${yToPercent(TREND_THRESHOLD)}%`} stopColor={COLORS.neutral} stopOpacity={0.3} />
                                                <stop offset={`${yToPercent(0)}%`} stopColor={COLORS.neutral} stopOpacity={0.2} />
                                                <stop offset={`${yToPercent(REVERT_THRESHOLD)}%`} stopColor={COLORS.neutral} stopOpacity={0.3} />
                                                <stop offset={`${yToPercent(REVERT_THRESHOLD)}%`} stopColor={COLORS.mean_reverting} stopOpacity={0.4} />
                                                <stop offset={`${yToPercent(-1)}%`} stopColor={COLORS.mean_reverting} stopOpacity={0.5} />
                                            </linearGradient>
                                            {/* Stroke gradient */}
                                            <linearGradient id="regimeStroke" x1="0" y1="0" x2="0" y2="1">
                                                <stop offset={`${yToPercent(1)}%`} stopColor={COLORS.trending} />
                                                <stop offset={`${yToPercent(TREND_THRESHOLD)}%`} stopColor={COLORS.trending} />
                                                <stop offset={`${yToPercent(0)}%`} stopColor={COLORS.neutral} />
                                                <stop offset={`${yToPercent(REVERT_THRESHOLD)}%`} stopColor={COLORS.mean_reverting} />
                                                <stop offset={`${yToPercent(-1)}%`} stopColor={COLORS.mean_reverting} />
                                            </linearGradient>
                                        </defs>

                                        {/* Background Zone Bands */}
                                        <ReferenceArea
                                            yAxisId="left"
                                            y1={TREND_THRESHOLD}
                                            y2={1}
                                            fill={COLORS.trending}
                                            fillOpacity={0.08}
                                        />
                                        <ReferenceArea
                                            yAxisId="left"
                                            y1={-1}
                                            y2={REVERT_THRESHOLD}
                                            fill={COLORS.mean_reverting}
                                            fillOpacity={0.08}
                                        />

                                        {/* X-Axis */}
                                        <XAxis
                                            dataKey="date"
                                            stroke="#444"
                                            fontSize={9}
                                            tickFormatter={(value) => {
                                                const date = new Date(value);
                                                const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
                                                return months[date.getMonth()];
                                            }}
                                            interval={Math.floor(chartData.length / 12)}
                                            axisLine={{ stroke: "#333" }}
                                            tickLine={{ stroke: "#333" }}
                                            tick={{ fill: "#888" }}
                                            height={25}
                                        />

                                        {/* Left Y-Axis - Signal */}
                                        <YAxis
                                            yAxisId="left"
                                            stroke="#444"
                                            fontSize={9}
                                            domain={[Y_MIN, Y_MAX]}
                                            ticks={yAxisTicks}
                                            axisLine={{ stroke: "#555", strokeWidth: 1 }}
                                            tickLine={{ stroke: "#555" }}
                                            tick={<CustomYAxisTick />}
                                        />

                                        {/* Right Y-Axis - BTC Price (log scale) */}
                                        <YAxis
                                            yAxisId="right"
                                            orientation="right"
                                            stroke="#ffffff"
                                            fontSize={9}
                                            domain={["dataMin", "dataMax"]}
                                            scale="log"
                                            axisLine={{ stroke: "#ffffff", strokeWidth: 1 }}
                                            tickLine={{ stroke: "#666" }}
                                            tick={{ fill: "#ffffff" }}
                                            tickFormatter={(v) => {
                                                if (v >= 1000) return `$${(v / 1000).toFixed(0)}K`;
                                                return `$${v.toFixed(0)}`;
                                            }}
                                        />

                                        <Tooltip content={<CustomTooltip />} />

                                        {/* Horizontal gridlines */}
                                        {yAxisTicks.map((y) => (
                                            <ReferenceLine
                                                key={y}
                                                yAxisId="left"
                                                y={y}
                                                stroke={y === 0 ? "#666" : "#333"}
                                                strokeWidth={y === 0 ? 1 : 0.5}
                                                strokeDasharray={y === 0 ? "4 4" : "2 2"}
                                            />
                                        ))}

                                        {/* Threshold lines */}
                                        <ReferenceLine
                                            yAxisId="left"
                                            y={TREND_THRESHOLD}
                                            stroke={COLORS.trending}
                                            strokeWidth={1}
                                            strokeDasharray="4 4"
                                        />
                                        <ReferenceLine
                                            yAxisId="left"
                                            y={REVERT_THRESHOLD}
                                            stroke={COLORS.mean_reverting}
                                            strokeWidth={1}
                                            strokeDasharray="4 4"
                                        />

                                        {/* Signal Area - centered at 0 */}
                                        <Area
                                            yAxisId="left"
                                            type="monotone"
                                            dataKey="signal"
                                            stroke="url(#regimeStroke)"
                                            strokeWidth={1.5}
                                            fill="url(#regimeGradient)"
                                            fillOpacity={1}
                                            isAnimationActive={false}
                                            baseValue={0}
                                        />

                                        {/* BTC Price Line */}
                                        <Line
                                            yAxisId="right"
                                            type="monotone"
                                            dataKey="price"
                                            stroke="#ffffff"
                                            strokeWidth={1.5}
                                            dot={false}
                                            connectNulls
                                            isAnimationActive={false}
                                        />

                                        {/* Zoom selection area */}
                                        {refAreaLeft && refAreaRight && (
                                            <ReferenceArea
                                                x1={refAreaLeft}
                                                x2={refAreaRight}
                                                stroke="rgba(78, 205, 196, 0.8)"
                                                strokeWidth={1}
                                                fill="rgba(78, 205, 196, 0.2)"
                                                fillOpacity={0.3}
                                            />
                                        )}
                                    </ComposedChart>
                                </ResponsiveContainer>
                            </div>

                            {/* Bottom Legend */}
                            <div className="absolute bottom-0 left-0 right-0 flex items-center justify-center gap-6 py-1.5 bg-black/70">
                                <div className="flex items-center gap-1.5">
                                    <div className="w-3 h-3 rounded-sm" style={{ background: `linear-gradient(to bottom, ${COLORS.trending}, ${COLORS.neutral}, ${COLORS.mean_reverting})` }}></div>
                                    <span className="text-[9px] text-white/50">Regime Signal</span>
                                </div>
                                <div className="flex items-center gap-1.5">
                                    <div className="w-3 h-0.5 bg-white rounded"></div>
                                    <span className="text-[9px] text-white/50">BTC Price</span>
                                </div>
                            </div>
                        </motion.div>
                    )}

                    {/* Component Table */}
                    <motion.div
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.3, delay: 0.25 }}
                        className="mb-4 rounded-xl border border-white/10 overflow-hidden"
                    >
                        <div className="p-3 border-b border-white/10 bg-black/30">
                            <h3 className="text-sm font-semibold text-white">Indicator Breakdown</h3>
                        </div>
                        <div className="divide-y divide-white/5">
                            {data.components.map((comp, idx) => (
                                <div
                                    key={idx}
                                    className="flex items-center justify-between p-3 hover:bg-white/5"
                                >
                                    <div className="flex items-center gap-3">
                                        <span className="text-sm text-white/80">{comp.name}</span>
                                        <span className="text-[10px] text-white/40">({comp.raw})</span>
                                    </div>
                                    <div className="flex items-center gap-4">
                                        <span
                                            className="text-sm font-mono"
                                            style={{ color: getInterpretationColor(comp.interpretation) }}
                                        >
                                            {comp.value.toFixed(2)}
                                        </span>
                                        <span
                                            className="text-xs px-2 py-0.5 rounded"
                                            style={{
                                                backgroundColor: `${getInterpretationColor(comp.interpretation)}20`,
                                                color: getInterpretationColor(comp.interpretation),
                                            }}
                                        >
                                            {comp.interpretation}
                                        </span>
                                    </div>
                                </div>
                            ))}
                        </div>
                    </motion.div>

                    {/* Description */}
                    <motion.div
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.3, delay: 0.3 }}
                        className="p-4 rounded-xl border border-white/10 bg-black/30"
                    >
                        <h3 className="text-sm font-semibold text-white mb-2">Market Regime Detection Model (MRDM)</h3>
                        <p className="text-xs text-slate-400 mb-3">
                            The MRDM aggregates 10 statistical indicators to classify market behavior into
                            trending, mean-reverting, or neutral states. Each indicator is normalized to a
                            z-score and averaged for the final signal.
                        </p>

                        <h4 className="text-xs font-semibold text-white/80 mb-1">Indicators:</h4>
                        <ul className="text-[11px] text-slate-400 space-y-0.5 mb-3">
                            <li><span className="text-purple-400">ADX:</span> Trend strength (high = trending)</li>
                            <li><span className="text-purple-400">Hurst:</span> Long-term memory (H &gt; 0.5 = trending)</li>
                            <li><span className="text-purple-400">Efficiency Ratio:</span> Path efficiency (high = trending)</li>
                            <li><span className="text-purple-400">Fractal Dimension:</span> Complexity (low = trending)</li>
                            <li><span className="text-purple-400">Autocorrelation:</span> Return persistence</li>
                        </ul>

                        <h4 className="text-xs font-semibold text-white/80 mb-1">Interpretation:</h4>
                        <ul className="text-[11px] space-y-1">
                            <li><span style={{ color: COLORS.trending }}>Trending (&gt;0.25):</span> <span className="text-slate-400">Momentum strategies favored - follow the trend</span></li>
                            <li><span style={{ color: COLORS.mean_reverting }}>Mean Reverting (&lt;-0.25):</span> <span className="text-slate-400">Reversal strategies favored - fade extremes</span></li>
                            <li><span style={{ color: COLORS.neutral }}>Neutral:</span> <span className="text-slate-400">Mixed signals - use caution or reduce exposure</span></li>
                        </ul>
                    </motion.div>
                </>
            )}
        </div>
    );
}
