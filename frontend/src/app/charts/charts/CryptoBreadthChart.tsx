"use client";

import { useEffect, useState, useMemo } from "react";
import { API_BASE_URL } from "@/config/api";
import { motion } from "framer-motion";
import { Users, RefreshCw, Maximize2, Minimize2 } from "lucide-react";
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

interface BreadthDataPoint {
    date: string;
    breadth50: number;
    price: number;
}

interface CryptoBreadthData {
    data: BreadthDataPoint[];
    current_breadth50: number;
    current_btc_price: number;
    tokens_tracked: number;
    tokens_above_ema: number;
    current_zone: string;
    zone_color: string;
    last_updated: string;
}

// Zone colors (Capriole style: red=high, green-blue=low)
const ZONE_COLORS = {
    extremeOverbought: "#dc3545",  // Red - 80-100%
    overbought: "#fd7e14",         // Orange - 60-80%
    neutral: "#c4a000",            // Yellow - 40-60%
    oversold: "#198754",           // Green - 20-40%
    extremeOversold: "#0f5132",    // Dark Green-Teal - 0-20%
};

export default function CryptoBreadthChart() {
    const [data, setData] = useState<CryptoBreadthData | null>(null);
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
            // Request all data since 2018
            const res = await fetch(`${API_BASE_URL}/api/crypto-breadth/data?days=3000`);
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

    // Y-axis range: 0 to 1 (0% to 100%)
    const Y_MIN = 0;
    const Y_MAX = 1;

    // Process chart data
    const chartData = useMemo(() => {
        if (!data) return [];
        return data.data.map((point) => ({
            date: point.date,
            breadth: point.breadth50,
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

    // Zone determination helpers
    const getZoneColor = (breadth: number) => {
        if (breadth >= 0.8) return ZONE_COLORS.extremeOverbought;
        if (breadth >= 0.6) return ZONE_COLORS.overbought;
        if (breadth >= 0.4) return ZONE_COLORS.neutral;
        if (breadth >= 0.2) return ZONE_COLORS.oversold;
        return ZONE_COLORS.extremeOversold;
    };

    const getZoneName = (breadth: number) => {
        if (breadth >= 0.8) return "Extreme Overbought";
        if (breadth >= 0.6) return "Overbought";
        if (breadth >= 0.4) return "Neutral";
        if (breadth >= 0.2) return "Oversold";
        return "Extreme Oversold";
    };

    // Custom tooltip
    const CustomTooltip = ({ active, payload, label }: any) => {
        if (active && payload && payload.length) {
            const breadth = payload.find((p: any) => p.dataKey === "breadth")?.value;
            const price = payload.find((p: any) => p.dataKey === "price")?.value;
            const zoneColor = getZoneColor(breadth || 0);
            const zoneName = getZoneName(breadth || 0);

            return (
                <div className="bg-black/95 border border-white/20 rounded-lg p-3 backdrop-blur-sm shadow-xl">
                    <p className="text-[10px] text-white/60 mb-2">{label}</p>
                    <div className="space-y-1">
                        <div className="flex items-center justify-between gap-4">
                            <span className="text-xs text-white/60">Breadth50:</span>
                            <span className="text-sm font-bold" style={{ color: zoneColor }}>
                                {(breadth * 100).toFixed(1)}%
                            </span>
                        </div>
                        <div className="flex items-center justify-between gap-4">
                            <span className="text-xs text-white/60">Zone:</span>
                            <span className="text-xs font-semibold" style={{ color: zoneColor }}>
                                {zoneName}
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
    const yAxisTicks = [0, 0.2, 0.4, 0.6, 0.8, 1.0];

    return (
        <div className="p-3 lg:p-4 min-h-full pb-24">
            {/* Header */}
            <motion.div
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.3 }}
                className="mb-2"
            >
                <div className="flex items-center justify-end gap-2">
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
            </motion.div>

            {/* Loading state */}
            {loading && !data && (
                <div className="glass-card p-8 text-center flex items-center justify-center" style={{ height: "calc(100vh - 220px)", minHeight: "500px" }}>
                    <div>
                        <RefreshCw className="w-8 h-8 text-green-400 animate-spin mx-auto mb-3" />
                        <p className="text-slate-400 text-sm">Loading Crypto Breadth data...</p>
                    </div>
                </div>
            )}

            {/* Error state */}
            {error && (
                <div className="glass-card p-3 border-red-500/30 mb-2 text-sm">
                    <p className="text-red-400">Error: {error}</p>
                </div>
            )}

            {/* Fullscreen Modal */}
            {isFullscreen && data && chartData.length > 0 && (
                <div
                    className="fixed inset-0 z-50 bg-black/95 backdrop-blur-md flex flex-col"
                    onClick={(e) => {
                        if (e.target === e.currentTarget) setIsFullscreen(false);
                    }}
                >
                    <div className="flex items-center justify-between p-4 border-b border-white/10">
                        <div className="flex items-center gap-3">
                            <h3 className="text-lg font-semibold text-white">Crypto Breadth50</h3>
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
                                margin={{ top: 15, right: 55, bottom: 25, left: 40 }}
                                onMouseDown={handleMouseDown}
                                onMouseMove={handleMouseMove}
                                onMouseUp={handleMouseUp}
                            >
                                <defs>
                                    <linearGradient id="breadthGradientFS" x1="0" y1="0" x2="0" y2="1">
                                        <stop offset="0%" stopColor="#dc3545" stopOpacity={0.55} />
                                        <stop offset="50%" stopColor="#c4a000" stopOpacity={0.55} />
                                        <stop offset="100%" stopColor="#0f5132" stopOpacity={0.55} />
                                    </linearGradient>
                                    <linearGradient id="breadthStrokeFS" x1="0" y1="0" x2="0" y2="1">
                                        <stop offset="0%" stopColor="#ff4040" />
                                        <stop offset="50%" stopColor="#ddcc00" />
                                        <stop offset="100%" stopColor="#008866" />
                                    </linearGradient>
                                </defs>
                                <XAxis dataKey="date" stroke="#444" fontSize={11} interval="preserveStartEnd" />
                                <YAxis yAxisId="left" stroke="#444" fontSize={11} domain={[Y_MIN, Y_MAX]} ticks={yAxisTicks} tickFormatter={(v) => `${(v * 100).toFixed(0)}%`} />
                                <YAxis yAxisId="right" orientation="right" stroke="#888" fontSize={11} domain={["dataMin", "dataMax"]} scale="log" tickFormatter={(v) => v >= 1000 ? `$${(v / 1000).toFixed(0)}K` : `$${v.toFixed(0)}`} />
                                <Tooltip content={<CustomTooltip />} />
                                <ReferenceLine yAxisId="left" y={0.5} stroke="#666" strokeDasharray="4 4" />
                                <Area yAxisId="left" type="monotone" dataKey="breadth" stroke="url(#breadthStrokeFS)" strokeWidth={2} fill="none" />
                                <Line yAxisId="right" type="monotone" dataKey="price" stroke="#ffffff" strokeWidth={2} dot={false} connectNulls />
                                {refAreaLeft && refAreaRight && (
                                    <ReferenceArea x1={refAreaLeft} x2={refAreaRight} stroke="rgba(78, 205, 196, 0.8)" strokeWidth={1} fill="rgba(78, 205, 196, 0.2)" fillOpacity={0.3} />
                                )}
                            </ComposedChart>
                        </ResponsiveContainer>
                    </div>
                </div>
            )}

            {/* Main Chart */}
            {data && chartData.length > 0 && (
                <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.3, delay: 0.2 }}
                    className="rounded-xl overflow-hidden border border-white/10 relative"
                    style={{ backgroundColor: "#0d0d0d", height: "calc(100vh - 220px)", minHeight: "500px" }}
                    onDoubleClick={handleZoomReset}
                >
                    {/* Left Gradient Bar (inverted: red top, green bottom) */}
                    <div
                        className="absolute top-[15px] bottom-[60px] w-[2px] z-20 rounded-sm"
                        style={{
                            left: "98px",
                            background: "linear-gradient(to bottom, #dc3545 0%, #fd7e14 25%, #c4a000 50%, #198754 75%, #0f5132 100%)"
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
                                margin={{ top: 15, right: 55, bottom: 25, left: 40 }}
                                onMouseDown={handleMouseDown}
                                onMouseMove={handleMouseMove}
                                onMouseUp={handleMouseUp}
                            >
                                <defs>
                                    {/* Fill gradient - red top (100%), green bottom (0%) */}
                                    <linearGradient id="breadthGradient" x1="0" y1="0" x2="0" y2="1">
                                        <stop offset="0%" stopColor="#dc3545" stopOpacity={0.55} />
                                        <stop offset="20%" stopColor="#fd7e14" stopOpacity={0.55} />
                                        <stop offset="40%" stopColor="#c4a000" stopOpacity={0.55} />
                                        <stop offset="60%" stopColor="#198754" stopOpacity={0.55} />
                                        <stop offset="80%" stopColor="#0f5132" stopOpacity={0.55} />
                                        <stop offset="100%" stopColor="#0a3d3d" stopOpacity={0.55} />
                                    </linearGradient>
                                    {/* Stroke gradient */}
                                    <linearGradient id="breadthStroke" x1="0" y1="0" x2="0" y2="1">
                                        <stop offset="0%" stopColor="#ff4040" />
                                        <stop offset="20%" stopColor="#ff8800" />
                                        <stop offset="40%" stopColor="#ddcc00" />
                                        <stop offset="60%" stopColor="#22bb55" />
                                        <stop offset="80%" stopColor="#00aa77" />
                                        <stop offset="100%" stopColor="#008866" />
                                    </linearGradient>
                                </defs>

                                {/* Background Zone Bands */}
                                <ReferenceArea
                                    yAxisId="left"
                                    y1={0.8}
                                    y2={1.0}
                                    fill="#4a1a1a"
                                    fillOpacity={0.6}
                                    label={{ value: "Extreme Overbought", position: "insideLeft", fill: "#aaa", fontSize: 10 }}
                                />
                                <ReferenceArea
                                    yAxisId="left"
                                    y1={0.0}
                                    y2={0.2}
                                    fill="#0a3d3d"
                                    fillOpacity={0.6}
                                    label={{ value: "Extreme Oversold", position: "insideLeft", fill: "#aaa", fontSize: 10 }}
                                />

                                {/* X-Axis */}
                                <XAxis
                                    dataKey="date"
                                    stroke="#444"
                                    fontSize={9}
                                    tickFormatter={(value) => {
                                        const date = new Date(value);
                                        const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
                                        if (date.getMonth() === 5) return `${months[5]}\n${date.getFullYear()}`;
                                        return months[date.getMonth()];
                                    }}
                                    interval={Math.floor(chartData.length / 18)}
                                    axisLine={{ stroke: "#333" }}
                                    tickLine={{ stroke: "#333" }}
                                    tick={{ fill: "#888" }}
                                    height={35}
                                />

                                {/* Left Y-Axis - Breadth (0-100%) */}
                                <YAxis
                                    yAxisId="left"
                                    stroke="#444"
                                    fontSize={9}
                                    domain={[Y_MIN, Y_MAX]}
                                    ticks={yAxisTicks}
                                    axisLine={{ stroke: "url(#breadthStroke)", strokeWidth: 2 }}
                                    tickLine={{ stroke: "#555" }}
                                    tick={{ fill: "#ffffff" }}
                                    tickFormatter={(v) => `${(v * 100).toFixed(0)}%`}
                                />

                                {/* Right Y-Axis - BTC Price (log scale) */}
                                <YAxis
                                    yAxisId="right"
                                    orientation="right"
                                    stroke="#ffffff"
                                    fontSize={9}
                                    domain={["dataMin", "dataMax"]}
                                    scale="log"
                                    axisLine={false}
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
                                        stroke={y === 0.5 ? "#666" : "#333"}
                                        strokeWidth={y === 0.5 ? 1 : 0.5}
                                        strokeDasharray={y === 0.5 ? "4 4" : "2 2"}
                                    />
                                ))}

                                {/* Breadth Line */}
                                <Area
                                    yAxisId="left"
                                    type="monotone"
                                    dataKey="breadth"
                                    stroke="url(#breadthStroke)"
                                    strokeWidth={1.5}
                                    fill="none"
                                    isAnimationActive={false}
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
                            <div className="w-3 h-3 rounded-sm" style={{ background: "linear-gradient(to bottom, #dc3545, #c4a000, #0f5132)" }}></div>
                            <span className="text-[9px] text-white/50">Breadth50</span>
                        </div>
                        <div className="flex items-center gap-1.5">
                            <div className="w-3 h-0.5 bg-white rounded"></div>
                            <span className="text-[9px] text-white/50">BTC Price</span>
                        </div>
                    </div>
                </motion.div>
            )}

            {/* Description Section */}
            {data && (
                <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.3, delay: 0.3 }}
                    className="mt-4 p-4 rounded-xl border border-white/10 bg-black/30"
                >
                    <h3 className="text-sm font-semibold text-white mb-2">Crypto Breadth50 Explained</h3>
                    <p className="text-xs text-slate-400 mb-3">
                        This Capriole-style indicator measures market breadth by calculating the percentage of the top 250
                        cryptocurrencies trading above their 50-day Exponential Moving Average (EMA).
                        A value of 100% means all tokens are above their EMA50, indicating extreme bullishness.
                        A value of 0% means none are above, indicating extreme bearishness.
                    </p>

                    <h4 className="text-xs font-semibold text-white/80 mb-1">Interpretation Zones:</h4>
                    <ul className="text-[11px] space-y-1 mb-3">
                        <li><span style={{ color: ZONE_COLORS.extremeOversold }}>Extreme Oversold (0-20%):</span> <span className="text-slate-400">Strong buying opportunity - market capitulation</span></li>
                        <li><span style={{ color: ZONE_COLORS.oversold }}>Oversold (20-40%):</span> <span className="text-slate-400">Potential buying opportunity</span></li>
                        <li><span style={{ color: ZONE_COLORS.neutral }}>Neutral (40-60%):</span> <span className="text-slate-400">Fair market conditions</span></li>
                        <li><span style={{ color: ZONE_COLORS.overbought }}>Overbought (60-80%):</span> <span className="text-slate-400">Caution - momentum may slow</span></li>
                        <li><span style={{ color: ZONE_COLORS.extremeOverbought }}>Extreme Overbought (80-100%):</span> <span className="text-slate-400">High risk of correction</span></li>
                    </ul>

                    <h4 className="text-xs font-semibold text-white/80 mb-1">Current Status:</h4>
                    <ul className="text-[11px] text-slate-400 space-y-0.5">
                        <li>Tokens Tracked: {data.tokens_tracked}</li>
                        <li>Tokens Above EMA50: {data.tokens_above_ema}</li>
                        <li>Current Breadth: <span style={{ color: getZoneColor(data.current_breadth50) }}>
                            {(data.current_breadth50 * 100).toFixed(1)}%
                        </span></li>
                        <li>Zone: <span style={{ color: data.zone_color }}>{data.current_zone}</span></li>
                    </ul>
                </motion.div>
            )}
        </div>
    );
}
