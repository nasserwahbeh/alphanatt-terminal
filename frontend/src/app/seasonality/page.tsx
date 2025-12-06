"use client";

import { useEffect, useState, useMemo } from "react";
import { motion } from "framer-motion";
import { Calendar, ArrowLeft, RefreshCw } from "lucide-react";
import Link from "next/link";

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

export default function SeasonalityPage() {
    const [data, setData] = useState<SeasonalityData | null>(null);
    const [loading, setLoading] = useState(true);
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
