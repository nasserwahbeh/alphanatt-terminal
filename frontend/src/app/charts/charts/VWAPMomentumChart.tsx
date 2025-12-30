"use client";

import { useEffect, useState, useMemo } from "react";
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
    assets_analyzed: int;
    vwap_period: number;
    last_updated: string;
}

// ChartInspect-matching zone colors
const ZONE_COLORS = {
    extremeOversold: "#22c55e",  // Green
    oversold: "#84cc16",         // Yellow-green  
    neutral: "#a3a329",          // Olive/Yellow
    overbought: "#f97316",       // Orange
    extremeOverbought: "#dc2626" // Red
};

export default function VWAPMomentumChart() {
    const [data, setData] = useState<VWAPMomentumData | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);
    const [zoomLevel, setZoomLevel] = useState<number>(365);

    const ZOOM_LEVELS = [90, 180, 365, 0];

    const API_URL = "https://alphanatt-terminal-production.up.railway.app";

    const fetchData = async () => {
        setLoading(true);
        try {
            const res = await fetch(`${API_URL}/api/vwap-momentum/data?days=${zoomLevel === 0 ? 730 : zoomLevel}`);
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
    }, [zoomLevel]);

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

    const handleZoomIn = () => {
        const currentIdx = ZOOM_LEVELS.indexOf(zoomLevel);
        if (currentIdx > 0) {
            setZoomLevel(ZOOM_LEVELS[currentIdx - 1]);
        }
    };

    const handleZoomOut = () => {
        const currentIdx = ZOOM_LEVELS.indexOf(zoomLevel);
        if (currentIdx < ZOOM_LEVELS.length - 1) {
            setZoomLevel(ZOOM_LEVELS[currentIdx + 1]);
        }
    };

    const getZoomLabel = () => {
        if (zoomLevel === 0) return "All";
        return `${zoomLevel}D`;
    };

    const CustomTooltip = ({ active, payload, label }: any) => {
        if (active && payload && payload.length) {
            const zScore = payload.find((p: any) => p.dataKey === "zScore")?.value;
            const price = payload.find((p: any) => p.dataKey === "price")?.value;
            const color = getZoneColor(zScore || 0);

            return (
                <div className="bg-black/90 border border-white/20 rounded-lg p-3 backdrop-blur-sm">
                    <p className="text-[10px] text-white/60 mb-2">{label}</p>
                    <div className="space-y-1">
                        <div className="flex items-center justify-between gap-4">
                            <span className="text-xs text-white/60">Z-Score:</span>
                            <span className="text-sm font-bold" style={{ color }}>
                                {zScore?.toFixed(3)}σ
                            </span>
                        </div>
                        {price && (
                            <div className="flex items-center justify-between gap-4">
                                <span className="text-xs text-white/60">BTC Price:</span>
                                <span className="text-sm font-semibold text-amber-400">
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

    // Calculate Y-axis domain 
    const yDomain = useMemo((): [number, number] => {
        if (!chartData.length) return [-3, 4];
        const values = chartData.map(d => d.zScore).filter(v => v != null);
        const min = Math.min(...values, -3);
        const max = Math.max(...values, 3);
        return [Math.floor(min) - 0.5, Math.ceil(max) + 0.5];
    }, [chartData]);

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
                                style={{ color: data.zone_color }}
                            >
                                {data.current_z_score.toFixed(3)}σ
                            </div>
                        </div>
                        <div className="text-right">
                            <div
                                className="px-3 py-1.5 rounded-lg text-sm font-semibold"
                                style={{
                                    backgroundColor: `${data.zone_color}20`,
                                    color: data.zone_color,
                                    border: `1px solid ${data.zone_color}40`,
                                }}
                            >
                                {data.current_zone}
                            </div>
                            <div className="text-[10px] text-slate-500 mt-2">
                                {data.assets_analyzed} assets • {data.vwap_period}d VWAP
                            </div>
                        </div>
                    </div>
                </motion.div>
            )}

            {/* Zoom Controls */}
            <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                transition={{ duration: 0.3 }}
                className="flex items-center justify-end gap-2 mb-3"
            >
                <span className="text-[10px] text-slate-500 uppercase tracking-wider">Range:</span>
                <div className="flex items-center gap-1 bg-white/5 rounded-lg p-0.5 border border-white/10">
                    <button
                        onClick={handleZoomIn}
                        disabled={zoomLevel === ZOOM_LEVELS[0]}
                        className="p-1.5 rounded hover:bg-white/10 transition-all disabled:opacity-30"
                    >
                        <ZoomIn className="w-3.5 h-3.5 text-slate-400" />
                    </button>
                    <span className="text-xs font-medium text-slate-300 min-w-[36px] text-center">
                        {getZoomLabel()}
                    </span>
                    <button
                        onClick={handleZoomOut}
                        disabled={zoomLevel === ZOOM_LEVELS[ZOOM_LEVELS.length - 1]}
                        className="p-1.5 rounded hover:bg-white/10 transition-all disabled:opacity-30"
                    >
                        <ZoomOut className="w-3.5 h-3.5 text-slate-400" />
                    </button>
                </div>
                <div className="flex gap-1">
                    {ZOOM_LEVELS.map((level) => (
                        <button
                            key={level}
                            onClick={() => setZoomLevel(level)}
                            className={`px-2 py-1 text-[10px] rounded transition-all ${zoomLevel === level
                                    ? "bg-green-500/30 text-green-400 border border-green-500/50"
                                    : "bg-white/5 text-slate-500 border border-white/10 hover:bg-white/10"
                                }`}
                        >
                            {level === 0 ? "All" : `${level}D`}
                        </button>
                    ))}
                </div>
            </motion.div>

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

            {/* Main Chart - ChartInspect Style with Horizontal Zone Bands */}
            {data && chartData.length > 0 && (
                <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.3, delay: 0.2 }}
                    className="rounded-xl overflow-hidden border border-white/10"
                    style={{ backgroundColor: "#0a0a0a" }}
                >
                    <div className="h-[450px]">
                        <ResponsiveContainer width="100%" height="100%">
                            <ComposedChart data={chartData} margin={{ top: 20, right: 60, bottom: 20, left: 60 }}>
                                <defs>
                                    {/* Y-axis mapped gradient for area fill */}
                                    <linearGradient id="zScoreAreaFill" x1="0" y1="0" x2="0" y2="1">
                                        <stop offset="0%" stopColor={ZONE_COLORS.extremeOverbought} stopOpacity={0.9} />
                                        <stop offset="25%" stopColor={ZONE_COLORS.overbought} stopOpacity={0.85} />
                                        <stop offset="45%" stopColor={ZONE_COLORS.neutral} stopOpacity={0.8} />
                                        <stop offset="65%" stopColor={ZONE_COLORS.oversold} stopOpacity={0.85} />
                                        <stop offset="100%" stopColor={ZONE_COLORS.extremeOversold} stopOpacity={0.9} />
                                    </linearGradient>
                                </defs>

                                {/* HORIZONTAL ZONE BANDS - Background stripes */}
                                <ReferenceArea
                                    yAxisId="left"
                                    y1={yDomain[1]}
                                    y2={2}
                                    fill={ZONE_COLORS.extremeOverbought}
                                    fillOpacity={0.4}
                                />
                                <ReferenceArea
                                    yAxisId="left"
                                    y1={2}
                                    y2={1}
                                    fill={ZONE_COLORS.overbought}
                                    fillOpacity={0.4}
                                />
                                <ReferenceArea
                                    yAxisId="left"
                                    y1={1}
                                    y2={-1}
                                    fill={ZONE_COLORS.neutral}
                                    fillOpacity={0.35}
                                />
                                <ReferenceArea
                                    yAxisId="left"
                                    y1={-1}
                                    y2={-2}
                                    fill={ZONE_COLORS.oversold}
                                    fillOpacity={0.4}
                                />
                                <ReferenceArea
                                    yAxisId="left"
                                    y1={-2}
                                    y2={yDomain[0]}
                                    fill={ZONE_COLORS.extremeOversold}
                                    fillOpacity={0.4}
                                />

                                <XAxis
                                    dataKey="date"
                                    stroke="#ffffff30"
                                    fontSize={9}
                                    tickFormatter={(v) => {
                                        const parts = v.split("-");
                                        return `${parts[1]}-${parts[2]}`;
                                    }}
                                    interval="preserveStartEnd"
                                    axisLine={{ stroke: "#ffffff15" }}
                                    tickLine={{ stroke: "#ffffff15" }}
                                    tick={{ fill: "#ffffff60" }}
                                />
                                <YAxis
                                    yAxisId="left"
                                    stroke="#ffffff30"
                                    fontSize={10}
                                    domain={yDomain}
                                    axisLine={{ stroke: "#ffffff15" }}
                                    tickLine={{ stroke: "#ffffff15" }}
                                    tick={{ fill: "#ffffff80" }}
                                    tickFormatter={(v) => `${v.toFixed(1)}σ`}
                                />
                                <YAxis
                                    yAxisId="right"
                                    orientation="right"
                                    stroke="#ffffff30"
                                    fontSize={9}
                                    domain={["dataMin", "dataMax"]}
                                    axisLine={{ stroke: "#ffffff15" }}
                                    tickLine={{ stroke: "#ffffff15" }}
                                    tick={{ fill: "#f59e0b" }}
                                    tickFormatter={(v) => `$${(v / 1000).toFixed(0)}k`}
                                />
                                <Tooltip content={<CustomTooltip />} />

                                {/* Reference lines for zone boundaries */}
                                <ReferenceLine yAxisId="left" y={0} stroke="#ffffff50" strokeWidth={1} />
                                <ReferenceLine yAxisId="left" y={1} stroke="#ffffff30" strokeDasharray="4 4" />
                                <ReferenceLine yAxisId="left" y={-1} stroke="#ffffff30" strokeDasharray="4 4" />
                                <ReferenceLine yAxisId="left" y={2} stroke="#ffffff30" strokeDasharray="4 4" />
                                <ReferenceLine yAxisId="left" y={-2} stroke="#ffffff30" strokeDasharray="4 4" />

                                {/* Z-Score Area Fill - fills down to bottom with zone colors */}
                                <Area
                                    yAxisId="left"
                                    type="monotone"
                                    dataKey="zScore"
                                    stroke="none"
                                    fill="url(#zScoreAreaFill)"
                                    fillOpacity={1}
                                    isAnimationActive={false}
                                />

                                {/* Z-Score Line (white) - on top */}
                                <Line
                                    yAxisId="left"
                                    type="monotone"
                                    dataKey="zScore"
                                    stroke="#ffffff"
                                    strokeWidth={2}
                                    dot={false}
                                    isAnimationActive={false}
                                />

                                {/* BTC Price Line (amber/gold) */}
                                <Line
                                    yAxisId="right"
                                    type="monotone"
                                    dataKey="price"
                                    stroke="#f59e0b"
                                    strokeWidth={1.5}
                                    dot={false}
                                    connectNulls
                                    isAnimationActive={false}
                                />
                            </ComposedChart>
                        </ResponsiveContainer>
                    </div>

                    {/* Legend */}
                    <div className="flex items-center justify-center gap-8 py-3 bg-black/60 border-t border-white/10">
                        <div className="flex items-center gap-2">
                            <div className="w-4 h-0.5 bg-white rounded"></div>
                            <span className="text-[11px] text-white/70">Z-Score</span>
                        </div>
                        <div className="flex items-center gap-2">
                            <div className="w-4 h-0.5 bg-amber-400 rounded"></div>
                            <span className="text-[11px] text-white/70">BTC Price</span>
                        </div>
                    </div>
                </motion.div>
            )}

            {/* Zone Legend - Matching ChartInspect exactly */}
            {data && (
                <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.3, delay: 0.3 }}
                    className="glass-card p-4 mt-4"
                >
                    <h3 className="text-sm font-semibold text-white mb-3">Z-Score Zones</h3>
                    <div className="grid grid-cols-5 gap-2">
                        {[
                            { label: "Extreme Oversold", range: "< -2σ", color: ZONE_COLORS.extremeOversold },
                            { label: "Oversold", range: "-2σ to -1σ", color: ZONE_COLORS.oversold },
                            { label: "Neutral", range: "-1σ to 1σ", color: ZONE_COLORS.neutral },
                            { label: "Overbought", range: "1σ to 2σ", color: ZONE_COLORS.overbought },
                            { label: "Extreme Overbought", range: "> 2σ", color: ZONE_COLORS.extremeOverbought },
                        ].map((zone) => (
                            <div
                                key={zone.label}
                                className="text-center p-3 rounded-lg"
                                style={{ backgroundColor: zone.color }}
                            >
                                <div className="text-[10px] font-bold text-white drop-shadow-md">
                                    {zone.label}
                                </div>
                                <div className="text-[9px] text-white/80 mt-0.5">{zone.range}</div>
                            </div>
                        ))}
                    </div>
                </motion.div>
            )}
        </div>
    );
}
