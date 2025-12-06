"use client";

import { useEffect, useState, useMemo } from "react";
import { motion } from "framer-motion";
import { BarChart3, ArrowLeft, RefreshCw, TrendingUp, TrendingDown, Minus, ZoomIn, ZoomOut } from "lucide-react";
import Link from "next/link";
import {
    LineChart,
    Line,
    XAxis,
    YAxis,
    Tooltip,
    ResponsiveContainer,
    ReferenceLine,
    Area,
    ComposedChart,
} from "recharts";

interface MetricsData {
    sth_sopr: Array<{ date: string; value: number }>;
    taker_ratio: Array<{ date: string; value: number }>;
    funding_rate: Array<{ date: string; value: number }>;
    nupl: Array<{ date: string; value: number }>;
    crypto_breadth: Array<{ date: string; value: number }>;
    price_history: Array<{ date: string; value: number }>;
    current_values: {
        sth_sopr: number;
        taker_ratio: number;
        funding_rate: number;
        nupl: number;
        crypto_breadth: number;
        price: number;
    };
    last_updated: string;
}

interface IndicatorConfig {
    key: string;
    label: string;
    description: string;
    color: string;
    refLine?: number;
    interpretation: { bullish: string; bearish: string };
}

const INDICATORS: IndicatorConfig[] = [
    {
        key: "sth_sopr",
        label: "STH-SOPR",
        description: "Short-Term Holder Spent Output Profit Ratio",
        color: "#22d3ee",
        refLine: 1,
        interpretation: { bullish: "> 1.0", bearish: "< 1.0" }
    },
    {
        key: "taker_ratio",
        label: "Taker Buy/Sell",
        description: "Taker Buy Volume / Taker Sell Volume",
        color: "#a855f7",
        refLine: 1,
        interpretation: { bullish: "> 1.0", bearish: "< 1.0" }
    },
    {
        key: "funding_rate",
        label: "Funding Rate",
        description: "Perpetual Futures Funding Rate (%)",
        color: "#f97316",
        refLine: 0,
        interpretation: { bullish: "Positive", bearish: "Negative" }
    },
    {
        key: "nupl",
        label: "NUPL",
        description: "Net Unrealized Profit/Loss",
        color: "#10b981",
        refLine: 0,
        interpretation: { bullish: "> 0.5", bearish: "< 0" }
    },
    {
        key: "crypto_breadth",
        label: "Crypto Breadth",
        description: "% of Top 50 Cryptos Above 50-Day EMA",
        color: "#eab308",
        refLine: 0.5,
        interpretation: { bullish: "> 0.6", bearish: "< 0.4" }
    },
];

export default function MetricsPage() {
    const [data, setData] = useState<MetricsData | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);
    const [zoomLevel, setZoomLevel] = useState<number>(365); // Days to show: 30, 90, 180, 365, or 0 for all

    const ZOOM_LEVELS = [30, 90, 180, 365, 0]; // 0 = all data

    const API_URL = "https://alphanatt-terminal-production.up.railway.app";

    const fetchData = async () => {
        setLoading(true);
        try {
            const res = await fetch(`${API_URL}/api/metrics/data`);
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

    // Filter data based on zoom level
    const getZoomedData = useMemo(() => {
        return (chartData: Array<{ date: string; value: number }>) => {
            if (!chartData || zoomLevel === 0) return chartData;
            return chartData.slice(-zoomLevel);
        };
    }, [zoomLevel]);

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

    const getSignalStatus = (key: string, value: number) => {
        switch (key) {
            case "sth_sopr":
                return value > 1 ? "bullish" : value < 1 ? "bearish" : "neutral";
            case "taker_ratio":
                return value > 1 ? "bullish" : value < 1 ? "bearish" : "neutral";
            case "funding_rate":
                return value > 0.01 ? "bullish" : value < -0.01 ? "bearish" : "neutral";
            case "nupl":
                return value > 0.5 ? "bullish" : value < 0 ? "bearish" : "neutral";
            case "crypto_breadth":
                return value > 0.6 ? "bullish" : value < 0.4 ? "bearish" : "neutral";
            default:
                return "neutral";
        }
    };

    const getStatusColor = (status: string) => {
        switch (status) {
            case "bullish": return "#22d3ee";
            case "bearish": return "#ec4899";
            default: return "#64748b";
        }
    };

    const CustomTooltip = ({ active, payload, label, color }: any) => {
        if (active && payload && payload.length) {
            return (
                <div className="bg-slate-900/95 border border-white/10 rounded-lg p-2 backdrop-blur-sm">
                    <p className="text-[10px] text-slate-400">{label}</p>
                    <p className="text-xs font-semibold" style={{ color: color || payload[0]?.stroke }}>
                        {payload[0]?.value?.toFixed(4)}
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
                            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-blue-500/20 to-indigo-500/20 border border-blue-500/30 flex items-center justify-center">
                                <BarChart3 className="w-5 h-5 text-blue-400" />
                            </div>
                            <div>
                                <h1 className="text-2xl font-bold">
                                    <span className="text-blue-400">BTC</span>{" "}
                                    <span className="text-white">Metrics</span>
                                </h1>
                                <p className="text-xs text-slate-500">
                                    On-chain proxy indicators and market sentiment analysis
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

                {/* Zoom Controls */}
                <motion.div
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    transition={{ duration: 0.3 }}
                    className="flex items-center justify-end gap-2 mb-3"
                >
                    <span className="text-[10px] text-slate-500 uppercase tracking-wider">Chart Range:</span>
                    <div className="flex items-center gap-1 bg-white/5 rounded-lg p-0.5 border border-white/10">
                        <button
                            onClick={handleZoomIn}
                            disabled={zoomLevel === ZOOM_LEVELS[0]}
                            className="p-1.5 rounded hover:bg-white/10 transition-all disabled:opacity-30 disabled:cursor-not-allowed"
                            title="Zoom In (less days)"
                        >
                            <ZoomIn className="w-3.5 h-3.5 text-slate-400" />
                        </button>
                        <span className="text-xs font-medium text-slate-300 min-w-[36px] text-center">
                            {getZoomLabel()}
                        </span>
                        <button
                            onClick={handleZoomOut}
                            disabled={zoomLevel === ZOOM_LEVELS[ZOOM_LEVELS.length - 1]}
                            className="p-1.5 rounded hover:bg-white/10 transition-all disabled:opacity-30 disabled:cursor-not-allowed"
                            title="Zoom Out (more days)"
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
                                    ? "bg-blue-500/30 text-blue-400 border border-blue-500/50"
                                    : "bg-white/5 text-slate-500 border border-white/10 hover:bg-white/10"
                                    }`}
                            >
                                {level === 0 ? "All" : `${level}D`}
                            </button>
                        ))}
                    </div>
                </motion.div>

                {/* Loading/Error */}
                {loading && !data && (
                    <div className="glass-card p-12 text-center">
                        <div className="animate-pulse text-2xl mb-2">📊</div>
                        <p className="text-slate-400 text-sm">Loading Metrics data...</p>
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
                        {/* Price Row */}
                        <div className="glass-card p-4 text-center border-white/10">
                            <div className="flex items-center justify-center gap-6">
                                <div>
                                    <div className="text-[10px] uppercase tracking-wider text-slate-500 mb-0.5">BTC Price</div>
                                    <div className="text-2xl font-bold text-white">
                                        ${data.current_values.price?.toLocaleString()}
                                    </div>
                                </div>
                                <div className="w-px h-8 bg-white/10" />
                                <div className="flex gap-4">
                                    {INDICATORS.map((ind) => {
                                        const value = data.current_values[ind.key as keyof typeof data.current_values];
                                        const status = getSignalStatus(ind.key, Number(value));
                                        return (
                                            <div key={ind.key} className="text-center">
                                                <div className="text-[9px] uppercase tracking-wider text-slate-600">{ind.label}</div>
                                                <div className="text-sm font-bold" style={{ color: getStatusColor(status) }}>
                                                    {typeof value === 'number' ? value.toFixed(3) : '—'}
                                                </div>
                                            </div>
                                        );
                                    })}
                                </div>
                            </div>
                        </div>

                        {/* Indicator Grid - 2x2 */}
                        <div className="grid grid-cols-2 gap-3">
                            {INDICATORS.map((indicator) => {
                                const rawData = data[indicator.key as keyof MetricsData] as Array<{ date: string; value: number }>;
                                const zoomedIndicatorData = getZoomedData(rawData);
                                const zoomedPriceData = getZoomedData(data.price_history);

                                // Merge indicator data with price data for overlay
                                const chartData = zoomedIndicatorData?.map((point) => {
                                    const pricePoint = zoomedPriceData?.find(p => p.date === point.date);
                                    return {
                                        ...point,
                                        price: pricePoint?.value || null,
                                    };
                                }) || [];

                                const currentValue = data.current_values[indicator.key as keyof typeof data.current_values];
                                const status = getSignalStatus(indicator.key, Number(currentValue));

                                return (
                                    <div key={indicator.key} className="glass-card p-3">
                                        <div className="flex items-center justify-between mb-2">
                                            <div>
                                                <h3 className="text-sm font-semibold" style={{ color: indicator.color }}>
                                                    {indicator.label}
                                                </h3>
                                                <p className="text-[9px] text-slate-600">{indicator.description}</p>
                                            </div>
                                            <div className="text-right">
                                                <div className="text-lg font-bold" style={{ color: indicator.color }}>
                                                    {typeof currentValue === 'number' ? currentValue.toFixed(3) : '—'}
                                                </div>
                                                <div
                                                    className="text-[9px] px-1.5 py-0.5 rounded inline-block"
                                                    style={{
                                                        backgroundColor: `${getStatusColor(status)}20`,
                                                        color: getStatusColor(status)
                                                    }}
                                                >
                                                    {status.toUpperCase()}
                                                </div>
                                            </div>
                                        </div>

                                        <div className="h-[100px]">
                                            <ResponsiveContainer width="100%" height="100%">
                                                <ComposedChart data={chartData}>
                                                    <defs>
                                                        <linearGradient id={`gradient-${indicator.key}`} x1="0" y1="0" x2="0" y2="1">
                                                            <stop offset="5%" stopColor={indicator.color} stopOpacity={0.2} />
                                                            <stop offset="95%" stopColor={indicator.color} stopOpacity={0} />
                                                        </linearGradient>
                                                    </defs>
                                                    <XAxis
                                                        dataKey="date"
                                                        stroke="#334155"
                                                        fontSize={8}
                                                        tickFormatter={(v) => v.slice(5, 10)}
                                                        interval="preserveStartEnd"
                                                        axisLine={false}
                                                        tickLine={false}
                                                    />
                                                    <YAxis
                                                        yAxisId="left"
                                                        stroke="#334155"
                                                        fontSize={8}
                                                        domain={["auto", "auto"]}
                                                        width={30}
                                                        axisLine={false}
                                                        tickLine={false}
                                                    />
                                                    <YAxis
                                                        yAxisId="right"
                                                        orientation="right"
                                                        stroke="#78716c"
                                                        fontSize={7}
                                                        domain={["dataMin", "dataMax"]}
                                                        axisLine={false}
                                                        tickLine={false}
                                                        width={0}
                                                        hide
                                                    />
                                                    <Tooltip content={(props) => <CustomTooltip {...props} color={indicator.color} />} />
                                                    {indicator.refLine !== undefined && (
                                                        <ReferenceLine
                                                            yAxisId="left"
                                                            y={indicator.refLine}
                                                            stroke="#475569"
                                                            strokeDasharray="3 3"
                                                            strokeOpacity={0.5}
                                                        />
                                                    )}
                                                    {/* BTC Price overlay - subtle */}
                                                    <Line
                                                        yAxisId="right"
                                                        type="monotone"
                                                        dataKey="price"
                                                        stroke="#f59e0b"
                                                        strokeWidth={1}
                                                        strokeOpacity={0.25}
                                                        dot={false}
                                                        connectNulls
                                                    />
                                                    <Area
                                                        yAxisId="left"
                                                        type="monotone"
                                                        dataKey="value"
                                                        stroke="none"
                                                        fill={`url(#gradient-${indicator.key})`}
                                                    />
                                                    <Line
                                                        yAxisId="left"
                                                        type="monotone"
                                                        dataKey="value"
                                                        stroke={indicator.color}
                                                        strokeWidth={1.5}
                                                        dot={false}
                                                    />
                                                </ComposedChart>
                                            </ResponsiveContainer>
                                        </div>

                                        {/* Interpretation */}
                                        <div className="flex justify-between mt-2 text-[9px] border-t border-white/5 pt-2">
                                            <span className="text-cyan-400/70">
                                                <TrendingUp className="w-3 h-3 inline mr-0.5" />
                                                Bullish: {indicator.interpretation.bullish}
                                            </span>
                                            <span className="text-pink-400/70">
                                                <TrendingDown className="w-3 h-3 inline mr-0.5" />
                                                Bearish: {indicator.interpretation.bearish}
                                            </span>
                                        </div>
                                    </div>
                                );
                            })}
                        </div>

                        {/* Summary Card */}
                        <div className="glass-card p-3">
                            <h3 className="text-sm font-semibold text-white mb-2">About These Metrics</h3>
                            <div className="grid grid-cols-4 gap-3 text-[10px] text-slate-500">
                                <div>
                                    <span className="text-cyan-400 font-medium">STH-SOPR:</span> Measures short-term holder profitability. Above 1 means holders are selling at profit.
                                </div>
                                <div>
                                    <span className="text-purple-400 font-medium">Taker Ratio:</span> Buy vs sell aggression. Above 1 indicates buying pressure dominates.
                                </div>
                                <div>
                                    <span className="text-orange-400 font-medium">Funding Rate:</span> Cost of holding long/short positions. Positive = longs pay shorts.
                                </div>
                                <div>
                                    <span className="text-green-400 font-medium">NUPL:</span> Network unrealized profit. High values indicate euphoria, low = capitulation.
                                </div>
                            </div>
                        </div>
                    </motion.div>
                )}
            </div>
        </div>
    );
}
