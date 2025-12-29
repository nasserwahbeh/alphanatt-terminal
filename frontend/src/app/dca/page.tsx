"use client";

import { useEffect, useState, useMemo } from "react";
import { motion } from "framer-motion";
import { Coins, ArrowLeft, RefreshCw, TrendingDown, TrendingUp, Minus } from "lucide-react";
import Link from "next/link";
import ChartGate from "@/components/ChartGate";
import {
    ComposedChart,
    Line,
    Area,
    XAxis,
    YAxis,
    Tooltip,
    ResponsiveContainer,
    ReferenceLine,
} from "recharts";

interface DCASignal {
    zscore: number;
    label: string;
    signal_type: string;
    color: string;
}

interface DCAData {
    current_price: number;
    confirmed_date: string;
    signal: DCASignal;
    zscore_history: Array<{ date: string; zscore: number; price: number }>;
    last_updated: string;
}

export default function DCAPage() {
    const [data, setData] = useState<DCAData | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);

    const API_URL = "https://alphanatt-terminal-production.up.railway.app";

    const fetchData = async () => {
        setLoading(true);
        try {
            const res = await fetch(`${API_URL}/api/dca/data`);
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

    const getSignalIcon = (signal_type: string) => {
        switch (signal_type) {
            case "BUY":
                return <TrendingDown className="w-5 h-5" />;
            case "SELL":
                return <TrendingUp className="w-5 h-5" />;
            default:
                return <Minus className="w-5 h-5" />;
        }
    };

    // Get the latest Z-score from the history to ensure consistency
    const currentZScore = data?.zscore_history?.length
        ? data.zscore_history[data.zscore_history.length - 1].zscore
        : data?.signal.zscore || 0;

    // Filter out flat data at start (where zscore is 0 or near 0 for extended periods)
    const filteredHistory = useMemo(() => {
        if (!data?.zscore_history) return [];
        // Find first index where zscore is non-zero (not flat)
        const firstNonFlatIdx = data.zscore_history.findIndex((d, i) => {
            if (Math.abs(d.zscore) > 0.1) return true;
            // Check if next 5 values are also flat
            const nextFive = data.zscore_history.slice(i, i + 5);
            return nextFive.some(x => Math.abs(x.zscore) > 0.1);
        });
        return firstNonFlatIdx > 0 ? data.zscore_history.slice(firstNonFlatIdx) : data.zscore_history;
    }, [data?.zscore_history]);

    const CustomTooltip = ({ active, payload, label }: any) => {
        if (active && payload && payload.length) {
            const point = payload[0]?.payload;
            const z = point?.zscore || 0;
            const color = z <= -1.5 ? "#22d3ee" : z >= 1.5 ? "#f97316" : "#64748b";
            return (
                <div className="bg-slate-900/95 border border-white/10 rounded-lg p-3 backdrop-blur-sm">
                    <p className="text-xs text-slate-400 mb-1">{label}</p>
                    <p className="text-sm font-semibold" style={{ color }}>
                        Z-Score: {z.toFixed(2)}
                    </p>
                    <p className="text-sm text-slate-400">
                        Price: ${point?.price?.toLocaleString()}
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
                            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-amber-500/20 to-orange-500/20 border border-amber-500/30 flex items-center justify-center">
                                <Coins className="w-5 h-5 text-amber-400" />
                            </div>
                            <div>
                                <h1 className="text-2xl font-bold">
                                    <span className="text-amber-400">Bitcoin</span>{" "}
                                    <span className="text-white">DCA Engine</span>
                                </h1>
                                <p className="text-xs text-slate-500">
                                    Multi-system valuation with ML-optimized DCA periods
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
                    <span className="text-slate-300 font-medium">How it works:</span>{" "}
                    The DCA Engine combines multiple valuation models (Rainbow Chart, Power Law, Realized Price bands) into a composite Z-score.
                    When Z &lt; -1.5, Bitcoin is statistically undervalued — optimal for DCA buying.
                    When Z &gt; 1.5, it&apos;s overvalued — consider reducing exposure.
                    The signal uses the <span className="text-amber-400">confirmed daily close</span> to avoid intraday noise.
                </motion.div>

                {/* Loading/Error */}
                {loading && !data && (
                    <div className="glass-card p-12 text-center">
                        <div className="animate-pulse text-2xl mb-2">📊</div>
                        <p className="text-slate-400 text-sm">Loading DCA data...</p>
                    </div>
                )}

                {error && (
                    <div className="glass-card p-4 border-red-500/30 mb-4 text-sm">
                        <p className="text-red-400">Error: {error}</p>
                    </div>
                )}

                {/* Main Content - Wrapped in ChartGate */}
                {data && (
                    <ChartGate accessLevel="premium" chartName="DCA Engine">
                        <motion.div
                            initial={{ opacity: 0, y: 10 }}
                            animate={{ opacity: 1, y: 0 }}
                            transition={{ duration: 0.4, delay: 0.1 }}
                            className="space-y-3"
                        >
                            {/* Top Row: Signal Card + Price */}
                            <div className="grid grid-cols-12 gap-3">
                                {/* Signal Card - Large */}
                                <div
                                    className="col-span-5 glass-card p-4 flex items-center gap-4"
                                    style={{
                                        borderColor: data.signal.color,
                                        boxShadow: `0 0 30px ${data.signal.color}20`
                                    }}
                                >
                                    <div
                                        className="w-14 h-14 rounded-xl flex items-center justify-center"
                                        style={{ backgroundColor: `${data.signal.color}20` }}
                                    >
                                        <span style={{ color: data.signal.color }}>
                                            {getSignalIcon(data.signal.signal_type)}
                                        </span>
                                    </div>
                                    <div>
                                        <div className="text-[10px] uppercase tracking-wider text-slate-500 mb-0.5">
                                            Signal
                                        </div>
                                        <div className="text-xl font-bold" style={{ color: data.signal.color }}>
                                            {data.signal.label}
                                        </div>
                                        <div className="text-xs text-slate-500">
                                            {data.signal.signal_type === "BUY" ? "Accumulate BTC" :
                                                data.signal.signal_type === "SELL" ? "Consider reducing" : "Hold position"}
                                        </div>
                                    </div>
                                </div>

                                {/* Z-Score - Using latest from history */}
                                <div
                                    className="col-span-3 glass-card p-4 text-center"
                                    style={{
                                        borderColor: data.signal.color,
                                    }}
                                >
                                    <div className="text-[10px] uppercase tracking-wider text-slate-500 mb-1">Composite Z-Score</div>
                                    <div className="text-3xl font-bold" style={{ color: data.signal.color }}>
                                        {currentZScore.toFixed(2)}
                                    </div>
                                    <div className="text-[10px] text-slate-500 mt-0.5">
                                        Confirmed {data.confirmed_date}
                                    </div>
                                </div>

                                {/* BTC Price */}
                                <div className="col-span-4 glass-card p-4 text-center">
                                    <div className="text-[10px] uppercase tracking-wider text-slate-500 mb-1">BTC Price</div>
                                    <div className="text-2xl font-bold text-white">
                                        ${data.current_price.toLocaleString()}
                                    </div>
                                    <div className="text-[10px] text-slate-500 mt-0.5">Confirmed Close</div>
                                </div>
                            </div>

                            {/* Z-Score Chart */}
                            <div className="glass-card p-4 relative overflow-hidden">
                                <div className="absolute inset-0 flex items-center justify-center pointer-events-none z-0">
                                    <span className="text-[60px] font-bold text-white/[0.02] tracking-wider">
                                        AlphaNatt
                                    </span>
                                </div>

                                <div className="flex items-center justify-between mb-2">
                                    <h3 className="text-sm font-semibold text-white">Z-Score History</h3>
                                    <div className="flex items-center gap-3 text-[10px]">
                                        <div className="flex items-center gap-1">
                                            <div className="w-2 h-2 rounded-full bg-cyan-400" />
                                            <span className="text-slate-400">Undervalued (&lt;-1.5)</span>
                                        </div>
                                        <div className="flex items-center gap-1">
                                            <div className="w-2 h-2 rounded-full bg-orange-400" />
                                            <span className="text-slate-400">Overvalued (&gt;1.5)</span>
                                        </div>
                                        <div className="flex items-center gap-1">
                                            <div className="w-6 h-0.5 bg-amber-500/40" />
                                            <span className="text-slate-400">BTC Price</span>
                                        </div>
                                    </div>
                                </div>

                                <div className="h-[280px] relative z-10">
                                    <ResponsiveContainer width="100%" height="100%">
                                        <ComposedChart data={filteredHistory}>
                                            <defs>
                                                <linearGradient id="zscoreGradientUp" x1="0" y1="0" x2="0" y2="1">
                                                    <stop offset="5%" stopColor="#f97316" stopOpacity={0.3} />
                                                    <stop offset="95%" stopColor="#f97316" stopOpacity={0} />
                                                </linearGradient>
                                                <linearGradient id="zscoreGradientDown" x1="0" y1="1" x2="0" y2="0">
                                                    <stop offset="5%" stopColor="#22d3ee" stopOpacity={0.3} />
                                                    <stop offset="95%" stopColor="#22d3ee" stopOpacity={0} />
                                                </linearGradient>
                                            </defs>
                                            <XAxis
                                                dataKey="date"
                                                stroke="#475569"
                                                fontSize={10}
                                                tickFormatter={(value) => value.slice(5, 10)}
                                                interval="preserveStartEnd"
                                            />
                                            <YAxis
                                                yAxisId="left"
                                                stroke="#475569"
                                                fontSize={10}
                                                domain={[-3, 3]}
                                                ticks={[-3, -1.5, 0, 1.5, 3]}
                                            />
                                            <YAxis
                                                yAxisId="right"
                                                orientation="right"
                                                stroke="#78716c"
                                                fontSize={9}
                                                tickFormatter={(value) => `$${(value / 1000).toFixed(0)}k`}
                                                domain={["dataMin", "dataMax"]}
                                                axisLine={false}
                                                tickLine={false}
                                                width={45}
                                            />
                                            <Tooltip content={<CustomTooltip />} />

                                            {/* Reference zones */}
                                            <ReferenceLine yAxisId="left" y={1.5} stroke="#f97316" strokeDasharray="3 3" strokeOpacity={0.5} />
                                            <ReferenceLine yAxisId="left" y={0} stroke="#475569" strokeDasharray="3 3" />
                                            <ReferenceLine yAxisId="left" y={-1.5} stroke="#22d3ee" strokeDasharray="3 3" strokeOpacity={0.5} />

                                            {/* BTC Price overlay - subtle */}
                                            <Line
                                                yAxisId="right"
                                                type="monotone"
                                                dataKey="price"
                                                stroke="#f59e0b"
                                                strokeWidth={1}
                                                strokeOpacity={0.35}
                                                dot={false}
                                            />

                                            {/* Fill area */}
                                            <Area
                                                yAxisId="left"
                                                type="monotone"
                                                dataKey="zscore"
                                                stroke="none"
                                                fill="url(#zscoreGradientDown)"
                                            />

                                            {/* Main line */}
                                            <Line
                                                yAxisId="left"
                                                type="monotone"
                                                dataKey="zscore"
                                                stroke="#ffffff"
                                                strokeWidth={1.5}
                                                dot={false}
                                            />
                                        </ComposedChart>
                                    </ResponsiveContainer>
                                </div>
                            </div>

                            {/* Zone Explanation */}
                            <div className="grid grid-cols-3 gap-3">
                                <div className="glass-card p-3 border-cyan-500/20">
                                    <div className="flex items-center gap-2 mb-1">
                                        <TrendingDown className="w-4 h-4 text-cyan-400" />
                                        <span className="text-sm font-medium text-cyan-400">Undervalued</span>
                                    </div>
                                    <div className="text-[10px] text-slate-500">
                                        Z-Score &lt; -1.5 • Statistically cheap • Optimal DCA zone
                                    </div>
                                </div>
                                <div className="glass-card p-3 border-slate-600/20">
                                    <div className="flex items-center gap-2 mb-1">
                                        <Minus className="w-4 h-4 text-slate-400" />
                                        <span className="text-sm font-medium text-slate-400">Fair Value</span>
                                    </div>
                                    <div className="text-[10px] text-slate-500">
                                        -1.5 &lt; Z &lt; 1.5 • Normal range • Hold or regular DCA
                                    </div>
                                </div>
                                <div className="glass-card p-3 border-orange-500/20">
                                    <div className="flex items-center gap-2 mb-1">
                                        <TrendingUp className="w-4 h-4 text-orange-400" />
                                        <span className="text-sm font-medium text-orange-400">Overvalued</span>
                                    </div>
                                    <div className="text-[10px] text-slate-500">
                                        Z-Score &gt; 1.5 • Statistically expensive • Consider taking profits
                                    </div>
                                </div>
                            </div>
                        </motion.div>
                    </ChartGate>
                )}
            </div>
        </div>
    );
}
