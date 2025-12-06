"use client";

import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { Scale, ArrowLeft, RefreshCw, TrendingUp, TrendingDown, Minus } from "lucide-react";
import Link from "next/link";
import {
    ComposedChart,
    Line,
    XAxis,
    YAxis,
    Tooltip,
    ResponsiveContainer,
    Area,
    ReferenceLine,
} from "recharts";

interface FairValueData {
    current_price: number;
    fair_value: number;
    z_score: number;
    valuation: string;
    upper_band: number;
    lower_band: number;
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
    last_updated: string;
}

export default function FairValuePage() {
    const [data, setData] = useState<FairValueData | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);

    const API_URL = "https://alphanatt-terminal-production.up.railway.app";

    const fetchData = async () => {
        setLoading(true);
        try {
            const res = await fetch(`${API_URL}/api/fair-value/data`);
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
            case "UNDERVALUED":
                return "#22d3ee";  // Cyan
            case "OVERVALUED":
                return "#ec4899";  // Pink/Magenta
            default:
                return "#a855f7";  // Purple for fair value
        }
    };

    const getValuationIcon = (valuation: string) => {
        switch (valuation) {
            case "UNDERVALUED":
                return <TrendingDown className="w-5 h-5" />;
            case "OVERVALUED":
                return <TrendingUp className="w-5 h-5" />;
            default:
                return <Minus className="w-5 h-5" />;
        }
    };

    const deviation = data ? ((data.current_price - data.fair_value) / data.fair_value * 100) : 0;

    const CustomTooltip = ({ active, payload, label }: any) => {
        if (active && payload && payload.length) {
            const point = payload[0]?.payload;
            return (
                <div className="bg-slate-900/95 border border-white/10 rounded-lg p-3 backdrop-blur-sm">
                    <p className="text-xs text-slate-400 mb-1">{label}</p>
                    <p className="text-sm font-semibold text-white">
                        Price: ${point?.price?.toLocaleString()}
                    </p>
                    <p className="text-sm text-purple-400">
                        Fair Value: ${point?.fair_value?.toLocaleString()}
                    </p>
                    <p className="text-[10px] text-slate-500 mt-1">
                        Z-Score: {point?.z_score?.toFixed(2)}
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
                            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-purple-500/20 to-pink-500/20 border border-purple-500/30 flex items-center justify-center">
                                <Scale className="w-5 h-5 text-purple-400" />
                            </div>
                            <div>
                                <h1 className="text-2xl font-bold">
                                    <span className="text-purple-400">Bitcoin</span>{" "}
                                    <span className="text-white">Fair Value Model</span>
                                </h1>
                                <p className="text-xs text-slate-500">
                                    M2 Money Supply polynomial regression with confidence bands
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
                    This model regresses Bitcoin&apos;s price against <span className="text-purple-400">global M2 money supply</span> using
                    polynomial fitting. The bands represent 1σ and 2σ deviations. Price above the upper band suggests overvaluation;
                    below the lower band suggests undervaluation relative to monetary expansion.
                </motion.div>

                {/* Loading/Error */}
                {loading && !data && (
                    <div className="glass-card p-12 text-center">
                        <div className="animate-pulse text-2xl mb-2">📊</div>
                        <p className="text-slate-400 text-sm">Loading Fair Value data...</p>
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
                            {/* Valuation Badge - Large */}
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

                            {/* Fair Value */}
                            <div className="col-span-2 glass-card p-4 text-center border-purple-500/20">
                                <div className="text-[10px] uppercase tracking-wider text-slate-500 mb-1">Fair Value</div>
                                <div className="text-lg font-bold text-purple-400">
                                    ${data.fair_value.toLocaleString()}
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

                        {/* Chart */}
                        <div className="glass-card p-4 relative overflow-hidden">
                            <div className="absolute inset-0 flex items-center justify-center pointer-events-none z-0">
                                <span className="text-[60px] font-bold text-white/[0.02] tracking-wider">
                                    AlphaNatt
                                </span>
                            </div>

                            {/* Legend */}
                            <div className="flex items-center justify-between mb-2">
                                <h3 className="text-sm font-semibold text-white">Price vs Model</h3>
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
                                        <defs>
                                            <linearGradient id="fairValueBand" x1="0" y1="0" x2="0" y2="1">
                                                <stop offset="0%" stopColor="#ec4899" stopOpacity={0.1} />
                                                <stop offset="50%" stopColor="#a855f7" stopOpacity={0.05} />
                                                <stop offset="100%" stopColor="#22d3ee" stopOpacity={0.1} />
                                            </linearGradient>
                                        </defs>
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
                                        <Line
                                            type="monotone"
                                            dataKey="upper_2"
                                            stroke="#ec4899"
                                            strokeWidth={1}
                                            strokeOpacity={0.6}
                                            strokeDasharray="4 4"
                                            dot={false}
                                        />

                                        {/* Lower 2σ band */}
                                        <Line
                                            type="monotone"
                                            dataKey="lower_2"
                                            stroke="#22d3ee"
                                            strokeWidth={1}
                                            strokeOpacity={0.6}
                                            strokeDasharray="4 4"
                                            dot={false}
                                        />

                                        {/* Upper 1σ band */}
                                        <Line
                                            type="monotone"
                                            dataKey="upper"
                                            stroke="#ec4899"
                                            strokeWidth={1}
                                            strokeOpacity={0.3}
                                            strokeDasharray="2 2"
                                            dot={false}
                                        />

                                        {/* Lower 1σ band */}
                                        <Line
                                            type="monotone"
                                            dataKey="lower"
                                            stroke="#22d3ee"
                                            strokeWidth={1}
                                            strokeOpacity={0.3}
                                            strokeDasharray="2 2"
                                            dot={false}
                                        />

                                        {/* Fair Value */}
                                        <Line
                                            type="monotone"
                                            dataKey="fair_value"
                                            stroke="#a855f7"
                                            strokeWidth={2}
                                            dot={false}
                                        />

                                        {/* Actual Price */}
                                        <Line
                                            type="monotone"
                                            dataKey="price"
                                            stroke="#ffffff"
                                            strokeWidth={2}
                                            dot={false}
                                        />
                                    </ComposedChart>
                                </ResponsiveContainer>
                            </div>
                        </div>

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
                                    Within bands • Matches M2 expansion • Normal conditions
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
