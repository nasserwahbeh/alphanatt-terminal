"use client";

import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { Layers, ArrowLeft, RefreshCw, TrendingUp, TrendingDown, Minus, Scale } from "lucide-react";
import Link from "next/link";
import {
    ComposedChart,
    Line,
    XAxis,
    YAxis,
    Tooltip,
    ResponsiveContainer,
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

    const API_URL = "https://alphanatt-terminal-production.up.railway.app";

    const fetchData = async () => {
        setLoading(true);
        try {
            const res = await fetch(`${API_URL}/api/composite-fair-value/data`);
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
            default: return "#a855f7";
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

    const CustomTooltip = ({ active, payload, label }: any) => {
        if (active && payload && payload.length) {
            const point = payload[0]?.payload;
            return (
                <div className="bg-slate-900/95 border border-white/10 rounded-lg p-3 backdrop-blur-sm">
                    <p className="text-xs text-slate-400 mb-1">{label}</p>
                    <p className="text-sm font-semibold text-white">
                        Price: ${point?.price?.toLocaleString()}
                    </p>
                    <p className="text-sm text-green-400">
                        Fair Value: ${point?.fair_value?.toLocaleString()}
                    </p>
                    {point?.z_score !== undefined && (
                        <p className="text-[10px] text-slate-500 mt-1">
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
                <div className="bg-slate-900/95 border border-white/10 rounded-lg p-2 backdrop-blur-sm">
                    <p className="text-xs text-slate-400">{label}</p>
                    <p className="text-xs text-white">
                        Price: ${point?.price?.toLocaleString()}
                    </p>
                    <p className="text-xs text-purple-400">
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
                    <Link
                        href="/"
                        className="inline-flex items-center gap-2 text-slate-500 hover:text-white transition-colors text-sm mb-3"
                    >
                        <ArrowLeft className="w-3 h-3" />
                        <span>Back to Terminal</span>
                    </Link>

                    <div className="flex items-center justify-between">
                        <div className="flex items-center gap-3">
                            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-purple-500/20 to-violet-500/20 border border-purple-500/30 flex items-center justify-center">
                                <Layers className="w-5 h-5 text-purple-400" />
                            </div>
                            <div>
                                <h1 className="text-2xl font-bold">
                                    <span className="text-purple-400">Bitcoin</span>{" "}
                                    <span className="text-white">Fair Value Model</span>
                                </h1>
                                <p className="text-xs text-slate-500">
                                    Composite model combining M2, S&P 500, and Gold indicators
                                </p>
                            </div>
                        </div>
                        <div className="flex items-center gap-3">
                            <div className="live-indicator text-xs px-3 py-1.5">
                                <div className="live-dot w-2 h-2" />
                                <span>Live Model</span>
                            </div>
                            <button
                                onClick={fetchData}
                                disabled={loading}
                                className="p-2 rounded-lg bg-white/5 border border-white/10 hover:bg-white/10 transition-all"
                            >
                                <RefreshCw className={`w-4 h-4 text-slate-400 ${loading ? "animate-spin" : ""}`} />
                            </button>
                        </div>
                    </div>
                </motion.div>

                {/* Description */}
                <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.4, delay: 0.05 }}
                    className="glass-card p-3 mb-4 text-xs text-slate-400 leading-relaxed"
                >
                    This model combines <span className="text-purple-400">M2 Money Supply</span>,{" "}
                    <span className="text-blue-400">S&P 500 (80-day lead)</span>, and{" "}
                    <span className="text-yellow-400">Gold</span> fair value models using <span className="text-purple-400">weighted averaging</span>.
                    Weights are based on each model&apos;s historical R² performance.
                </motion.div>

                {/* Loading/Error States */}
                {loading && !data && (
                    <div className="glass-card p-12 text-center">
                        <div className="animate-pulse text-2xl mb-2">📊</div>
                        <p className="text-slate-400 text-sm">Loading Composite Fair Value data...</p>
                    </div>
                )}

                {error && (
                    <div className="glass-card p-4 border-red-500/30 mb-4 text-sm">
                        <p className="text-red-400">Error: {error}</p>
                    </div>
                )}

                {/* Main Content */}
                {data && (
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
                                    <div className="text-[10px] uppercase tracking-wider text-slate-500 mb-0.5">
                                        Valuation Status
                                    </div>
                                    <div className="text-xl font-bold" style={{ color: getValuationColor(data.valuation) }}>
                                        {data.valuation}
                                    </div>
                                    <div className="text-xs text-slate-500">
                                        {deviation > 0 ? "+" : ""}{deviation.toFixed(1)}% from fair value
                                    </div>
                                </div>
                            </div>

                            {/* Price */}
                            <div className="col-span-2 glass-card p-4 text-center">
                                <div className="text-[10px] uppercase tracking-wider text-slate-500 mb-1">BTC Price</div>
                                <div className="text-lg font-bold text-white">
                                    ${data.current_price.toLocaleString()}
                                </div>
                            </div>

                            {/* Composite Fair Value */}
                            <div className="col-span-2 glass-card p-4 text-center border-purple-500/20">
                                <div className="text-[10px] uppercase tracking-wider text-slate-500 mb-1">Fair Value</div>
                                <div className="text-lg font-bold text-purple-400">
                                    ${data.composite_fair_value.toLocaleString()}
                                </div>
                            </div>

                            {/* Z-Score */}
                            <div className="col-span-2 glass-card p-4 text-center">
                                <div className="text-[10px] uppercase tracking-wider text-slate-500 mb-1">Z-Score</div>
                                <div className="text-lg font-bold" style={{ color: getValuationColor(data.valuation) }}>
                                    {data.z_score >= 0 ? "+" : ""}{data.z_score.toFixed(2)}
                                </div>
                            </div>

                            {/* Bands */}
                            <div className="col-span-2 glass-card p-4 text-center">
                                <div className="text-[10px] uppercase tracking-wider text-slate-500 mb-1">2σ Range</div>
                                <div className="text-xs">
                                    <span className="text-cyan-400">${(data.lower_band / 1000).toFixed(0)}k</span>
                                    <span className="text-slate-500 mx-1">—</span>
                                    <span className="text-pink-400">${(data.upper_band / 1000).toFixed(0)}k</span>
                                </div>
                            </div>
                        </div>

                        {/* Model Weights Section - Ultramodern */}
                        <motion.div
                            initial={{ opacity: 0, y: 10 }}
                            animate={{ opacity: 1, y: 0 }}
                            transition={{ duration: 0.4, delay: 0.15 }}
                            className="mb-3"
                        >
                            <h3 className="text-xs font-medium text-slate-500 uppercase tracking-wider mb-3 flex items-center gap-2">
                                <Scale className="w-3 h-3 text-purple-400" />
                                Model Weights
                            </h3>
                            <div className="grid grid-cols-3 gap-4">
                                {data.model_weights.map((model, idx) => {
                                    const colors = ["#a855f7", "#60a5fa", "#fbbf24"];
                                    const names = ["M2", "SPX", "GOLD"];
                                    return (
                                        <div
                                            key={model.name}
                                            className="relative group"
                                        >
                                            {/* Outer glow on hover */}
                                            <div
                                                className="absolute inset-0 rounded-2xl opacity-0 group-hover:opacity-100 transition-opacity duration-500 blur-xl"
                                                style={{ backgroundColor: colors[idx], opacity: 0.15 }}
                                            />

                                            {/* Main card */}
                                            <div
                                                className="relative rounded-2xl p-5 backdrop-blur-xl transition-all duration-300 group-hover:scale-[1.02]"
                                                style={{
                                                    background: `radial-gradient(ellipse at top, ${colors[idx]}08 0%, transparent 60%)`,
                                                    border: `1px solid ${colors[idx]}20`,
                                                }}
                                            >
                                                {/* Glowing orb */}
                                                <div
                                                    className="absolute top-3 right-3 w-2 h-2 rounded-full animate-pulse"
                                                    style={{
                                                        backgroundColor: colors[idx],
                                                        boxShadow: `0 0 10px ${colors[idx]}, 0 0 20px ${colors[idx]}60`
                                                    }}
                                                />

                                                {/* Weight percentage - hero element */}
                                                <div className="text-center mb-4">
                                                    <div
                                                        className="text-4xl font-black tracking-tight"
                                                        style={{
                                                            color: colors[idx],
                                                            textShadow: `0 0 30px ${colors[idx]}50`,
                                                        }}
                                                    >
                                                        {model.weight.toFixed(0)}%
                                                    </div>
                                                    <div className="text-[10px] text-slate-600 uppercase tracking-widest mt-1">
                                                        {names[idx]}
                                                    </div>
                                                </div>

                                                {/* Minimal progress arc */}
                                                <div className="relative h-1 rounded-full overflow-hidden mb-4" style={{ backgroundColor: `${colors[idx]}15` }}>
                                                    <motion.div
                                                        initial={{ width: 0 }}
                                                        animate={{ width: `${model.weight}%` }}
                                                        transition={{ duration: 1, ease: "easeOut", delay: 0.3 + idx * 0.1 }}
                                                        className="absolute inset-y-0 left-0 rounded-full"
                                                        style={{
                                                            background: `linear-gradient(90deg, ${colors[idx]}60, ${colors[idx]})`,
                                                            boxShadow: `0 0 8px ${colors[idx]}`
                                                        }}
                                                    />
                                                </div>

                                                {/* Stats row */}
                                                <div className="flex justify-between items-center text-[10px]">
                                                    <span className="text-slate-600">
                                                        R² <span className="text-slate-400 font-mono">{model.r2.toFixed(2)}</span>
                                                    </span>
                                                    <span style={{ color: colors[idx] }} className="font-semibold">
                                                        ${(model.fair_value / 1000).toFixed(0)}k
                                                    </span>
                                                </div>
                                            </div>
                                        </div>
                                    );
                                })}
                            </div>
                        </motion.div>

                        {/* Main Composite Chart */}
                        <div className="glass-card p-4 relative overflow-hidden">
                            <div className="absolute inset-0 flex items-center justify-center pointer-events-none z-0">
                                <span className="text-[60px] font-bold text-white/[0.02] tracking-wider">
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
                                </div>
                            </div>

                            <div className="h-[340px] relative z-10">
                                <ResponsiveContainer width="100%" height="100%">
                                    <ComposedChart data={data.chart_data}>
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
                                    </ComposedChart>
                                </ResponsiveContainer>
                            </div>
                        </div>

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
                                            <span className="text-xs text-slate-500">Lead: 0 days (Coincident)</span>
                                        </div>
                                        {/* Model metrics row */}
                                        <div className="grid grid-cols-4 gap-2 mb-3">
                                            <div className="p-2 rounded-lg bg-white/5 text-center">
                                                <div className="text-[9px] uppercase text-slate-500">Fair Value</div>
                                                <div className="text-xs font-bold text-purple-400">${(data.model_weights[0].fair_value / 1000).toFixed(0)}k</div>
                                            </div>
                                            <div className="p-2 rounded-lg bg-white/5 text-center">
                                                <div className="text-[9px] uppercase text-slate-500">Z-Score</div>
                                                <div className="text-xs font-bold text-white">{data.model_weights[0].z_score >= 0 ? "+" : ""}{data.model_weights[0].z_score.toFixed(2)}</div>
                                            </div>
                                            <div className="p-2 rounded-lg bg-white/5 text-center">
                                                <div className="text-[9px] uppercase text-slate-500">±1σ Range</div>
                                                <div className="text-[10px] text-slate-400">${(data.model_weights[0].lower_1 / 1000).toFixed(0)}k-${(data.model_weights[0].upper_1 / 1000).toFixed(0)}k</div>
                                            </div>
                                            <div className="p-2 rounded-lg bg-white/5 text-center">
                                                <div className="text-[9px] uppercase text-slate-500">±2σ Range</div>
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
                                            <span className="text-xs text-slate-500">Lead: 80 days (Projects Future)</span>
                                        </div>
                                        {/* Model metrics row */}
                                        <div className="grid grid-cols-4 gap-2 mb-3">
                                            <div className="p-2 rounded-lg bg-white/5 text-center">
                                                <div className="text-[9px] uppercase text-slate-500">Fair Value</div>
                                                <div className="text-xs font-bold text-blue-400">${(data.model_weights[1].fair_value / 1000).toFixed(0)}k</div>
                                            </div>
                                            <div className="p-2 rounded-lg bg-white/5 text-center">
                                                <div className="text-[9px] uppercase text-slate-500">Z-Score</div>
                                                <div className="text-xs font-bold text-white">{data.model_weights[1].z_score >= 0 ? "+" : ""}{data.model_weights[1].z_score.toFixed(2)}</div>
                                            </div>
                                            <div className="p-2 rounded-lg bg-white/5 text-center">
                                                <div className="text-[9px] uppercase text-slate-500">±1σ Range</div>
                                                <div className="text-[10px] text-slate-400">${(data.model_weights[1].lower_1 / 1000).toFixed(0)}k-${(data.model_weights[1].upper_1 / 1000).toFixed(0)}k</div>
                                            </div>
                                            <div className="p-2 rounded-lg bg-white/5 text-center">
                                                <div className="text-[9px] uppercase text-slate-500">±2σ Range</div>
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
                                                <span className="text-xs font-medium text-yellow-400">Gold (GLD) Model</span>
                                            </div>
                                            <span className="text-xs text-slate-500">Lead: 0 days (Coincident)</span>
                                        </div>
                                        {/* Model metrics row */}
                                        <div className="grid grid-cols-4 gap-2 mb-3">
                                            <div className="p-2 rounded-lg bg-white/5 text-center">
                                                <div className="text-[9px] uppercase text-slate-500">Fair Value</div>
                                                <div className="text-xs font-bold text-yellow-400">${(data.model_weights[2].fair_value / 1000).toFixed(0)}k</div>
                                            </div>
                                            <div className="p-2 rounded-lg bg-white/5 text-center">
                                                <div className="text-[9px] uppercase text-slate-500">Z-Score</div>
                                                <div className="text-xs font-bold text-white">{data.model_weights[2].z_score >= 0 ? "+" : ""}{data.model_weights[2].z_score.toFixed(2)}</div>
                                            </div>
                                            <div className="p-2 rounded-lg bg-white/5 text-center">
                                                <div className="text-[9px] uppercase text-slate-500">±1σ Range</div>
                                                <div className="text-[10px] text-slate-400">${(data.model_weights[2].lower_1 / 1000).toFixed(0)}k-${(data.model_weights[2].upper_1 / 1000).toFixed(0)}k</div>
                                            </div>
                                            <div className="p-2 rounded-lg bg-white/5 text-center">
                                                <div className="text-[9px] uppercase text-slate-500">±2σ Range</div>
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
                                <div className="text-[10px] text-slate-500">
                                    Price below lower band • Historically rare • Accumulation opportunity
                                </div>
                            </div>
                            <div className="glass-card p-3 border-purple-500/20">
                                <div className="flex items-center gap-2 mb-1">
                                    <Minus className="w-4 h-4 text-purple-400" />
                                    <span className="text-sm font-medium text-purple-400">Fair Value</span>
                                </div>
                                <div className="text-[10px] text-slate-500">
                                    Within bands • Matches model prediction • Normal conditions
                                </div>
                            </div>
                            <div className="glass-card p-3 border-pink-500/20">
                                <div className="flex items-center gap-2 mb-1">
                                    <TrendingUp className="w-4 h-4 text-pink-400" />
                                    <span className="text-sm font-medium text-pink-400">Overvalued</span>
                                </div>
                                <div className="text-[10px] text-slate-500">
                                    Price above upper band • Euphoria zone • Consider profit-taking
                                </div>
                            </div>
                        </div>
                    </motion.div>
                )}
            </div>
        </div>
    );
}
