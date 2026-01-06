"use client";

import { useEffect, useState, useMemo } from "react";
import { motion } from "framer-motion";
import { Layers, ArrowLeft, RefreshCw, TrendingUp, TrendingDown, Minus, Scale, Maximize2, Minimize2 } from "lucide-react";
import Link from "next/link";
import ChartGate from "@/components/ChartGate";
import { API_BASE_URL } from "@/config/api";
import {
    ComposedChart,
    Line,
    XAxis,
    YAxis,
    Tooltip,
    ResponsiveContainer,
    ReferenceArea,
} from "recharts";

interface ModelWeight {
    name: string;
    weight: number;
    r2: number;
    fair_value: number;
    z_score: number;
    upper_1: number;
    lower_1: number;
    upper_2: number;
    lower_2: number;
}

interface CompositeFairValueData {
    current_price: number;
    composite_fair_value: number;
    z_score: number;
    valuation: string;
    upper_band: number;
    lower_band: number;
    model_weights: ModelWeight[];
    chart_data: Array<{
        date: string;
        price: number;
        fair_value: number;
        upper: number;
        lower: number;
        upper_2: number;
        lower_2: number;
        z_score: number;
    }>;
    m2_chart_data: Array<{ date: string; price: number; fair_value: number; upper: number; lower: number; upper_2: number; lower_2: number }>;
    spx_chart_data: Array<{ date: string; price: number; fair_value: number; upper: number; lower: number; upper_2: number; lower_2: number }>;
    gold_chart_data: Array<{ date: string; price: number; fair_value: number; upper: number; lower: number; upper_2: number; lower_2: number }>;
    future_projections: Array<{ date: string; fair_value: number; upper_2: number; lower_2: number }>;
    last_updated: string;
}

export default function CompositeFairValuePage() {
    const [data, setData] = useState<CompositeFairValueData | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);
    const [isFullscreen, setIsFullscreen] = useState(false);

    // Zoom state
    const [refAreaLeft, setRefAreaLeft] = useState<string | null>(null);
    const [refAreaRight, setRefAreaRight] = useState<string | null>(null);
    const [zoomLeft, setZoomLeft] = useState<string | null>(null);
    const [zoomRight, setZoomRight] = useState<string | null>(null);

    const fetchData = async () => {
        setLoading(true);
        try {
            const res = await fetch(`${API_BASE_URL}/api/composite-fair-value/data`);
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

    const getValuationColor = (valuation: string) => {
        switch (valuation) {
            case "UNDERVALUED": return "#22d3ee";
            case "OVERVALUED": return "#ec4899";
            default: return "#52b788";
        }
    };

    const getValuationIcon = (valuation: string) => {
        switch (valuation) {
            case "UNDERVALUED": return <TrendingDown className="w-5 h-5" />;
            case "OVERVALUED": return <TrendingUp className="w-5 h-5" />;
            default: return <Minus className="w-5 h-5" />;
        }
    };

    const deviation = data ? ((data.current_price - data.composite_fair_value) / data.composite_fair_value * 100) : 0;

    // Zoomed data for main chart
    const zoomedData = useMemo(() => {
        if (!data?.chart_data || !zoomLeft || !zoomRight) return data?.chart_data || [];
        const leftIdx = data.chart_data.findIndex(d => d.date === zoomLeft);
        const rightIdx = data.chart_data.findIndex(d => d.date === zoomRight);
        if (leftIdx === -1 || rightIdx === -1) return data.chart_data;
        const start = Math.min(leftIdx, rightIdx);
        const end = Math.max(leftIdx, rightIdx);
        return data.chart_data.slice(start, end + 1);
    }, [data?.chart_data, zoomLeft, zoomRight]);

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
        if (refAreaLeft && refAreaRight && refAreaLeft !== refAreaRight && data?.chart_data) {
            const leftIdx = data.chart_data.findIndex(d => d.date === refAreaLeft);
            const rightIdx = data.chart_data.findIndex(d => d.date === refAreaRight);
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
            return (
                <div className="bg-black/95 border border-white/10 rounded-lg p-3 backdrop-blur-sm">
                    <p className="text-xs text-white mb-1">{label}</p>
                    <p className="text-sm font-semibold text-white">
                        Price: ${point?.price?.toLocaleString()}
                    </p>
                    <p className="text-sm text-[#52b788]">
                        Fair Value: ${point?.fair_value?.toLocaleString()}
                    </p>
                    {point?.z_score !== undefined && (
                        <p className="text-[10px] text-white mt-1">
                            Z-Score: {point?.z_score?.toFixed(2)}
                        </p>
                    )}
                </div>
            );
        }
        return null;
    };

    const SimpleTooltip = ({ active, payload, label }: any) => {
        if (active && payload && payload.length) {
            const point = payload[0]?.payload;
            return (
                <div className="bg-black/95 border border-white/10 rounded-lg p-2 backdrop-blur-sm">
                    <p className="text-xs text-white">{label}</p>
                    <p className="text-xs text-white">
                        Price: ${point?.price?.toLocaleString()}
                    </p>
                    <p className="text-xs text-[#52b788]">
                        FV: ${point?.fair_value?.toLocaleString()}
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

                {/* Loading/Error States */}
                {loading && !data && (
                    <div className="glass-card p-12 text-center">
                        <div className="animate-pulse text-2xl mb-2">📊</div>
                        <p className="text-white text-sm">Loading Composite Fair Value data...</p>
                    </div>
                )}

                {error && (
                    <div className="glass-card p-4 border-red-500/30 mb-4 text-sm">
                        <p className="text-red-400">Error: {error}</p>
                    </div>
                )}

                {/* Main Content - Wrapped in ChartGate */}
                {data && (
                    <ChartGate accessLevel="premium" chartName="Fair Value Model">
                        <motion.div
                            initial={{ opacity: 0, y: 10 }}
                            animate={{ opacity: 1, y: 0 }}
                            transition={{ duration: 0.4, delay: 0.1 }}
                            className="space-y-3"
                        >
                            {/* Top Row: Valuation Status + Metrics */}
                            <div className="grid grid-cols-12 gap-3">
                                {/* Valuation Badge */}
                                <div
                                    className="col-span-4 glass-card p-4 flex items-center gap-4"
                                    style={{
                                        borderColor: getValuationColor(data.valuation),
                                        boxShadow: `0 0 30px ${getValuationColor(data.valuation)}20`
                                    }}
                                >
                                    <div
                                        className="w-12 h-12 rounded-xl flex items-center justify-center"
                                        style={{ backgroundColor: `${getValuationColor(data.valuation)}20` }}
                                    >
                                        <span style={{ color: getValuationColor(data.valuation) }}>
                                            {getValuationIcon(data.valuation)}
                                        </span>
                                    </div>
                                    <div>
                                        <div className="text-[10px] uppercase tracking-wider text-white mb-0.5">
                                            Valuation Status
                                        </div>
                                        <div className="text-xl font-bold" style={{ color: getValuationColor(data.valuation) }}>
                                            {data.valuation}
                                        </div>
                                        <div className="text-xs text-white">
                                            {deviation > 0 ? "+" : ""}{deviation.toFixed(1)}% from fair value
                                        </div>
                                    </div>
                                </div>

                                {/* Price */}
                                <div className="col-span-2 glass-card p-4 text-center">
                                    <div className="text-[10px] uppercase tracking-wider text-white/60 mb-1">BTC Price</div>
                                    <div className="text-lg font-bold text-white">
                                        ${data.current_price.toLocaleString()}
                                    </div>
                                </div>

                                {/* Composite Fair Value */}
                                <div className="col-span-2 glass-card p-4 text-center border-purple-500/20">
                                    <div className="text-[10px] uppercase tracking-wider text-white/60 mb-1">Fair Value</div>
                                    <div className="text-lg font-bold text-purple-400">
                                        ${data.composite_fair_value.toLocaleString()}
                                    </div>
                                </div>

                                {/* Z-Score */}
                                <div className="col-span-2 glass-card p-4 text-center">
                                    <div className="text-[10px] uppercase tracking-wider text-white/60 mb-1">Z-Score</div>
                                    <div className="text-lg font-bold" style={{ color: getValuationColor(data.valuation) }}>
                                        {data.z_score >= 0 ? "+" : ""}{data.z_score.toFixed(2)}
                                    </div>
                                </div>

                                {/* Bands */}
                                <div className="col-span-2 glass-card p-4 text-center">
                                    <div className="text-[10px] uppercase tracking-wider text-white/60 mb-1">2σ Range</div>
                                    <div className="text-xs">
                                        <span className="text-cyan-400">${(data.lower_band / 1000).toFixed(0)}k</span>
                                        <span className="text-white/60 mx-1">—</span>
                                        <span className="text-pink-400">${(data.upper_band / 1000).toFixed(0)}k</span>
                                    </div>
                                </div>
                            </div>

                            {/* Main Composite Chart */}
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
                                            <h3 className="text-lg font-semibold text-white">Fair Value Chart</h3>
                                            <div className="flex items-center gap-4 text-xs">
                                                <div className="flex items-center gap-1">
                                                    <div className="w-4 h-0.5 bg-white" />
                                                    <span className="text-slate-400">BTC Price</span>
                                                </div>
                                                <div className="flex items-center gap-1">
                                                    <div className="w-4 h-0.5 bg-purple-500" />
                                                    <span className="text-slate-400">Fair Value</span>
                                                </div>
                                                <div className="flex items-center gap-1">
                                                    <div className="w-4 h-0.5 bg-pink-500/30" />
                                                    <span className="text-slate-400">±1σ</span>
                                                </div>
                                                <div className="flex items-center gap-1">
                                                    <div className="w-4 h-0.5 bg-pink-500/60" />
                                                    <span className="text-slate-400">±2σ</span>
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

                                    {/* Fullscreen Chart */}
                                    <div className="flex-1 p-4 relative" onDoubleClick={handleZoomReset}>
                                        <div className="absolute inset-0 flex items-center justify-center pointer-events-none z-0">
                                            <span className="text-[120px] font-bold text-white/[0.06] tracking-wider">
                                                AlphaNatt
                                            </span>
                                        </div>
                                        <ResponsiveContainer width="100%" height="100%">
                                            <ComposedChart
                                                data={zoomedData}
                                                onMouseDown={handleMouseDown}
                                                onMouseMove={handleMouseMove}
                                                onMouseUp={handleMouseUp}
                                            >
                                                <XAxis
                                                    dataKey="date"
                                                    stroke="#475569"
                                                    fontSize={12}
                                                    tickFormatter={(value) => value.slice(0, 7)}
                                                    interval="preserveStartEnd"
                                                />
                                                <YAxis
                                                    stroke="#475569"
                                                    fontSize={12}
                                                    scale="log"
                                                    domain={["auto", "auto"]}
                                                    tickFormatter={(value) => `$${(value / 1000).toFixed(0)}k`}
                                                />
                                                <Tooltip content={<CustomTooltip />} />
                                                <Line type="monotone" dataKey="upper_2" stroke="#ec4899" strokeWidth={1.5} strokeOpacity={0.6} strokeDasharray="4 4" dot={false} />
                                                <Line type="monotone" dataKey="lower_2" stroke="#22d3ee" strokeWidth={1.5} strokeOpacity={0.6} strokeDasharray="4 4" dot={false} />
                                                <Line type="monotone" dataKey="upper" stroke="#ec4899" strokeWidth={1} strokeOpacity={0.3} strokeDasharray="2 2" dot={false} />
                                                <Line type="monotone" dataKey="lower" stroke="#22d3ee" strokeWidth={1} strokeOpacity={0.3} strokeDasharray="2 2" dot={false} />
                                                <Line type="monotone" dataKey="fair_value" stroke="#a855f7" strokeWidth={2.5} dot={false} />
                                                <Line type="monotone" dataKey="price" stroke="#ffffff" strokeWidth={2.5} dot={false} />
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
                            )}

                            <div className="glass-card p-4 relative overflow-hidden">
                                <div className="absolute inset-0 flex items-center justify-center pointer-events-none z-0">
                                    <span className="text-[60px] font-bold text-white/[0.06] tracking-wider">
                                        AlphaNatt
                                    </span>
                                </div>

                                <div className="flex items-center justify-between mb-2">
                                    <h3 className="text-sm font-semibold text-white">Fair Value Chart</h3>
                                    <div className="flex items-center gap-4 text-[10px]">
                                        <div className="flex items-center gap-1">
                                            <div className="w-3 h-0.5 bg-white" />
                                            <span className="text-slate-400">BTC Price</span>
                                        </div>
                                        <div className="flex items-center gap-1">
                                            <div className="w-3 h-0.5 bg-purple-500" />
                                            <span className="text-slate-400">Fair Value</span>
                                        </div>
                                        <div className="flex items-center gap-1">
                                            <div className="w-3 h-0.5 bg-pink-500/30" />
                                            <span className="text-slate-400">±1σ</span>
                                        </div>
                                        <div className="flex items-center gap-1">
                                            <div className="w-3 h-0.5 bg-pink-500/60" />
                                            <span className="text-slate-400">±2σ</span>
                                        </div>
                                        {isZoomed && (
                                            <span className="text-[10px] text-cyan-400">
                                                Zoomed • Double-click to reset
                                            </span>
                                        )}
                                        <button
                                            onClick={() => setIsFullscreen(true)}
                                            className="p-1.5 rounded-lg bg-white/5 border border-white/10 hover:bg-white/10 hover:border-purple-500/30 transition-all ml-2"
                                            title="View Fullscreen"
                                        >
                                            <Maximize2 className="w-3.5 h-3.5 text-slate-400 hover:text-purple-400" />
                                        </button>
                                    </div>
                                </div>

                                <div className="h-[340px] relative z-10" onDoubleClick={handleZoomReset}>
                                    <ResponsiveContainer width="100%" height="100%">
                                        <ComposedChart
                                            data={zoomedData}
                                            onMouseDown={handleMouseDown}
                                            onMouseMove={handleMouseMove}
                                            onMouseUp={handleMouseUp}
                                        >
                                            <XAxis
                                                dataKey="date"
                                                stroke="#475569"
                                                fontSize={10}
                                                tickFormatter={(value) => value.slice(0, 4)}
                                                interval="preserveStartEnd"
                                            />
                                            <YAxis
                                                stroke="#475569"
                                                fontSize={10}
                                                scale="log"
                                                domain={["auto", "auto"]}
                                                tickFormatter={(value) => `$${(value / 1000).toFixed(0)}k`}
                                            />
                                            <Tooltip content={<CustomTooltip />} />

                                            {/* Upper 2σ band */}
                                            <Line type="monotone" dataKey="upper_2" stroke="#ec4899" strokeWidth={1} strokeOpacity={0.6} strokeDasharray="4 4" dot={false} />
                                            {/* Lower 2σ band */}
                                            <Line type="monotone" dataKey="lower_2" stroke="#22d3ee" strokeWidth={1} strokeOpacity={0.6} strokeDasharray="4 4" dot={false} />
                                            {/* Upper 1σ band */}
                                            <Line type="monotone" dataKey="upper" stroke="#ec4899" strokeWidth={1} strokeOpacity={0.3} strokeDasharray="2 2" dot={false} />
                                            {/* Lower 1σ band */}
                                            <Line type="monotone" dataKey="lower" stroke="#22d3ee" strokeWidth={1} strokeOpacity={0.3} strokeDasharray="2 2" dot={false} />
                                            {/* Fair Value */}
                                            <Line type="monotone" dataKey="fair_value" stroke="#a855f7" strokeWidth={2} dot={false} />
                                            {/* Actual Price */}
                                            <Line type="monotone" dataKey="price" stroke="#ffffff" strokeWidth={2} dot={false} />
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

                            {/* Model Weights - Ultramodern with Particles */}
                            <motion.div
                                initial={{ opacity: 0, y: 10 }}
                                animate={{ opacity: 1, y: 0 }}
                                transition={{ duration: 0.5, delay: 0.15 }}
                                className="relative"
                            >
                                {/* Section Container - Pure Black */}
                                <div
                                    className="rounded-2xl p-6 relative overflow-hidden"
                                    style={{
                                        background: '#000000',
                                        border: '1px solid rgba(255, 255, 255, 0.06)',
                                    }}
                                >
                                    {/* Floating Particles Animation */}
                                    <div className="absolute inset-0 pointer-events-none overflow-hidden">
                                        {[...Array(20)].map((_, i) => {
                                            const size = Math.random() * 2 + 1;
                                            const startX = Math.random() * 100;
                                            const duration = Math.random() * 8 + 6;
                                            const delay = Math.random() * 5;
                                            const opacity = Math.random() * 0.3 + 0.1;

                                            return (
                                                <motion.div
                                                    key={i}
                                                    className="absolute rounded-full"
                                                    style={{
                                                        width: size,
                                                        height: size,
                                                        left: `${startX}%`,
                                                        bottom: -10,
                                                        background: `rgba(255, 255, 255, ${opacity})`,
                                                        boxShadow: `0 0 ${size * 2}px rgba(255, 255, 255, ${opacity * 0.5})`,
                                                    }}
                                                    animate={{
                                                        y: [0, -300],
                                                        opacity: [0, opacity, opacity, 0],
                                                        x: [0, Math.random() * 20 - 10],
                                                    }}
                                                    transition={{
                                                        duration: duration,
                                                        delay: delay,
                                                        repeat: Infinity,
                                                        ease: "linear",
                                                    }}
                                                />
                                            );
                                        })}
                                    </div>

                                    {/* Header */}
                                    <motion.div
                                        initial={{ opacity: 0, y: -10 }}
                                        animate={{ opacity: 1, y: 0 }}
                                        transition={{ duration: 0.4, delay: 0.2 }}
                                        className="flex items-center justify-center gap-3 mb-6 relative z-10"
                                    >
                                        <div
                                            className="h-[1px] w-16"
                                            style={{ background: 'linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.2))' }}
                                        />
                                        <div className="flex items-center gap-2">
                                            <Scale className="w-4 h-4 text-white/40" />
                                            <h3
                                                className="text-sm font-medium uppercase tracking-[0.2em] text-white/70"
                                            >
                                                Model Weights
                                            </h3>
                                        </div>
                                        <div
                                            className="h-[1px] w-16"
                                            style={{ background: 'linear-gradient(90deg, rgba(255, 255, 255, 0.2), transparent)' }}
                                        />
                                    </motion.div>

                                    {/* Weights Grid */}
                                    <div className="grid grid-cols-3 gap-4 relative z-10">
                                        {data.model_weights.map((model, idx) => {
                                            const colors = ["#a855f7", "#60a5fa", "#fbbf24"];
                                            const glowColors = ["rgba(168, 85, 247, 0.4)", "rgba(96, 165, 250, 0.4)", "rgba(251, 191, 36, 0.4)"];
                                            const names = ["M2", "SPX", "GOLD"];
                                            const fullNames = ["M2 Money Supply", "S&P 500 Index", "Gold (GC=F)"];
                                            const percentage = model.weight;

                                            return (
                                                <motion.div
                                                    key={model.name}
                                                    initial={{ opacity: 0, scale: 0.95 }}
                                                    animate={{ opacity: 1, scale: 1 }}
                                                    transition={{ duration: 0.5, delay: 0.25 + idx * 0.1 }}
                                                    className="group relative"
                                                >
                                                    {/* Card - Pure Black */}
                                                    <div
                                                        className="relative p-5 rounded-2xl transition-all duration-500 cursor-default overflow-hidden"
                                                        style={{
                                                            background: '#000000',
                                                            border: `1px solid ${colors[idx]}15`,
                                                        }}
                                                    >
                                                        {/* Hover glow effect */}
                                                        <div
                                                            className="absolute inset-0 opacity-0 group-hover:opacity-100 transition-opacity duration-500 pointer-events-none"
                                                            style={{
                                                                background: `radial-gradient(circle at center, ${glowColors[idx]} 0%, transparent 70%)`,
                                                            }}
                                                        />

                                                        {/* Animated border glow on hover */}
                                                        <div
                                                            className="absolute inset-0 rounded-2xl opacity-0 group-hover:opacity-100 transition-all duration-500"
                                                            style={{
                                                                boxShadow: `inset 0 0 15px ${glowColors[idx]}, 0 0 30px ${glowColors[idx]}40`
                                                            }}
                                                        />

                                                        {/* Content */}
                                                        <div className="relative z-10 text-center">
                                                            {/* Circular progress ring */}
                                                            <div className="relative w-24 h-24 mx-auto mb-3">
                                                                {/* Background ring */}
                                                                <svg className="w-24 h-24 -rotate-90 absolute">
                                                                    <circle
                                                                        cx="48"
                                                                        cy="48"
                                                                        r="40"
                                                                        stroke="rgba(255,255,255,0.03)"
                                                                        strokeWidth="4"
                                                                        fill="none"
                                                                    />
                                                                </svg>
                                                                {/* Progress ring */}
                                                                <svg className="w-24 h-24 -rotate-90 absolute">
                                                                    <motion.circle
                                                                        cx="48"
                                                                        cy="48"
                                                                        r="40"
                                                                        stroke={`url(#gradient-${idx})`}
                                                                        strokeWidth="4"
                                                                        fill="none"
                                                                        strokeLinecap="round"
                                                                        initial={{ strokeDasharray: "0 251.2" }}
                                                                        animate={{ strokeDasharray: `${percentage * 2.512} 251.2` }}
                                                                        transition={{ duration: 1.2, delay: 0.3 + idx * 0.15, ease: "easeOut" }}
                                                                        style={{
                                                                            filter: `drop-shadow(0 0 8px ${colors[idx]})`
                                                                        }}
                                                                    />
                                                                    <defs>
                                                                        <linearGradient id={`gradient-${idx}`} x1="0%" y1="0%" x2="100%" y2="0%">
                                                                            <stop offset="0%" stopColor={colors[idx]} stopOpacity="0.6" />
                                                                            <stop offset="100%" stopColor={colors[idx]} stopOpacity="1" />
                                                                        </linearGradient>
                                                                    </defs>
                                                                </svg>
                                                                {/* Center percentage */}
                                                                <div className="absolute inset-0 flex items-center justify-center">
                                                                    <motion.div
                                                                        initial={{ opacity: 0, scale: 0.5 }}
                                                                        animate={{ opacity: 1, scale: 1 }}
                                                                        transition={{ duration: 0.5, delay: 0.5 + idx * 0.1 }}
                                                                    >
                                                                        <span
                                                                            className="text-3xl font-light tracking-tight"
                                                                            style={{
                                                                                color: colors[idx],
                                                                                textShadow: `0 0 25px ${glowColors[idx]}`
                                                                            }}
                                                                        >
                                                                            {percentage.toFixed(0)}
                                                                        </span>
                                                                        <span
                                                                            className="text-lg opacity-60"
                                                                            style={{ color: colors[idx] }}
                                                                        >
                                                                            %
                                                                        </span>
                                                                    </motion.div>
                                                                </div>
                                                            </div>

                                                            {/* Label */}
                                                            <div
                                                                className="text-xs font-semibold uppercase tracking-[0.15em] mb-1"
                                                                style={{ color: colors[idx] }}
                                                            >
                                                                {names[idx]}
                                                            </div>
                                                            <div className="text-[10px] text-white/30 group-hover:text-white/50 transition-colors">
                                                                {fullNames[idx]}
                                                            </div>
                                                        </div>
                                                    </div>
                                                </motion.div>
                                            );
                                        })}
                                    </div>
                                </div>
                            </motion.div>

                            {/* Individual Model Charts - Stacked */}
                            <motion.div
                                initial={{ opacity: 0, y: 10 }}
                                animate={{ opacity: 1, y: 0 }}
                                transition={{ duration: 0.4, delay: 0.2 }}
                            >
                                <h3 className="text-sm font-semibold text-white mb-3">Individual Model Fair Values</h3>
                                <div className="space-y-3">
                                    {/* M2 Model */}
                                    {data.model_weights[0] && (
                                        <div className="glass-card p-4 border-purple-500/20">
                                            <div className="flex items-center justify-between mb-3">
                                                <div className="flex items-center gap-2">
                                                    <div className="w-2 h-2 rounded-full bg-purple-500" />
                                                    <span className="text-xs font-medium text-purple-400">M2 Money Supply Model</span>
                                                </div>
                                                <span className="text-xs text-white/60">Lead: 0 days (Coincident)</span>
                                            </div>
                                            {/* Model metrics row */}
                                            <div className="grid grid-cols-4 gap-2 mb-3">
                                                <div className="p-2 rounded-lg bg-white/5 text-center">
                                                    <div className="text-[9px] uppercase text-white/60">Fair Value</div>
                                                    <div className="text-xs font-bold text-purple-400">${(data.model_weights[0].fair_value / 1000).toFixed(0)}k</div>
                                                </div>
                                                <div className="p-2 rounded-lg bg-white/5 text-center">
                                                    <div className="text-[9px] uppercase text-white/60">Z-Score</div>
                                                    <div className="text-xs font-bold text-white">{data.model_weights[0].z_score >= 0 ? "+" : ""}{data.model_weights[0].z_score.toFixed(2)}</div>
                                                </div>
                                                <div className="p-2 rounded-lg bg-white/5 text-center">
                                                    <div className="text-[9px] uppercase text-white/60">±1σ Range</div>
                                                    <div className="text-[10px] text-slate-400">${(data.model_weights[0].lower_1 / 1000).toFixed(0)}k-${(data.model_weights[0].upper_1 / 1000).toFixed(0)}k</div>
                                                </div>
                                                <div className="p-2 rounded-lg bg-white/5 text-center">
                                                    <div className="text-[9px] uppercase text-white/60">±2σ Range</div>
                                                    <div className="text-[10px] text-slate-400">${(data.model_weights[0].lower_2 / 1000).toFixed(0)}k-${(data.model_weights[0].upper_2 / 1000).toFixed(0)}k</div>
                                                </div>
                                            </div>
                                            <div className="h-[160px]">
                                                <ResponsiveContainer width="100%" height="100%">
                                                    <ComposedChart data={data.m2_chart_data}>
                                                        <XAxis dataKey="date" stroke="#475569" fontSize={9} tickFormatter={(value) => value.slice(0, 4)} interval="preserveStartEnd" />
                                                        <YAxis stroke="#475569" fontSize={9} scale="log" domain={["auto", "auto"]} tickFormatter={(value) => `$${(value / 1000).toFixed(0)}k`} />
                                                        <Tooltip content={<SimpleTooltip />} />
                                                        <Line type="monotone" dataKey="upper_2" stroke="#ec4899" strokeWidth={1} strokeOpacity={0.4} strokeDasharray="3 3" dot={false} />
                                                        <Line type="monotone" dataKey="lower_2" stroke="#22d3ee" strokeWidth={1} strokeOpacity={0.4} strokeDasharray="3 3" dot={false} />
                                                        <Line type="monotone" dataKey="upper" stroke="#ec4899" strokeWidth={1} strokeOpacity={0.2} dot={false} />
                                                        <Line type="monotone" dataKey="lower" stroke="#22d3ee" strokeWidth={1} strokeOpacity={0.2} dot={false} />
                                                        <Line type="monotone" dataKey="fair_value" stroke="#a855f7" strokeWidth={1.5} dot={false} />
                                                        <Line type="monotone" dataKey="price" stroke="#ffffff" strokeWidth={1.5} strokeOpacity={0.5} dot={false} />
                                                    </ComposedChart>
                                                </ResponsiveContainer>
                                            </div>
                                        </div>
                                    )}

                                    {/* SPX Model */}
                                    {data.model_weights[1] && (
                                        <div className="glass-card p-4 border-blue-500/20">
                                            <div className="flex items-center justify-between mb-3">
                                                <div className="flex items-center gap-2">
                                                    <div className="w-2 h-2 rounded-full bg-blue-500" />
                                                    <span className="text-xs font-medium text-blue-400">S&P 500 Model</span>
                                                </div>
                                                <span className="text-xs text-white/60">Lead: 80 days (Projects Future)</span>
                                            </div>
                                            {/* Model metrics row */}
                                            <div className="grid grid-cols-4 gap-2 mb-3">
                                                <div className="p-2 rounded-lg bg-white/5 text-center">
                                                    <div className="text-[9px] uppercase text-white/60">Fair Value</div>
                                                    <div className="text-xs font-bold text-blue-400">${(data.model_weights[1].fair_value / 1000).toFixed(0)}k</div>
                                                </div>
                                                <div className="p-2 rounded-lg bg-white/5 text-center">
                                                    <div className="text-[9px] uppercase text-white/60">Z-Score</div>
                                                    <div className="text-xs font-bold text-white">{data.model_weights[1].z_score >= 0 ? "+" : ""}{data.model_weights[1].z_score.toFixed(2)}</div>
                                                </div>
                                                <div className="p-2 rounded-lg bg-white/5 text-center">
                                                    <div className="text-[9px] uppercase text-white/60">±1σ Range</div>
                                                    <div className="text-[10px] text-slate-400">${(data.model_weights[1].lower_1 / 1000).toFixed(0)}k-${(data.model_weights[1].upper_1 / 1000).toFixed(0)}k</div>
                                                </div>
                                                <div className="p-2 rounded-lg bg-white/5 text-center">
                                                    <div className="text-[9px] uppercase text-white/60">±2σ Range</div>
                                                    <div className="text-[10px] text-slate-400">${(data.model_weights[1].lower_2 / 1000).toFixed(0)}k-${(data.model_weights[1].upper_2 / 1000).toFixed(0)}k</div>
                                                </div>
                                            </div>
                                            <div className="h-[160px]">
                                                <ResponsiveContainer width="100%" height="100%">
                                                    <ComposedChart data={data.spx_chart_data}>
                                                        <XAxis dataKey="date" stroke="#475569" fontSize={9} tickFormatter={(value) => value.slice(0, 4)} interval="preserveStartEnd" />
                                                        <YAxis stroke="#475569" fontSize={9} scale="log" domain={["auto", "auto"]} tickFormatter={(value) => `$${(value / 1000).toFixed(0)}k`} />
                                                        <Tooltip content={<SimpleTooltip />} />
                                                        <Line type="monotone" dataKey="upper_2" stroke="#ec4899" strokeWidth={1} strokeOpacity={0.4} strokeDasharray="3 3" dot={false} />
                                                        <Line type="monotone" dataKey="lower_2" stroke="#22d3ee" strokeWidth={1} strokeOpacity={0.4} strokeDasharray="3 3" dot={false} />
                                                        <Line type="monotone" dataKey="upper" stroke="#ec4899" strokeWidth={1} strokeOpacity={0.2} dot={false} />
                                                        <Line type="monotone" dataKey="lower" stroke="#22d3ee" strokeWidth={1} strokeOpacity={0.2} dot={false} />
                                                        <Line type="monotone" dataKey="fair_value" stroke="#3b82f6" strokeWidth={1.5} dot={false} />
                                                        <Line type="monotone" dataKey="price" stroke="#ffffff" strokeWidth={1.5} strokeOpacity={0.5} dot={false} />
                                                    </ComposedChart>
                                                </ResponsiveContainer>
                                            </div>
                                        </div>
                                    )}

                                    {/* Gold Model */}
                                    {data.model_weights[2] && (
                                        <div className="glass-card p-4 border-yellow-500/20">
                                            <div className="flex items-center justify-between mb-3">
                                                <div className="flex items-center gap-2">
                                                    <div className="w-2 h-2 rounded-full bg-yellow-500" />
                                                    <span className="text-xs font-medium text-yellow-400">Gold (GC=F) Model</span>
                                                </div>
                                                <span className="text-xs text-white/60">Lead: 0 days (Coincident)</span>
                                            </div>
                                            {/* Model metrics row */}
                                            <div className="grid grid-cols-4 gap-2 mb-3">
                                                <div className="p-2 rounded-lg bg-white/5 text-center">
                                                    <div className="text-[9px] uppercase text-white/60">Fair Value</div>
                                                    <div className="text-xs font-bold text-yellow-400">${(data.model_weights[2].fair_value / 1000).toFixed(0)}k</div>
                                                </div>
                                                <div className="p-2 rounded-lg bg-white/5 text-center">
                                                    <div className="text-[9px] uppercase text-white/60">Z-Score</div>
                                                    <div className="text-xs font-bold text-white">{data.model_weights[2].z_score >= 0 ? "+" : ""}{data.model_weights[2].z_score.toFixed(2)}</div>
                                                </div>
                                                <div className="p-2 rounded-lg bg-white/5 text-center">
                                                    <div className="text-[9px] uppercase text-white/60">±1σ Range</div>
                                                    <div className="text-[10px] text-slate-400">${(data.model_weights[2].lower_1 / 1000).toFixed(0)}k-${(data.model_weights[2].upper_1 / 1000).toFixed(0)}k</div>
                                                </div>
                                                <div className="p-2 rounded-lg bg-white/5 text-center">
                                                    <div className="text-[9px] uppercase text-white/60">±2σ Range</div>
                                                    <div className="text-[10px] text-slate-400">${(data.model_weights[2].lower_2 / 1000).toFixed(0)}k-${(data.model_weights[2].upper_2 / 1000).toFixed(0)}k</div>
                                                </div>
                                            </div>
                                            <div className="h-[160px]">
                                                <ResponsiveContainer width="100%" height="100%">
                                                    <ComposedChart data={data.gold_chart_data}>
                                                        <XAxis dataKey="date" stroke="#475569" fontSize={9} tickFormatter={(value) => value.slice(0, 4)} interval="preserveStartEnd" />
                                                        <YAxis stroke="#475569" fontSize={9} scale="log" domain={["auto", "auto"]} tickFormatter={(value) => `$${(value / 1000).toFixed(0)}k`} />
                                                        <Tooltip content={<SimpleTooltip />} />
                                                        <Line type="monotone" dataKey="upper_2" stroke="#ec4899" strokeWidth={1} strokeOpacity={0.4} strokeDasharray="3 3" dot={false} />
                                                        <Line type="monotone" dataKey="lower_2" stroke="#22d3ee" strokeWidth={1} strokeOpacity={0.4} strokeDasharray="3 3" dot={false} />
                                                        <Line type="monotone" dataKey="upper" stroke="#ec4899" strokeWidth={1} strokeOpacity={0.2} dot={false} />
                                                        <Line type="monotone" dataKey="lower" stroke="#22d3ee" strokeWidth={1} strokeOpacity={0.2} dot={false} />
                                                        <Line type="monotone" dataKey="fair_value" stroke="#eab308" strokeWidth={1.5} dot={false} />
                                                        <Line type="monotone" dataKey="price" stroke="#ffffff" strokeWidth={1.5} strokeOpacity={0.5} dot={false} />
                                                    </ComposedChart>
                                                </ResponsiveContainer>
                                            </div>
                                        </div>
                                    )}
                                </div>
                            </motion.div>

                            {/* Interpretation */}
                            <div className="grid grid-cols-3 gap-3">
                                <div className="glass-card p-3 border-cyan-500/20">
                                    <div className="flex items-center gap-2 mb-1">
                                        <TrendingDown className="w-4 h-4 text-cyan-400" />
                                        <span className="text-sm font-medium text-cyan-400">Undervalued</span>
                                    </div>
                                    <div className="text-[10px] text-white/60">
                                        Price below lower band • Historically rare • Accumulation opportunity
                                    </div>
                                </div>
                                <div className="glass-card p-3 border-purple-500/20">
                                    <div className="flex items-center gap-2 mb-1">
                                        <Minus className="w-4 h-4 text-purple-400" />
                                        <span className="text-sm font-medium text-purple-400">Fair Value</span>
                                    </div>
                                    <div className="text-[10px] text-white/60">
                                        Within bands • Matches model prediction • Normal conditions
                                    </div>
                                </div>
                                <div className="glass-card p-3 border-pink-500/20">
                                    <div className="flex items-center gap-2 mb-1">
                                        <TrendingUp className="w-4 h-4 text-pink-400" />
                                        <span className="text-sm font-medium text-pink-400">Overvalued</span>
                                    </div>
                                    <div className="text-[10px] text-white/60">
                                        Price above upper band • Euphoria zone • Consider profit-taking
                                    </div>
                                </div>
                            </div>

                            {/* Description Section */}
                            <motion.div
                                initial={{ opacity: 0, y: 10 }}
                                animate={{ opacity: 1, y: 0 }}
                                transition={{ duration: 0.4, delay: 0.25 }}
                                className="p-4 rounded-xl border border-white/10 bg-black/30"
                            >
                                <h3 className="text-sm font-semibold text-white mb-2">Composite Fair Value Model Explained</h3>
                                <p className="text-xs text-slate-400 mb-3">
                                    This model combines three independent fair value approaches using weighted averaging. Weights are dynamically adjusted
                                    based on each model&apos;s recent predictive performance, updated daily.
                                </p>

                                <h4 className="text-xs font-semibold text-white/80 mb-1">Component Models:</h4>
                                <ul className="text-[11px] space-y-1 mb-3">
                                    <li><span className="text-purple-400">M2 Money Supply:</span> <span className="text-slate-400">Bitcoin as a monetary asset tracking global liquidity</span></li>
                                    <li><span className="text-blue-400">S&P 500:</span> <span className="text-slate-400">Bitcoin correlation with risk assets and equity markets</span></li>
                                    <li><span className="text-yellow-400">Gold:</span> <span className="text-slate-400">Bitcoin as digital gold and store of value</span></li>
                                </ul>

                                <h4 className="text-xs font-semibold text-white/80 mb-1">Key Features:</h4>
                                <ul className="text-[11px] text-slate-400 space-y-1">
                                    <li>Dynamic weighting based on model performance</li>
                                    <li>±1σ and ±2σ confidence bands for uncertainty</li>
                                    <li>Z-score for standardized valuation assessment</li>
                                    <li>Daily updates at UTC close</li>
                                </ul>
                            </motion.div>
                        </motion.div>
                    </ChartGate>
                )}
            </div>
        </div>
    );
}
