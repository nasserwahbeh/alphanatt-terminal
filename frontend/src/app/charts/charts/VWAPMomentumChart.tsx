"use client";

import { useEffect, useState, useMemo } from "react";
import { API_BASE_URL } from "@/config/api";
import { motion } from "framer-motion";
import { Activity, RefreshCw, Maximize2, Minimize2 } from "lucide-react";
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

interface ZScoreDataPoint {
    date: string;
    z_score: number;
    price: number | null;
}

interface VWAPMomentumData {
    data: ZScoreDataPoint[];
    current_z_score: number;
    current_zone: string;
    zone_color: string;
    assets_analyzed: number;
    vwap_period: number;
    last_updated: string;
}

// ChartInspect zone colors
const ZONE_COLORS = {
    extremeOversold: "#0f5132",
    oversold: "#198754",
    neutral: "#c4a000",
    overbought: "#fd7e14",
    extremeOverbought: "#dc3545"
};

export default function VWAPMomentumChart() {
    const [data, setData] = useState<VWAPMomentumData | null>(null);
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
            const res = await fetch(`${API_BASE_URL}/api/vwap-momentum/data?days=3000`);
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

    // ChartInspect Y-axis: -3 to 10
    const Y_MIN = -3;
    const Y_MAX = 10;
    const Y_RANGE = Y_MAX - Y_MIN; // 13

    // Process data - backend now scales z-scores to [-3, 10] range
    const chartData = useMemo(() => {
        if (!data) return [];
        return data.data.map((point) => ({
            date: point.date,
            zScore: point.z_score, // Already scaled by backend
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

    const getZoneColor = (zScore: number) => {
        if (zScore < -2) return ZONE_COLORS.extremeOversold;
        if (zScore < -1) return ZONE_COLORS.oversold;
        if (zScore < 1) return ZONE_COLORS.neutral;
        if (zScore < 2) return ZONE_COLORS.overbought;
        return ZONE_COLORS.extremeOverbought;
    };

    const getZoneName = (zScore: number) => {
        if (zScore < -2) return "Extreme Oversold";
        if (zScore < -1) return "Oversold";
        if (zScore < 1) return "Neutral";
        if (zScore < 2) return "Overbought";
        return "Extreme Overbought";
    };

    const CustomTooltip = ({ active, payload, label }: any) => {
        if (active && payload && payload.length) {
            const zScore = payload.find((p: any) => p.dataKey === "zScore")?.value;
            const price = payload.find((p: any) => p.dataKey === "price")?.value;
            const zoneColor = getZoneColor(zScore || 0);
            const zoneName = getZoneName(zScore || 0);

            return (
                <div className="bg-black/95 border border-white/20 rounded-lg p-3 backdrop-blur-sm shadow-xl">
                    <p className="text-[10px] text-white/60 mb-2">{label}</p>
                    <div className="space-y-1">
                        <div className="flex items-center justify-between gap-4">
                            <span className="text-xs text-white/60">Z-Score:</span>
                            <span className="text-sm font-bold" style={{ color: zoneColor }}>
                                {zScore?.toFixed(3)}σ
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

    // Calculate gradient stop percentage from y-value
    // 0% = top (Y_MAX=10), 100% = bottom (Y_MIN=-3)
    const yToPercent = (y: number) => ((Y_MAX - y) / Y_RANGE) * 100;

    // Y-axis ticks: -3 to 10 in increments of 1
    const yAxisTicks = [-3, -2, -1, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10];

    // Custom left y-axis tick with white labels
    const CustomYAxisTick = ({ x, y, payload }: any) => {
        const value = payload.value;
        return (
            <text x={x} y={y} dy={4} textAnchor="end" fill="#ffffff" fontSize={9}>
                {value === 0 ? "0" : value.toFixed(1)}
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

            {/* Loading */}
            {loading && !data && (
                <div className="glass-card p-8 text-center flex items-center justify-center" style={{ height: "calc(100vh - 220px)", minHeight: "500px" }}>
                    <div>
                        <RefreshCw className="w-8 h-8 text-green-400 animate-spin mx-auto mb-3" />
                        <p className="text-slate-400 text-sm">Loading VWAP Momentum data...</p>
                    </div>
                </div>
            )}

            {/* Error */}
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
                            <h3 className="text-lg font-semibold text-white">VWAP Momentum Z-Score</h3>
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
                                    <linearGradient id="oscillatorGradientFS" x1="0" y1="0" x2="0" y2="1">
                                        <stop offset={`${yToPercent(10)}%`} stopColor="#991515" stopOpacity={0.55} />
                                        <stop offset={`${yToPercent(0)}%`} stopColor="#44dd00" stopOpacity={0.55} />
                                        <stop offset={`${yToPercent(-3)}%`} stopColor="#008866" stopOpacity={0.55} />
                                    </linearGradient>
                                    <linearGradient id="oscillatorStrokeFS" x1="0" y1="0" x2="0" y2="1">
                                        <stop offset={`${yToPercent(10)}%`} stopColor="#ff2020" />
                                        <stop offset={`${yToPercent(0)}%`} stopColor="#44dd00" />
                                        <stop offset={`${yToPercent(-3)}%`} stopColor="#00bb88" />
                                    </linearGradient>
                                </defs>
                                <XAxis dataKey="date" stroke="#444" fontSize={11} interval="preserveStartEnd" />
                                <YAxis yAxisId="left" stroke="#444" fontSize={11} domain={[Y_MIN, Y_MAX]} ticks={yAxisTicks} />
                                <YAxis yAxisId="right" orientation="right" stroke="#888" fontSize={11} domain={["dataMin", "dataMax"]} scale="log" tickFormatter={(v) => v >= 1000 ? `$${(v / 1000).toFixed(0)}K` : `$${v.toFixed(0)}`} />
                                <Tooltip content={<CustomTooltip />} />
                                <ReferenceLine yAxisId="left" y={0} stroke="#666" strokeDasharray="4 4" />
                                <Area yAxisId="left" type="monotone" dataKey="zScore" stroke="url(#oscillatorStrokeFS)" strokeWidth={2} fill="url(#oscillatorGradientFS)" baseValue={0} />
                                <Line yAxisId="right" type="monotone" dataKey="price" stroke="#ffffff" strokeWidth={2} dot={false} connectNulls />
                                {refAreaLeft && refAreaRight && (
                                    <ReferenceArea x1={refAreaLeft} x2={refAreaRight} stroke="rgba(78, 205, 196, 0.8)" strokeWidth={1} fill="rgba(78, 205, 196, 0.2)" fillOpacity={0.3} />
                                )}
                            </ComposedChart>
                        </ResponsiveContainer>
                    </div>
                </div>
            )}

            {/* Main Chart - ChartInspect Clone */}
            {data && chartData.length > 0 && (
                <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.3, delay: 0.2 }}
                    className="rounded-xl overflow-hidden border border-white/10 relative"
                    style={{ backgroundColor: "#0d0d0d", height: "calc(100vh - 220px)", minHeight: "500px" }}
                    onDoubleClick={handleZoomReset}
                >
                    {/* Left Gradient Bar - positioned RIGHT of the y-axis labels */}
                    <div
                        className="absolute top-[15px] bottom-[60px] w-[2px] z-20 rounded-sm"
                        style={{
                            left: "98px",
                            background: "linear-gradient(to bottom, #b71c1c 0%, #c62828 8%, #d32f2f 15%, #e53935 23%, #f44336 31%, #ff5722 38%, #ff6d00 46%, #ff9100 54%, #ffc107 62%, #c6ff00 70%, #76ff03 77%, #00e676 85%, #00c853 92%, #00897b 100%)"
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
                                    {/* Fill gradient - TRUE zone colors, dimmed */}
                                    <linearGradient id="oscillatorGradient" x1="0" y1="0" x2="0" y2="1">
                                        <stop offset={`${yToPercent(10)}%`} stopColor="#991515" stopOpacity={0.55} />
                                        <stop offset={`${yToPercent(9)}%`} stopColor="#aa1818" stopOpacity={0.55} />
                                        <stop offset={`${yToPercent(8)}%`} stopColor="#bb2020" stopOpacity={0.55} />
                                        <stop offset={`${yToPercent(7)}%`} stopColor="#cc2810" stopOpacity={0.55} />
                                        <stop offset={`${yToPercent(6)}%`} stopColor="#cc3508" stopOpacity={0.55} />
                                        <stop offset={`${yToPercent(5)}%`} stopColor="#cc4400" stopOpacity={0.55} />
                                        <stop offset={`${yToPercent(4)}%`} stopColor="#cc5500" stopOpacity={0.55} />
                                        <stop offset={`${yToPercent(3)}%`} stopColor="#cc6600" stopOpacity={0.55} />
                                        <stop offset={`${yToPercent(2)}%`} stopColor="#aa8800" stopOpacity={0.55} />
                                        <stop offset={`${yToPercent(1)}%`} stopColor="#77aa00" stopOpacity={0.55} />
                                        <stop offset={`${yToPercent(0)}%`} stopColor="#33aa00" stopOpacity={0.55} />
                                        <stop offset={`${yToPercent(-1)}%`} stopColor="#00aa33" stopOpacity={0.55} />
                                        <stop offset={`${yToPercent(-2)}%`} stopColor="#009944" stopOpacity={0.55} />
                                        <stop offset={`${yToPercent(-3)}%`} stopColor="#008866" stopOpacity={0.55} />
                                    </linearGradient>
                                    {/* Stroke gradient - TRUE colors per zone */}
                                    <linearGradient id="oscillatorStroke" x1="0" y1="0" x2="0" y2="1">
                                        <stop offset={`${yToPercent(10)}%`} stopColor="#ff2020" />
                                        <stop offset={`${yToPercent(9)}%`} stopColor="#ff2525" />
                                        <stop offset={`${yToPercent(8)}%`} stopColor="#ff3030" />
                                        <stop offset={`${yToPercent(7)}%`} stopColor="#ff4020" />
                                        <stop offset={`${yToPercent(6)}%`} stopColor="#ff5010" />
                                        <stop offset={`${yToPercent(5)}%`} stopColor="#ff6600" />
                                        <stop offset={`${yToPercent(4)}%`} stopColor="#ff7700" />
                                        <stop offset={`${yToPercent(3)}%`} stopColor="#ff8800" />
                                        <stop offset={`${yToPercent(2)}%`} stopColor="#ddbb00" />
                                        <stop offset={`${yToPercent(1)}%`} stopColor="#aadd00" />
                                        <stop offset={`${yToPercent(0)}%`} stopColor="#44dd00" />
                                        <stop offset={`${yToPercent(-1)}%`} stopColor="#00dd44" />
                                        <stop offset={`${yToPercent(-2)}%`} stopColor="#00cc66" />
                                        <stop offset={`${yToPercent(-3)}%`} stopColor="#00bb88" />
                                    </linearGradient>
                                </defs>

                                {/* Background Zone Bands - ChartInspect style */}
                                {/* Extreme Overbought zone: z=2 to z=4 */}
                                <ReferenceArea
                                    yAxisId="left"
                                    y1={2}
                                    y2={4}
                                    fill="#4a1a1a"
                                    fillOpacity={0.6}
                                    label={{ value: "Extreme Overbought", position: "insideLeft", fill: "#aaa", fontSize: 10 }}
                                />
                                {/* Oversold zone: z=-2 to z=-1 */}
                                <ReferenceArea
                                    yAxisId="left"
                                    y1={-2}
                                    y2={-1}
                                    fill="#1a3d1a"
                                    fillOpacity={0.5}
                                    label={{ value: "Oversold", position: "insideLeft", fill: "#aaa", fontSize: 10 }}
                                />
                                {/* Extreme Oversold zone: z=-3 to z=-2 */}
                                <ReferenceArea
                                    yAxisId="left"
                                    y1={-3}
                                    y2={-2}
                                    fill="#0a3d3d"
                                    fillOpacity={0.6}
                                    label={{ value: "Extreme Oversold", position: "insideLeft", fill: "#aaa", fontSize: 10 }}
                                />

                                {/* X-Axis with year below June */}
                                <XAxis
                                    dataKey="date"
                                    stroke="#444"
                                    fontSize={9}
                                    tickFormatter={(value) => {
                                        const date = new Date(value);
                                        const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
                                        const month = months[date.getMonth()];
                                        // Show year below June entries
                                        if (date.getMonth() === 5) { // June
                                            return `${month}\n${date.getFullYear()}`;
                                        }
                                        return month;
                                    }}
                                    interval={Math.floor(chartData.length / 18)}
                                    axisLine={{ stroke: "#333" }}
                                    tickLine={{ stroke: "#333" }}
                                    tick={{ fill: "#888" }}
                                    height={35}
                                />

                                {/* Left Y-Axis - Z-Score with gradient axis line */}
                                <YAxis
                                    yAxisId="left"
                                    stroke="#444"
                                    fontSize={9}
                                    domain={[Y_MIN, Y_MAX]}
                                    ticks={yAxisTicks}
                                    axisLine={{ stroke: "url(#oscillatorStroke)", strokeWidth: 2 }}
                                    tickLine={{ stroke: "#555" }}
                                    tick={<CustomYAxisTick />}
                                />

                                {/* Right Y-Axis - BTC Price (log scale) - Dark theme */}
                                <YAxis
                                    yAxisId="right"
                                    orientation="right"
                                    stroke="#444"
                                    fontSize={9}
                                    domain={["dataMin", "dataMax"]}
                                    scale="log"
                                    axisLine={{ stroke: "#333", strokeWidth: 1 }}
                                    tickLine={{ stroke: "#333" }}
                                    tick={{ fill: "#888" }}
                                    tickFormatter={(v) => {
                                        if (v >= 1000) return `$${(v / 1000).toFixed(0)}K`;
                                        return `$${v.toFixed(0)}`;
                                    }}
                                />

                                <Tooltip content={<CustomTooltip />} />

                                {/* Horizontal gridlines at every 1σ increment */}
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

                                {/* Z-Score Area - CENTERED around 0 (baseValue=0) */}
                                {/* Stroke gradient uses BRIGHTER colors than fill for definition */}
                                <Area
                                    yAxisId="left"
                                    type="monotone"
                                    dataKey="zScore"
                                    stroke="url(#oscillatorStroke)"
                                    strokeWidth={1.5}
                                    fill="url(#oscillatorGradient)"
                                    fillOpacity={1}
                                    isAnimationActive={false}
                                    baseValue={0}
                                />

                                {/* BTC Price Line - white */}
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
                            <div className="w-3 h-3 rounded-sm" style={{ background: "linear-gradient(to bottom, #dc3545, #ffc107, #198754)" }}></div>
                            <span className="text-[9px] text-white/50">Z-Score</span>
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
                    <h3 className="text-sm font-semibold text-white mb-2">VWAP Momentum Z-Score Explained</h3>
                    <p className="text-xs text-slate-400 mb-3">
                        This indicator calculates a Z-Score proxy for Bitcoin using the 155-day Simple Moving Average as a realized value baseline.
                        The formula is: Z = (Price - 155DMA) / σ, where σ is the rolling 365-day standard deviation of the 155DMA.
                        Values are scaled to fit the display range.
                    </p>

                    <h4 className="text-xs font-semibold text-white/80 mb-1">What You&apos;re Seeing:</h4>
                    <ul className="text-[11px] text-slate-400 space-y-1 mb-3">
                        <li><span className="text-white/70">Z-Score:</span> Distance from the mean in standard deviations</li>
                        <li><span className="text-white/70">Formula:</span> <code className="bg-white/10 px-1 rounded text-[10px]">Z = (Price - 155DMA) / σ</code></li>
                        <li><span className="text-white/70">VWAP Period:</span> 155-day Simple Moving Average as baseline</li>
                    </ul>

                    <h4 className="text-xs font-semibold text-white/80 mb-1">Z-Score Zones:</h4>
                    <ul className="text-[11px] space-y-1 mb-3">
                        <li><span className="text-[#0f5132]">Extreme Oversold (&lt; -2σ):</span> <span className="text-slate-400">Potential strong buying opportunity</span></li>
                        <li><span className="text-[#198754]">Oversold (-2σ to -1σ):</span> <span className="text-slate-400">Potential buying opportunity</span></li>
                        <li><span className="text-[#c4a000]">Neutral (-1σ to 1σ):</span> <span className="text-slate-400">Fair value range</span></li>
                        <li><span className="text-[#fd7e14]">Overbought (1σ to 2σ):</span> <span className="text-slate-400">Potential selling pressure</span></li>
                        <li><span className="text-[#dc3545]">Extreme Overbought (&gt; 2σ):</span> <span className="text-slate-400">High risk of correction</span></li>
                    </ul>

                    <h4 className="text-xs font-semibold text-white/80 mb-1">Current Configuration:</h4>
                    <ul className="text-[11px] text-slate-400 space-y-0.5">
                        <li>• Asset: Bitcoin (BTC)</li>
                        <li>• VWAP Period: {data.vwap_period} days</li>
                        <li>• Display: Z-Score Line with gradient coloring</li>
                        <li>• Current Z-Score: <span style={{ color: getZoneColor(data.current_z_score) }}>{data.current_z_score.toFixed(3)}σ</span></li>
                    </ul>
                </motion.div>
            )}
        </div>
    );
}
