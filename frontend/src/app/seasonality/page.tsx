"use client";

import { useEffect, useState, useMemo } from "react";
import { motion } from "framer-motion";
import { Calendar, ArrowLeft, RefreshCw } from "lucide-react";
import Link from "next/link";
import {
    ComposedChart,
    Area,
    Line,
    XAxis,
    YAxis,
    Tooltip,
    ResponsiveContainer,
    ReferenceLine,
    Bar,
} from "recharts";

interface SeasonalityData {
    heatmap_data: Array<{
        year: number;
        month: number;
        month_name: string;
        return: number;
    }>;
    monthly_avg: Array<{
        month: number;
        month_name: string;
        avg_return: number;
        median_return: number;
    }>;
    seasonal_chart: Array<{
        year: number;
        day: number;
        value: number;
    }>;
    last_updated: string;
}

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const MONTH_NAMES = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];

// Gradient colors for year lines (oldest to newest) - green/emerald theme
const getYearColor = (index: number, total: number): string => {
    // Light green (#86efac) to dark emerald (#047857)
    const oldColor = { r: 134, g: 239, b: 172 };
    const newColor = { r: 4, g: 120, b: 87 };
    const ratio = total > 1 ? index / (total - 1) : 0;
    const r = Math.round(oldColor.r * (1 - ratio) + newColor.r * ratio);
    const g = Math.round(oldColor.g * (1 - ratio) + newColor.g * ratio);
    const b = Math.round(oldColor.b * (1 - ratio) + newColor.b * ratio);
    return `rgb(${r}, ${g}, ${b})`;
};

interface CumulativeData {
    chart_data: Array<{
        day_of_year: number;
        month: number;
        month_name: string;
        day: number;
        avg_change: number;
        cumulative: number;
    }>;
    month_starts: Array<{
        month: number;
        month_name: string;
        day_of_year: number;
    }>;
    lookback_years: number;
    total_days: number;
    final_cumulative: number;
}

export default function SeasonalityPage() {
    const [data, setData] = useState<SeasonalityData | null>(null);
    const [cumulativeData, setCumulativeData] = useState<CumulativeData | null>(null);
    const [loading, setLoading] = useState(true);
    const [cumulativeLoading, setCumulativeLoading] = useState(false);
    const [error, setError] = useState<string | null>(null);

    const API_URL = "https://alphanatt-terminal-production.up.railway.app";

    const fetchData = async () => {
        setLoading(true);
        try {
            const res = await fetch(`${API_URL}/api/seasonality/data`);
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

    // Fetch cumulative seasonality data
    const fetchCumulativeData = async () => {
        setCumulativeLoading(true);
        try {
            const res = await fetch(`${API_URL}/api/seasonality/cumulative`);
            if (!res.ok) throw new Error(`HTTP ${res.status}: ${res.statusText}`);
            const json = await res.json();
            setCumulativeData(json);
        } catch (err) {
            console.error("Failed to fetch cumulative data:", err);
        } finally {
            setCumulativeLoading(false);
        }
    };

    useEffect(() => {
        fetchCumulativeData();
    }, []);

    const getReturnColor = (value: number) => {
        if (value > 30) return "bg-emerald-500";
        if (value > 20) return "bg-emerald-500/80";
        if (value > 10) return "bg-green-500/70";
        if (value > 0) return "bg-green-500/40";
        if (value > -10) return "bg-red-500/40";
        if (value > -20) return "bg-red-500/70";
        return "bg-red-500";
    };

    // Group heatmap data by year
    const years = useMemo(() => {
        if (!data?.heatmap_data) return [];
        return [...new Set(data.heatmap_data.map((d) => d.year))].sort((a, b) => b - a).slice(0, 12);
    }, [data]);

    // Current month
    const currentMonth = new Date().getMonth();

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
                            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-green-500/20 to-emerald-500/20 border border-green-500/30 flex items-center justify-center">
                                <Calendar className="w-5 h-5 text-green-400" />
                            </div>
                            <div>
                                <h1 className="text-2xl font-bold">
                                    <span className="text-green-400">Bitcoin Seasonality</span>{" "}
                                    <span className="text-white">Analysis</span>
                                </h1>
                                <p className="text-xs text-slate-500">
                                    Historical monthly return patterns for Bitcoin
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

                {/* Loading/Error */}
                {loading && !data && (
                    <div className="glass-card p-12 text-center">
                        <div className="animate-pulse text-2xl mb-2">📅</div>
                        <p className="text-slate-400 text-sm">Loading Seasonality data...</p>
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
                        {/* Monthly Average + Median Bars */}
                        <div className="glass-card p-4">
                            <h3 className="text-sm font-semibold text-white mb-3">Monthly Performance Statistics</h3>
                            <div className="grid grid-cols-12 gap-2">
                                {data.monthly_avg.map((m, idx) => {
                                    const isCurrentMonth = idx === currentMonth;
                                    return (
                                        <div
                                            key={m.month}
                                            className={`text-center ${isCurrentMonth ? "ring-1 ring-green-500/50 rounded-lg" : ""}`}
                                        >
                                            {/* Bar chart */}
                                            <div
                                                className="h-20 rounded-lg flex flex-col justify-end relative overflow-hidden"
                                                style={{ backgroundColor: "rgba(255,255,255,0.02)" }}
                                            >
                                                {/* Average bar */}
                                                <div
                                                    className={`w-full transition-all ${m.avg_return >= 0 ? "bg-green-500/80" : "bg-red-500/80"
                                                        }`}
                                                    style={{
                                                        height: `${Math.min(100, Math.abs(m.avg_return) * 2.5)}%`,
                                                    }}
                                                />
                                                {/* Median line */}
                                                <div
                                                    className="absolute left-1 right-1 h-0.5 bg-white/60"
                                                    style={{
                                                        bottom: `${Math.min(95, Math.max(5, 50 + m.median_return * 1.5))}%`,
                                                    }}
                                                    title={`Median: ${m.median_return.toFixed(1)}%`}
                                                />
                                            </div>

                                            {/* Labels */}
                                            <div className={`text-[9px] mt-1 ${isCurrentMonth ? "text-green-400 font-bold" : "text-slate-500"}`}>
                                                {m.month_name}
                                            </div>
                                            <div
                                                className={`text-[10px] font-semibold ${m.avg_return >= 0 ? "text-green-400" : "text-red-400"
                                                    }`}
                                            >
                                                {m.avg_return >= 0 ? "+" : ""}{m.avg_return.toFixed(2)}%
                                            </div>
                                            <div className="text-[8px] text-slate-600">
                                                Med: {m.median_return >= 0 ? "+" : ""}{m.median_return.toFixed(2)}%
                                            </div>
                                        </div>
                                    );
                                })}
                            </div>

                            {/* Legend */}
                            <div className="flex items-center justify-center gap-4 mt-3 text-[10px] text-slate-500">
                                <div className="flex items-center gap-1">
                                    <div className="w-3 h-3 rounded bg-green-500/80" />
                                    <span>Avg Return (bar)</span>
                                </div>
                                <div className="flex items-center gap-1">
                                    <div className="w-3 h-0.5 bg-white/60" />
                                    <span>Median Return (line)</span>
                                </div>
                            </div>
                        </div>

                        {/* Cumulative Seasonality Chart */}
                        <div className="glass-card p-4">
                            <div className="flex items-center justify-between mb-3">
                                <div>
                                    <h3 className="text-sm font-semibold text-white">Cumulative Seasonality Chart</h3>
                                    <p className="text-[10px] text-slate-500">Average daily % change cumulated across the year ({cumulativeData?.lookback_years || 20}-year average)</p>
                                </div>
                            </div>

                            {cumulativeLoading ? (
                                <div className="h-[280px] flex items-center justify-center">
                                    <div className="text-slate-400 text-sm">Loading chart data...</div>
                                </div>
                            ) : cumulativeData && cumulativeData.chart_data.length > 0 ? (
                                <>
                                    <div className="h-[280px] relative overflow-hidden">
                                        {/* Watermark */}
                                        <div className="absolute inset-0 flex items-center justify-center pointer-events-none z-0">
                                            <span className="text-[60px] font-bold text-white/[0.02] tracking-wider">
                                                AlphaNatt
                                            </span>
                                        </div>

                                        <ResponsiveContainer width="100%" height="100%">
                                            <ComposedChart data={cumulativeData.chart_data} margin={{ top: 10, right: 10, left: 10, bottom: 30 }}>
                                                <defs>
                                                    <linearGradient id="cumulativeGradientPos" x1="0" y1="1" x2="0" y2="0">
                                                        <stop offset="0%" stopColor="#22c55e" stopOpacity={0.05} />
                                                        <stop offset="100%" stopColor="#22c55e" stopOpacity={0.3} />
                                                    </linearGradient>
                                                    <linearGradient id="cumulativeGradientNeg" x1="0" y1="0" x2="0" y2="1">
                                                        <stop offset="0%" stopColor="#ef4444" stopOpacity={0.05} />
                                                        <stop offset="100%" stopColor="#ef4444" stopOpacity={0.3} />
                                                    </linearGradient>
                                                </defs>

                                                {/* Vertical lines for month separators */}
                                                {cumulativeData.month_starts.map((m) => (
                                                    <ReferenceLine
                                                        key={m.month}
                                                        x={m.day_of_year}
                                                        stroke="#334155"
                                                        strokeDasharray="3 3"
                                                        strokeOpacity={0.6}
                                                    />
                                                ))}

                                                <XAxis
                                                    dataKey="day_of_year"
                                                    stroke="#475569"
                                                    fontSize={9}
                                                    tickLine={false}
                                                    axisLine={{ stroke: '#475569' }}
                                                    ticks={cumulativeData.month_starts.map(m => m.day_of_year)}
                                                    tickFormatter={(value) => {
                                                        const month = cumulativeData.month_starts.find(m => m.day_of_year === value);
                                                        return month ? month.month_name : '';
                                                    }}
                                                    tick={{ fill: '#64748b', fontSize: 9 }}
                                                    interval={0}
                                                />
                                                <YAxis
                                                    stroke="#475569"
                                                    fontSize={10}
                                                    tickFormatter={(v) => `${v.toFixed(0)}%`}
                                                    domain={['dataMin', 'dataMax']}
                                                />
                                                <Tooltip
                                                    contentStyle={{ backgroundColor: "#1e293b", border: "1px solid rgba(255,255,255,0.1)", borderRadius: "8px" }}
                                                    labelFormatter={(value) => {
                                                        const point = cumulativeData.chart_data.find(d => d.day_of_year === value);
                                                        return point ? `${point.month_name} ${point.day}` : '';
                                                    }}
                                                    formatter={(value: number, name: string) => {
                                                        if (name === 'cumulative') return [`${value.toFixed(2)}%`, 'Cumulative'];
                                                        return [`${value.toFixed(4)}%`, 'Daily Avg'];
                                                    }}
                                                />
                                                <ReferenceLine y={0} stroke="#64748b" strokeWidth={2} />

                                                {/* Area fill */}
                                                <Area
                                                    type="monotone"
                                                    dataKey="cumulative"
                                                    stroke="none"
                                                    fill="url(#cumulativeGradientPos)"
                                                    baseValue={0}
                                                    isAnimationActive={false}
                                                />

                                                {/* Cumulative line */}
                                                <Line
                                                    type="monotone"
                                                    dataKey="cumulative"
                                                    stroke="#22c55e"
                                                    strokeWidth={2}
                                                    dot={false}
                                                />
                                            </ComposedChart>
                                        </ResponsiveContainer>
                                    </div>

                                    {/* Legend and info */}
                                    <div className="flex items-center justify-between mt-3 text-[10px]">
                                        <div className="flex items-center gap-4">
                                            <div className="flex items-center gap-1">
                                                <div className="w-3 h-2 rounded-sm bg-green-500/50" />
                                                <span className="text-slate-400">Cumulative Return</span>
                                            </div>
                                            <div className="flex items-center gap-1">
                                                <div className="w-3 h-0.5 bg-slate-500" />
                                                <span className="text-slate-400">Zero Line</span>
                                            </div>
                                        </div>
                                        <div className="text-slate-500">
                                            Year-End: <span className={cumulativeData.final_cumulative >= 0 ? 'text-green-400' : 'text-red-400'}>
                                                {cumulativeData.final_cumulative >= 0 ? '+' : ''}{cumulativeData.final_cumulative.toFixed(2)}%
                                            </span>
                                        </div>
                                    </div>
                                </>
                            ) : (
                                <div className="h-[280px] flex items-center justify-center">
                                    <div className="text-slate-400 text-sm">No data available</div>
                                </div>
                            )}
                        </div>

                        {/* Heatmap */}
                        <div className="glass-card p-4">
                            <h3 className="text-sm font-semibold text-white mb-3">Monthly Returns Heatmap</h3>

                            {/* Header Row */}
                            <div className="grid gap-1 mb-1" style={{ gridTemplateColumns: "50px repeat(12, 1fr)" }}>
                                <div className="text-[10px] text-slate-600 text-center">Year</div>
                                {MONTHS.map((m, idx) => (
                                    <div
                                        key={m}
                                        className={`text-[10px] text-center ${idx === currentMonth ? "text-green-400 font-bold" : "text-slate-500"}`}
                                    >
                                        {m}
                                    </div>
                                ))}
                            </div>

                            {/* Data Rows */}
                            {years.map((year) => (
                                <div
                                    key={year}
                                    className="grid gap-1 mb-1"
                                    style={{ gridTemplateColumns: "50px repeat(12, 1fr)" }}
                                >
                                    <div className="text-[10px] text-slate-400 text-center py-1">{year}</div>
                                    {MONTHS.map((_, monthIdx) => {
                                        const cell = data.heatmap_data.find(
                                            (d) => d.year === year && d.month === monthIdx + 1
                                        );
                                        const isCurrentCell = year === new Date().getFullYear() && monthIdx === currentMonth;
                                        return (
                                            <div
                                                key={monthIdx}
                                                className={`h-7 rounded flex items-center justify-center text-[9px] font-medium transition-all hover:scale-105 cursor-default ${cell ? getReturnColor(cell.return) : "bg-slate-800/50"
                                                    } ${isCurrentCell ? "ring-1 ring-white/50" : ""}`}
                                                title={cell ? `${year} ${MONTHS[monthIdx]}: ${cell.return.toFixed(1)}%` : "No data"}
                                            >
                                                {cell ? `${cell.return > 0 ? "+" : ""}${cell.return.toFixed(2)}` : "—"}
                                            </div>
                                        );
                                    })}
                                </div>
                            ))}

                            {/* Average Row */}
                            <div
                                className="grid gap-1 mt-2 pt-2 border-t border-white/5"
                                style={{ gridTemplateColumns: "50px repeat(12, 1fr)" }}
                            >
                                <div className="text-[10px] text-slate-400 text-center py-1 font-medium">AVG</div>
                                {data.monthly_avg.map((m, idx) => (
                                    <div
                                        key={idx}
                                        className={`h-7 rounded flex items-center justify-center text-[9px] font-bold ${getReturnColor(m.avg_return)
                                            }`}
                                    >
                                        {m.avg_return > 0 ? "+" : ""}{m.avg_return.toFixed(2)}
                                    </div>
                                ))}
                            </div>

                            {/* Median Row */}
                            <div
                                className="grid gap-1 mt-1"
                                style={{ gridTemplateColumns: "50px repeat(12, 1fr)" }}
                            >
                                <div className="text-[10px] text-slate-400 text-center py-1 font-medium">MED</div>
                                {data.monthly_avg.map((m, idx) => (
                                    <div
                                        key={idx}
                                        className={`h-7 rounded flex items-center justify-center text-[9px] font-bold border border-white/10 ${m.median_return >= 0 ? "text-green-400" : "text-red-400"
                                            }`}
                                    >
                                        {m.median_return > 0 ? "+" : ""}{m.median_return.toFixed(2)}
                                    </div>
                                ))}
                            </div>
                        </div>

                        {/* Color Legend */}
                        <div className="glass-card p-3">
                            <div className="flex items-center justify-center gap-2 text-[10px]">
                                <div className="flex items-center gap-1">
                                    <div className="w-4 h-3 rounded bg-red-500" />
                                    <span className="text-slate-400">&lt;-20%</span>
                                </div>
                                <div className="flex items-center gap-1">
                                    <div className="w-4 h-3 rounded bg-red-500/40" />
                                    <span className="text-slate-400">-10% to 0%</span>
                                </div>
                                <div className="flex items-center gap-1">
                                    <div className="w-4 h-3 rounded bg-green-500/40" />
                                    <span className="text-slate-400">0% to 10%</span>
                                </div>
                                <div className="flex items-center gap-1">
                                    <div className="w-4 h-3 rounded bg-green-500/70" />
                                    <span className="text-slate-400">10% to 20%</span>
                                </div>
                                <div className="flex items-center gap-1">
                                    <div className="w-4 h-3 rounded bg-emerald-500" />
                                    <span className="text-slate-400">&gt;30%</span>
                                </div>
                            </div>
                        </div>
                    </motion.div>
                )}
            </div>
        </div>
    );
}
