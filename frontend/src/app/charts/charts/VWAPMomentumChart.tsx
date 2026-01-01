"use client";

import { useEffect, useState, useMemo } from "react";
import { API_BASE_URL } from "@/config/api";
import { motion } from "framer-motion";
import { Activity, RefreshCw, ZoomIn, ZoomOut } from "lucide-react";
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

// ChartInspect EXACT zone colors based on careful analysis
const ZONE_COLORS = {
    extremeOversold: "#0f5132",  // Dark green
    oversold: "#198754",         // Green
    neutral: "#c4a000",          // Yellow/olive
    overbought: "#fd7e14",       // Orange
    extremeOverbought: "#dc3545" // Red
};

export default function VWAPMomentumChart() {
    const [data, setData] = useState<VWAPMomentumData | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);

    // Removed Zoom Controls as per user request to start fixed at 2018-01-01



    const fetchData = async () => {
        setLoading(true);
        try {
            // Requesting "All" (max) days, backend handles the 2018-01-01 start logic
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

    // Process chart data with color information for each point
    const chartData = useMemo(() => {
        if (!data) return [];
        return data.data.map((point) => {
            const z = point.z_score;
            // Get the color for this z-score value
            let fillColor: string;
            if (z < -2) fillColor = ZONE_COLORS.extremeOversold;
            else if (z < -1) fillColor = ZONE_COLORS.oversold;
            else if (z < 1) fillColor = ZONE_COLORS.neutral;
            else if (z < 2) fillColor = ZONE_COLORS.overbought;
            else fillColor = ZONE_COLORS.extremeOverbought;

            return {
                date: point.date,
                zScore: point.z_score,
                price: point.price,
                fillColor,
            };
        });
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

    // Removed Zoom toggle functions and CustomTooltip (can keep Tooltip if needed but simplified)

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

    // Fixed Y-axis domain like ChartInspect: -3 to max+1
    const zScoreDomain: [number, number] = useMemo(() => {
        if (!chartData.length) return [-3, 10];
        const values = chartData.map(d => d.zScore).filter(v => v != null);
        const max = Math.max(...values, 3);
        // ChartInspect shows -3 at bottom, and extends up as needed
        return [-3, Math.ceil(max) + 1];
    }, [chartData]);

    // Calculate gradient stops mapped to y-axis values (ChartInspect style)
    // The gradient goes from top (0%) to bottom (100%) of the chart
    // We need to map z-score values to percentages based on the domain
    const gradientStops = useMemo(() => {
        const [yMin, yMax] = zScoreDomain;
        const range = yMax - yMin;

        // Convert y-value to percentage (0% = top = yMax, 100% = bottom = yMin)
        const yToPercent = (y: number) => ((yMax - y) / range) * 100;

        // ChartInspect color zones with their z-score thresholds
        const zones = [
            { z: yMax, color: "#dc3545" },      // Top - extreme overbought (red)
            { z: 3, color: "#dc3545" },         // Extreme overbought threshold
            { z: 2, color: "#fd7e14" },         // Overbought (orange)
            { z: 1, color: "#ffc107" },         // Upper neutral (yellow)
            { z: 0, color: "#c4a000" },         // Neutral center (olive/yellow)
            { z: -0.5, color: "#28a745" },      // Lower neutral (light green)
            { z: -1, color: "#198754" },        // Oversold (green)
            { z: -2, color: "#0f5132" },        // Extreme oversold (dark green)
            { z: yMin, color: "#064e3b" },      // Bottom - extreme oversold (dark teal)
        ];

        return zones.map(({ z, color }) => ({
            offset: `${Math.max(0, Math.min(100, yToPercent(z)))}%`,
            color,
        }));
    }, [zScoreDomain]);

    // Format date like ChartInspect: "Jun", "Dec" with year
    const formatXAxisDate = (dateStr: string) => {
        const date = new Date(dateStr);
        const month = date.getMonth();
        const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
        return months[month];
    };

    return (
        <div className="p-4 lg:p-6">
            {/* Header */}
            <motion.div
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.3 }}
                className="mb-4"
            >
                <div className="flex items-center justify-between">
                    <div className="flex items-center gap-3">
                        <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-green-500/20 to-red-500/20 border border-green-500/30 flex items-center justify-center">
                            <Activity className="w-5 h-5 text-green-400" />
                        </div>
                        <div>
                            <h1 className="text-xl font-bold">
                                <span className="text-green-400">VWAP</span>{" "}
                                <span className="text-white">Momentum</span>
                            </h1>
                            <p className="text-[10px] text-slate-500">
                                Combined MVRV Z-Score across top cryptocurrencies
                            </p>
                        </div>
                    </div>
                    <button
                        onClick={fetchData}
                        disabled={loading}
                        className="p-2 rounded-lg bg-white/5 border border-white/10 hover:bg-white/10 transition-all"
                    >
                        <RefreshCw className={`w-4 h-4 text-slate-400 ${loading ? "animate-spin" : ""}`} />
                    </button>
                </div>
            </motion.div>

            {/* Current Value Card */}
            {data && (
                <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.3, delay: 0.1 }}
                    className="glass-card p-4 mb-4"
                >
                    <div className="flex items-center justify-between">
                        <div>
                            <div className="text-[10px] uppercase tracking-wider text-slate-500 mb-1">
                                Current Z-Score
                            </div>
                            <div
                                className="text-3xl font-bold"
                                style={{ color: getZoneColor(data.current_z_score) }}
                            >
                                {data.current_z_score.toFixed(3)}σ
                            </div>
                        </div>
                        <div className="text-right">
                            <div
                                className="px-3 py-1.5 rounded-lg text-sm font-semibold"
                                style={{
                                    backgroundColor: `${getZoneColor(data.current_z_score)}20`,
                                    color: getZoneColor(data.current_z_score),
                                    border: `1px solid ${getZoneColor(data.current_z_score)}40`,
                                }}
                            >
                                {getZoneName(data.current_z_score)}
                            </div>
                            <div className="text-[10px] text-slate-500 mt-2">
                                {data.assets_analyzed} assets • {data.vwap_period}d VWAP
                            </div>
                        </div>
                    </div>
                </motion.div>
            )}

            {/* Zoom Controls REMOVED */}
            <div className="mb-3"></div>

            {/* Loading */}
            {loading && !data && (
                <div className="glass-card p-12 text-center">
                    <div className="animate-pulse text-2xl mb-2">📊</div>
                    <p className="text-slate-400 text-sm">Loading VWAP Momentum data...</p>
                    <p className="text-slate-500 text-xs mt-1">Analyzing ~50 cryptocurrencies</p>
                </div>
            )}

            {/* Error */}
            {error && (
                <div className="glass-card p-4 border-red-500/30 mb-4 text-sm">
                    <p className="text-red-400">Error: {error}</p>
                </div>
            )}

            {/* Main Chart - ChartInspect EXACT Style */}
            {data && chartData.length > 0 && (
                <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.3, delay: 0.2 }}
                    className="rounded-xl overflow-hidden border border-white/10 relative"
                    style={{ backgroundColor: "#0d0d0d" }}
                >
                    {/* AlphaNatt Watermark - subtle like ChartInspect */}
                    <div className="absolute inset-0 flex items-center justify-center pointer-events-none z-10">
                        <span className="text-[50px] font-bold text-white/[0.04] tracking-widest uppercase">
                            AlphaNatt
                        </span>
                    </div>

                    <div className="h-[500px]">
                        <ResponsiveContainer width="100%" height="100%">
                            <ComposedChart data={chartData} margin={{ top: 20, right: 70, bottom: 30, left: 50 }}>
                                <defs>
                                    {/* Dynamic gradient mapped to y-axis z-score values */}
                                    <linearGradient id="oscillatorGradient" x1="0" y1="0" x2="0" y2="1">
                                        {gradientStops.map((stop, i) => (
                                            <stop key={i} offset={stop.offset} stopColor={stop.color} stopOpacity={0.9} />
                                        ))}
                                    </linearGradient>
                                </defs>

                                {/* Zone bands in background - ChartInspect style */}
                                {/* Extreme Overbought zone (z > 3) - dark red band */}
                                <ReferenceArea
                                    yAxisId="left"
                                    y1={3}
                                    y2={zScoreDomain[1]}
                                    fill="#dc3545"
                                    fillOpacity={0.15}
                                />
                                {/* Overbought zone (2 < z < 3) - orange band */}
                                <ReferenceArea
                                    yAxisId="left"
                                    y1={2}
                                    y2={3}
                                    fill="#fd7e14"
                                    fillOpacity={0.1}
                                />
                                {/* Upper Neutral zone (0 < z < 2) - yellow band */}
                                <ReferenceArea
                                    yAxisId="left"
                                    y1={0}
                                    y2={2}
                                    fill="#ffc107"
                                    fillOpacity={0.08}
                                />
                                {/* Lower Neutral zone (-1 < z < 0) - light green band */}
                                <ReferenceArea
                                    yAxisId="left"
                                    y1={-1}
                                    y2={0}
                                    fill="#28a745"
                                    fillOpacity={0.1}
                                />
                                {/* Oversold zone (-2 < z < -1) - green band */}
                                <ReferenceArea
                                    yAxisId="left"
                                    y1={-2}
                                    y2={-1}
                                    fill="#198754"
                                    fillOpacity={0.12}
                                />
                                {/* Extreme Oversold zone (z < -2) - dark teal band */}
                                <ReferenceArea
                                    yAxisId="left"
                                    y1={zScoreDomain[0]}
                                    y2={-2}
                                    fill="#064e3b"
                                    fillOpacity={0.15}
                                />

                                {/* X-Axis - ChartInspect style dates */}
                                <XAxis
                                    dataKey="date"
                                    stroke="#666666"
                                    fontSize={10}
                                    tickFormatter={formatXAxisDate}
                                    interval={Math.floor(chartData.length / 12)}
                                    axisLine={{ stroke: "#333333" }}
                                    tickLine={{ stroke: "#333333" }}
                                    tick={{ fill: "#888888" }}
                                />

                                {/* Left Y-Axis - Z-Score (like ChartInspect) */}
                                <YAxis
                                    yAxisId="left"
                                    stroke="#666666"
                                    fontSize={10}
                                    domain={zScoreDomain}
                                    axisLine={{ stroke: "#333333" }}
                                    tickLine={{ stroke: "#333333" }}
                                    tick={{ fill: "#888888" }}
                                    tickFormatter={(v) => v.toFixed(1)}
                                    ticks={[-3, -2, -1, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10].filter(t => t >= zScoreDomain[0] && t <= zScoreDomain[1])}
                                />

                                {/* Right Y-Axis - BTC Price (like ChartInspect) */}
                                <YAxis
                                    yAxisId="right"
                                    orientation="right"
                                    stroke="#666666"
                                    fontSize={10}
                                    domain={["dataMin", "dataMax"]}
                                    scale="log"
                                    axisLine={{ stroke: "#333333" }}
                                    tickLine={{ stroke: "#333333" }}
                                    tick={{ fill: "#888888" }}
                                    tickFormatter={(v) => {
                                        if (v >= 1000) return `$${(v / 1000).toFixed(0)}K`;
                                        return `$${v.toFixed(0)}`;
                                    }}
                                />

                                <Tooltip content={<CustomTooltip />} />

                                {/* Horizontal reference lines at key levels - ChartInspect style */}
                                <ReferenceLine yAxisId="left" y={0} stroke="#555555" strokeWidth={1} strokeDasharray="3 3" />
                                <ReferenceLine yAxisId="left" y={3} stroke="#dc354580" strokeWidth={1} label={{ value: "Extreme Overbought", position: "insideTopLeft", fill: "#dc3545", fontSize: 9 }} />
                                <ReferenceLine yAxisId="left" y={-1} stroke="#19875480" strokeWidth={1} label={{ value: "Oversold", position: "insideBottomLeft", fill: "#198754", fontSize: 9 }} />
                                <ReferenceLine yAxisId="left" y={-2} stroke="#0f513280" strokeWidth={1} label={{ value: "Extreme Oversold", position: "insideBottomLeft", fill: "#0f5132", fontSize: 9 }} />

                                {/* Z-Score Oscillator - Gradient filled area (THE MAIN VISUAL) */}
                                <Area
                                    yAxisId="left"
                                    type="monotone"
                                    dataKey="zScore"
                                    stroke="none"
                                    fill="url(#oscillatorGradient)"
                                    fillOpacity={1}
                                    isAnimationActive={false}
                                    baseValue={zScoreDomain[0]}
                                />

                                {/* Thin white outline on the oscillator for definition */}
                                <Line
                                    yAxisId="left"
                                    type="monotone"
                                    dataKey="zScore"
                                    stroke="#ffffff"
                                    strokeWidth={1}
                                    strokeOpacity={0.5}
                                    dot={false}
                                    isAnimationActive={false}
                                />

                                {/* BTC Price Line - WHITE, on its own scale (logarithmic) */}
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

                    {/* Bottom Legend - ChartInspect style */}
                    <div className="flex items-center justify-center gap-6 py-2 bg-black/80 border-t border-white/5">
                        <div className="flex items-center gap-2">
                            <div className="w-3 h-3 rounded-sm" style={{ background: "linear-gradient(to bottom, #dc3545, #ffc107, #198754)" }}></div>
                            <span className="text-[10px] text-white/60">Weighted Z-Score</span>
                        </div>
                        <div className="flex items-center gap-2">
                            <div className="w-4 h-0.5 bg-white rounded"></div>
                            <span className="text-[10px] text-white/60">BTC Price</span>
                        </div>
                    </div>
                </motion.div>
            )}
        </div>
    );
}
