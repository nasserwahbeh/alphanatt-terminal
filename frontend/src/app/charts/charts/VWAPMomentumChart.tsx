"use client";

import { useEffect, useState, useMemo } from "react";
import { API_BASE_URL } from "@/config/api";
import { motion } from "framer-motion";
import { Activity, RefreshCw } from "lucide-react";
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
            {/* Compact Header */}
            <motion.div
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.3 }}
                className="mb-2"
            >
                <div className="flex items-center justify-between">
                    <div className="flex items-center gap-3">
                        <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-green-500/20 to-red-500/20 border border-green-500/30 flex items-center justify-center">
                            <Activity className="w-4 h-4 text-green-400" />
                        </div>
                        <div>
                            <h1 className="text-lg font-bold">
                                <span className="text-green-400">VWAP</span>{" "}
                                <span className="text-white">Momentum</span>
                            </h1>
                            <p className="text-[9px] text-slate-500">
                                Combined MVRV Z-Score
                            </p>
                        </div>
                    </div>
                    <button
                        onClick={fetchData}
                        disabled={loading}
                        className="p-1.5 rounded-lg bg-white/5 border border-white/10 hover:bg-white/10 transition-all"
                    >
                        <RefreshCw className={`w-3.5 h-3.5 text-slate-400 ${loading ? "animate-spin" : ""}`} />
                    </button>
                </div>
            </motion.div>

            {/* Compact Current Value */}
            {data && (
                <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.3, delay: 0.1 }}
                    className="glass-card p-2 mb-2"
                >
                    <div className="flex items-center justify-between">
                        <div>
                            <div className="text-[8px] uppercase tracking-wider text-slate-500">
                                Current Z-Score
                            </div>
                            <div
                                className="text-2xl font-bold"
                                style={{ color: getZoneColor(data.current_z_score) }}
                            >
                                {data.current_z_score.toFixed(3)}σ
                            </div>
                        </div>
                        <div className="text-right">
                            <div
                                className="px-2 py-1 rounded-lg text-xs font-semibold"
                                style={{
                                    backgroundColor: `${getZoneColor(data.current_z_score)}20`,
                                    color: getZoneColor(data.current_z_score),
                                    border: `1px solid ${getZoneColor(data.current_z_score)}40`,
                                }}
                            >
                                {getZoneName(data.current_z_score)}
                            </div>
                            <div className="text-[8px] text-slate-500 mt-1">
                                {data.assets_analyzed} assets • {data.vwap_period}d VWAP
                            </div>
                        </div>
                    </div>
                </motion.div>
            )}

            {/* Loading */}
            {loading && !data && (
                <div className="glass-card p-8 text-center flex items-center justify-center" style={{ height: "calc(100vh - 220px)", minHeight: "500px" }}>
                    <div>
                        <div className="animate-pulse text-2xl mb-2">📊</div>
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

            {/* Main Chart - ChartInspect Clone */}
            {data && chartData.length > 0 && (
                <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.3, delay: 0.2 }}
                    className="rounded-xl overflow-hidden border border-white/10 relative"
                    style={{ backgroundColor: "#0d0d0d", height: "calc(100vh - 220px)", minHeight: "500px" }}
                >
                    {/* Left Gradient Bar - positioned RIGHT of the y-axis labels */}
                    <div
                        className="absolute top-[15px] bottom-[25px] w-[4px] z-20 rounded-sm"
                        style={{
                            left: "115px",
                            background: "linear-gradient(to bottom, #b71c1c 0%, #c62828 8%, #d32f2f 15%, #e53935 23%, #f44336 31%, #ff5722 38%, #ff6d00 46%, #ff9100 54%, #ffc107 62%, #c6ff00 70%, #76ff03 77%, #00e676 85%, #00c853 92%, #00897b 100%)"
                        }}
                    />

                    {/* AlphaNatt Watermark */}
                    <div className="absolute inset-0 flex items-center justify-center pointer-events-none z-10">
                        <span className="text-[40px] font-bold text-white/[0.03] tracking-widest uppercase">
                            AlphaNatt
                        </span>
                    </div>

                    <div className="h-full w-full">
                        <ResponsiveContainer width="100%" height="100%">
                            <ComposedChart data={chartData} margin={{ top: 15, right: 55, bottom: 25, left: 40 }}>
                                <defs>
                                    {/* ChartInspect gradient - deep red at top, rich greens at bottom */}
                                    <linearGradient id="oscillatorGradient" x1="0" y1="0" x2="0" y2="1">
                                        <stop offset={`${yToPercent(10)}%`} stopColor="#b71c1c" stopOpacity={0.95} />
                                        <stop offset={`${yToPercent(9)}%`} stopColor="#c62828" stopOpacity={0.95} />
                                        <stop offset={`${yToPercent(8)}%`} stopColor="#d32f2f" stopOpacity={0.95} />
                                        <stop offset={`${yToPercent(7)}%`} stopColor="#e53935" stopOpacity={0.95} />
                                        <stop offset={`${yToPercent(6)}%`} stopColor="#f44336" stopOpacity={0.95} />
                                        <stop offset={`${yToPercent(5)}%`} stopColor="#ff5722" stopOpacity={0.95} />
                                        <stop offset={`${yToPercent(4)}%`} stopColor="#ff6d00" stopOpacity={0.95} />
                                        <stop offset={`${yToPercent(3)}%`} stopColor="#ff9100" stopOpacity={0.95} />
                                        <stop offset={`${yToPercent(2)}%`} stopColor="#ffc107" stopOpacity={0.95} />
                                        <stop offset={`${yToPercent(1)}%`} stopColor="#c6ff00" stopOpacity={0.95} />
                                        <stop offset={`${yToPercent(0)}%`} stopColor="#76ff03" stopOpacity={0.95} />
                                        <stop offset={`${yToPercent(-1)}%`} stopColor="#00e676" stopOpacity={0.95} />
                                        <stop offset={`${yToPercent(-2)}%`} stopColor="#00c853" stopOpacity={0.95} />
                                        <stop offset={`${yToPercent(-3)}%`} stopColor="#00897b" stopOpacity={0.95} />
                                    </linearGradient>
                                    {/* Stroke gradient - MORE SATURATED/DARKER colors for contrast */}
                                    <linearGradient id="oscillatorStroke" x1="0" y1="0" x2="0" y2="1">
                                        <stop offset={`${yToPercent(10)}%`} stopColor="#7f0000" />
                                        <stop offset={`${yToPercent(9)}%`} stopColor="#8b0000" />
                                        <stop offset={`${yToPercent(8)}%`} stopColor="#a31515" />
                                        <stop offset={`${yToPercent(7)}%`} stopColor="#bf1f1f" />
                                        <stop offset={`${yToPercent(6)}%`} stopColor="#d32f2f" />
                                        <stop offset={`${yToPercent(5)}%`} stopColor="#e64a19" />
                                        <stop offset={`${yToPercent(4)}%`} stopColor="#ef6c00" />
                                        <stop offset={`${yToPercent(3)}%`} stopColor="#f57c00" />
                                        <stop offset={`${yToPercent(2)}%`} stopColor="#ff8f00" />
                                        <stop offset={`${yToPercent(1)}%`} stopColor="#aeea00" />
                                        <stop offset={`${yToPercent(0)}%`} stopColor="#64dd17" />
                                        <stop offset={`${yToPercent(-1)}%`} stopColor="#00c853" />
                                        <stop offset={`${yToPercent(-2)}%`} stopColor="#00a152" />
                                        <stop offset={`${yToPercent(-3)}%`} stopColor="#006064" />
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

                                {/* Right Y-Axis - BTC Price (log scale) - WHITE axis and labels */}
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
                                {/* Stroke gradient uses MORE SATURATED colors than fill for contrast */}
                                <Area
                                    yAxisId="left"
                                    type="monotone"
                                    dataKey="zScore"
                                    stroke="url(#oscillatorStroke)"
                                    strokeWidth={2.5}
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
