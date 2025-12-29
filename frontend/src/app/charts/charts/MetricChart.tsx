"use client";

import { useEffect, useState, useMemo } from "react";
import { motion } from "framer-motion";
import { BarChart3, RefreshCw, TrendingUp, TrendingDown, Bitcoin } from "lucide-react";
import ChartGate from "@/components/ChartGate";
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

interface MetricDataPoint {
    date: string;
    value: number;
}

interface PriceDataPoint {
    date: string;
    price: number;
}

interface MetricData {
    metric_id: string;
    metric_name: string;
    description: string;
    current_value: number | null;
    current_price: number | null;
    data: MetricDataPoint[];
    price_history: PriceDataPoint[];
    interpretation: { bullish: string; bearish: string };
    last_updated: string;
}

interface MetricChartProps {
    metricId: string;
    color?: string;
    refLines?: number[];
}

const API_URL = "https://alphanatt-terminal-production.up.railway.app";

const TIMEFRAMES = [
    { label: "All", value: "all" },
    { label: "1Y", value: "1y" },
    { label: "6M", value: "6m" },
    { label: "3M", value: "3m" },
    { label: "1M", value: "1m" },
];

export default function MetricChart({ metricId, color = "#22d3ee", refLines = [] }: MetricChartProps) {
    const [data, setData] = useState<MetricData | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);
    const [timeframe, setTimeframe] = useState("1y");
    const [showPrice, setShowPrice] = useState(true);

    const fetchData = async (tf: string = timeframe) => {
        setLoading(true);
        try {
            const res = await fetch(`${API_URL}/api/metrics/${metricId}?timeframe=${tf}`);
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
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [metricId]);

    useEffect(() => {
        if (data) fetchData(timeframe);
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [timeframe]);

    // Merge metric data with price data
    const chartData = useMemo(() => {
        if (!data?.data) return [];

        // Create a map of prices by date
        const priceMap = new Map<string, number>();
        if (data.price_history) {
            data.price_history.forEach(p => priceMap.set(p.date, p.price));
        }

        return data.data.map(d => ({
            date: d.date,
            value: d.value,
            price: priceMap.get(d.date) || null,
        }));
    }, [data]);

    const CustomTooltip = ({ active, payload, label }: any) => {
        if (active && payload && payload.length) {
            const metricValue = payload.find((p: any) => p.dataKey === "value");
            const priceValue = payload.find((p: any) => p.dataKey === "price");
            return (
                <div className="bg-slate-900/95 border border-white/10 rounded-lg p-3 backdrop-blur-sm">
                    <p className="text-[10px] text-slate-400 mb-1">{label}</p>
                    <p className="text-sm font-semibold" style={{ color }}>
                        {data?.metric_name}: {metricValue?.value?.toFixed(4)}
                    </p>
                    {priceValue?.value && (
                        <p className="text-sm font-semibold text-amber-400">
                            BTC: ${priceValue.value.toLocaleString()}
                        </p>
                    )}
                </div>
            );
        }
        return null;
    };

    if (loading && !data) {
        return (
            <div className="p-4 lg:p-6">
                <div className="glass-card p-12 text-center">
                    <div className="animate-pulse text-2xl mb-2">📊</div>
                    <p className="text-slate-400 text-sm">Loading {metricId} data...</p>
                </div>
            </div>
        );
    }

    if (error) {
        return (
            <div className="p-4 lg:p-6">
                <div className="glass-card p-4 border-red-500/30 text-sm">
                    <p className="text-red-400">Error: {error}</p>
                </div>
            </div>
        );
    }

    if (!data) return null;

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
                        <div
                            className="w-10 h-10 rounded-xl flex items-center justify-center"
                            style={{
                                background: `linear-gradient(135deg, ${color}20, ${color}10)`,
                                border: `1px solid ${color}30`
                            }}
                        >
                            <BarChart3 className="w-5 h-5" style={{ color }} />
                        </div>
                        <div>
                            <h1 className="text-xl font-bold">
                                <span style={{ color }}>{data.metric_name}</span>
                            </h1>
                            <p className="text-[10px] text-slate-500">
                                {data.description}
                            </p>
                        </div>
                    </div>
                    <div className="flex items-center gap-2">
                        {/* Timeframe Selector */}
                        <div className="flex items-center gap-1 bg-white/5 rounded-lg p-1 border border-white/10">
                            {TIMEFRAMES.map((tf) => (
                                <button
                                    key={tf.value}
                                    onClick={() => setTimeframe(tf.value)}
                                    className={`px-2 py-1 text-[10px] rounded transition-all ${timeframe === tf.value
                                        ? "bg-white/10 text-white"
                                        : "text-slate-400 hover:text-white"
                                        }`}
                                >
                                    {tf.label}
                                </button>
                            ))}
                        </div>
                        <button
                            onClick={() => fetchData()}
                            disabled={loading}
                            className="p-2 rounded-lg bg-white/5 border border-white/10 hover:bg-white/10 transition-all"
                        >
                            <RefreshCw className={`w-4 h-4 text-slate-400 ${loading ? "animate-spin" : ""}`} />
                        </button>
                    </div>
                </div>
            </motion.div>

            {/* Current Value Cards - Wrapped in ChartGate */}
            <ChartGate accessLevel="free" chartName={data.metric_name}>
                <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.3, delay: 0.05 }}
                    className="grid grid-cols-4 gap-3 mb-4"
                >
                    <div
                        className="glass-card p-4 border-l-2"
                        style={{ borderColor: color }}
                    >
                        <div className="text-[10px] uppercase tracking-wider text-slate-500 mb-1">
                            Current Value
                        </div>
                        <div className="text-2xl font-bold" style={{ color }}>
                            {data.current_value?.toFixed(4) ?? "—"}
                        </div>
                    </div>

                    <div className="glass-card p-4 border-l-2 border-amber-500">
                        <div className="text-[10px] uppercase tracking-wider text-slate-500 mb-1 flex items-center gap-1">
                            <Bitcoin className="w-3 h-3 text-amber-400" />
                            BTC Price
                        </div>
                        <div className="text-2xl font-bold text-amber-400">
                            ${data.current_price?.toLocaleString() ?? "—"}
                        </div>
                    </div>

                    <div className="glass-card p-4">
                        <div className="text-[10px] uppercase tracking-wider text-slate-500 mb-1 flex items-center gap-1">
                            <TrendingUp className="w-3 h-3 text-cyan-400" />
                            Bullish Signal
                        </div>
                        <div className="text-sm font-medium text-cyan-400">
                            {data.interpretation.bullish}
                        </div>
                    </div>

                    <div className="glass-card p-4">
                        <div className="text-[10px] uppercase tracking-wider text-slate-500 mb-1 flex items-center gap-1">
                            <TrendingDown className="w-3 h-3 text-pink-400" />
                            Bearish Signal
                        </div>
                        <div className="text-sm font-medium text-pink-400">
                            {data.interpretation.bearish}
                        </div>
                    </div>
                </motion.div>

                {/* Chart */}
                <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.3, delay: 0.1 }}
                    className="glass-card p-4"
                >
                    {/* Chart Header */}
                    <div className="flex items-center justify-between mb-3">
                        <div className="flex items-center gap-4 text-[10px]">
                            <div className="flex items-center gap-1">
                                <div className="w-3 h-1 rounded" style={{ backgroundColor: color }} />
                                <span className="text-slate-400">{data.metric_name}</span>
                            </div>
                            {showPrice && (
                                <div className="flex items-center gap-1">
                                    <div className="w-3 h-1 rounded bg-amber-400" />
                                    <span className="text-slate-400">BTC Price</span>
                                </div>
                            )}
                        </div>
                        <button
                            onClick={() => setShowPrice(!showPrice)}
                            className={`text-[10px] px-2 py-1 rounded border transition-all ${showPrice
                                ? "bg-amber-500/20 border-amber-500/30 text-amber-400"
                                : "bg-white/5 border-white/10 text-slate-400"
                                }`}
                        >
                            {showPrice ? "Hide" : "Show"} BTC
                        </button>
                    </div>

                    <div className="h-[350px] relative">
                        {/* Watermark */}
                        <div className="absolute inset-0 flex items-center justify-center pointer-events-none z-0">
                            <span className="text-[60px] font-bold text-white/[0.02] tracking-wider">
                                AlphaNatt
                            </span>
                        </div>

                        <ResponsiveContainer width="100%" height="100%">
                            <ComposedChart data={chartData} margin={{ top: 10, right: 60, left: 10, bottom: 10 }}>
                                <defs>
                                    <linearGradient id={`gradient-${metricId}`} x1="0" y1="0" x2="0" y2="1">
                                        <stop offset="5%" stopColor={color} stopOpacity={0.3} />
                                        <stop offset="95%" stopColor={color} stopOpacity={0} />
                                    </linearGradient>
                                </defs>

                                <XAxis
                                    dataKey="date"
                                    stroke="#475569"
                                    fontSize={9}
                                    tickFormatter={(v) => v?.slice(5, 10)}
                                    interval="preserveStartEnd"
                                    axisLine={false}
                                    tickLine={false}
                                />
                                <YAxis
                                    yAxisId="left"
                                    stroke="#475569"
                                    fontSize={10}
                                    domain={['auto', 'auto']}
                                    axisLine={false}
                                    tickLine={false}
                                    tickFormatter={(v) => v.toFixed(2)}
                                />
                                {showPrice && (
                                    <YAxis
                                        yAxisId="right"
                                        orientation="right"
                                        stroke="#f59e0b"
                                        fontSize={10}
                                        domain={['auto', 'auto']}
                                        axisLine={false}
                                        tickLine={false}
                                        tickFormatter={(v) => `$${(v / 1000).toFixed(0)}k`}
                                    />
                                )}
                                <Tooltip content={<CustomTooltip />} />

                                {/* Reference lines */}
                                {refLines.map((line, idx) => (
                                    <ReferenceLine
                                        key={idx}
                                        y={line}
                                        yAxisId="left"
                                        stroke="#475569"
                                        strokeDasharray="3 3"
                                        strokeOpacity={0.5}
                                    />
                                ))}

                                <Area
                                    yAxisId="left"
                                    type="monotone"
                                    dataKey="value"
                                    stroke="none"
                                    fill={`url(#gradient-${metricId})`}
                                />
                                <Line
                                    yAxisId="left"
                                    type="monotone"
                                    dataKey="value"
                                    stroke={color}
                                    strokeWidth={2}
                                    dot={false}
                                />

                                {/* BTC Price overlay */}
                                {showPrice && (
                                    <Line
                                        yAxisId="right"
                                        type="monotone"
                                        dataKey="price"
                                        stroke="#f59e0b"
                                        strokeWidth={1.5}
                                        strokeOpacity={0.7}
                                        dot={false}
                                    />
                                )}
                            </ComposedChart>
                        </ResponsiveContainer>
                    </div>

                    {/* Data Info */}
                    <div className="flex items-center justify-between mt-3 pt-3 border-t border-white/5 text-[10px] text-slate-500">
                        <span>{chartData.length} data points</span>
                        <span>Last updated: {new Date(data.last_updated).toLocaleString()}</span>
                    </div>
                </motion.div>
            </ChartGate>
        </div>
    );
}
