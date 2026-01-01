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

    const chartData = useMemo(() => {
        if (!data) return [];
        return data.data.map((point) => ({
            date: point.date,
            zScore: point.z_score,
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

    // Y-axis domain
    const zScoreDomain: [number, number] = useMemo(() => {
        if (!chartData.length) return [-3, 10];
        const values = chartData.map(d => d.zScore).filter(v => v != null);
        const max = Math.max(...values, 3);
        return [-3, Math.ceil(max) + 1];
    }, [chartData]);

    // Calculate gradient stops mapped to y-axis values (ChartInspect style)
    const gradientStops = useMemo(() => {
        const [yMin, yMax] = zScoreDomain;
        const range = yMax - yMin;

        // Convert y-value to percentage (0% = top = yMax, 100% = bottom = yMin)
        const yToPercent = (y: number) => Math.max(0, Math.min(100, ((yMax - y) / range) * 100));

        // ChartInspect gradient: red at top, transitions through orange/yellow/green to teal at bottom
        return [
            { offset: yToPercent(yMax), color: "#dc3545" },      // Top - red
            { offset: yToPercent(4), color: "#dc3545" },         // Still red at z=4
            { offset: yToPercent(3), color: "#e85d04" },         // Orange-red at z=3
            { offset: yToPercent(2), color: "#fd7e14" },         // Orange at z=2
            { offset: yToPercent(1), color: "#ffc107" },         // Yellow at z=1
            { offset: yToPercent(0), color: "#aaaa00" },         // Yellow-green at z=0
            { offset: yToPercent(-1), color: "#28a745" },        // Green at z=-1
            { offset: yToPercent(-2), color: "#198754" },        // Dark green at z=-2
            { offset: yToPercent(yMin), color: "#064e3b" },      // Teal at bottom
        ];
    }, [zScoreDomain]);

    const formatXAxisDate = (dateStr: string) => {
        const date = new Date(dateStr);
        const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
        return months[date.getMonth()];
    };

    return (
        <div className="p-3 lg:p-4 h-full flex flex-col">
            {/* Compact Header */}
            <motion.div
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.3 }}
                className="mb-2 flex-shrink-0"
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
                    className="glass-card p-2 mb-2 flex-shrink-0"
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
                <div className="glass-card p-8 text-center flex-1 flex items-center justify-center">
                    <div>
                        <div className="animate-pulse text-2xl mb-2">📊</div>
                        <p className="text-slate-400 text-sm">Loading VWAP Momentum data...</p>
                    </div>
                </div>
            )}

            {/* Error */}
            {error && (
                <div className="glass-card p-3 border-red-500/30 mb-2 text-sm flex-shrink-0">
                    <p className="text-red-400">Error: {error}</p>
                </div>
            )}

            {/* Main Chart - Takes remaining space */}
            {data && chartData.length > 0 && (
                <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.3, delay: 0.2 }}
                    className="rounded-xl overflow-hidden border border-white/10 relative flex-1 min-h-0"
                    style={{ backgroundColor: "#0d0d0d" }}
                >
                    {/* AlphaNatt Watermark */}
                    <div className="absolute inset-0 flex items-center justify-center pointer-events-none z-10">
                        <span className="text-[40px] font-bold text-white/[0.03] tracking-widest uppercase">
                            AlphaNatt
                        </span>
                    </div>

                    <div className="h-full w-full">
                        <ResponsiveContainer width="100%" height="100%">
                            <ComposedChart data={chartData} margin={{ top: 15, right: 60, bottom: 25, left: 45 }}>
                                <defs>
                                    <linearGradient id="oscillatorGradient" x1="0" y1="0" x2="0" y2="1">
                                        {gradientStops.map((stop, i) => (
                                            <stop key={i} offset={`${stop.offset}%`} stopColor={stop.color} stopOpacity={0.85} />
                                        ))}
                                    </linearGradient>
                                </defs>

                                <XAxis
                                    dataKey="date"
                                    stroke="#555"
                                    fontSize={9}
                                    tickFormatter={formatXAxisDate}
                                    interval={Math.floor(chartData.length / 14)}
                                    axisLine={{ stroke: "#333" }}
                                    tickLine={{ stroke: "#333" }}
                                    tick={{ fill: "#777" }}
                                />

                                <YAxis
                                    yAxisId="left"
                                    stroke="#555"
                                    fontSize={9}
                                    domain={zScoreDomain}
                                    axisLine={{ stroke: "#333" }}
                                    tickLine={{ stroke: "#333" }}
                                    tick={{ fill: "#777" }}
                                    tickFormatter={(v) => v.toFixed(0)}
                                />

                                <YAxis
                                    yAxisId="right"
                                    orientation="right"
                                    stroke="#555"
                                    fontSize={9}
                                    domain={["dataMin", "dataMax"]}
                                    scale="log"
                                    axisLine={{ stroke: "#333" }}
                                    tickLine={{ stroke: "#333" }}
                                    tick={{ fill: "#777" }}
                                    tickFormatter={(v) => v >= 1000 ? `$${(v / 1000).toFixed(0)}K` : `$${v.toFixed(0)}`}
                                />

                                <Tooltip content={<CustomTooltip />} />

                                {/* Subtle reference lines */}
                                <ReferenceLine yAxisId="left" y={0} stroke="#444" strokeWidth={1} strokeDasharray="3 3" />
                                <ReferenceLine yAxisId="left" y={3} stroke="#dc354540" strokeWidth={1} />
                                <ReferenceLine yAxisId="left" y={-1} stroke="#19875440" strokeWidth={1} />

                                {/* Z-Score Area with gradient fill */}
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

                                {/* Thin outline on oscillator */}
                                <Line
                                    yAxisId="left"
                                    type="monotone"
                                    dataKey="zScore"
                                    stroke="#ffffff"
                                    strokeWidth={0.8}
                                    strokeOpacity={0.4}
                                    dot={false}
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
        </div>
    );
}
