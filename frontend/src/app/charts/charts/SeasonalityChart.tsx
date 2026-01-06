"use client";

import { useEffect, useState, useMemo } from "react";
import { motion } from "framer-motion";
import { Calendar, RefreshCw, Maximize2, Minimize2 } from "lucide-react";
import ChartGate from "@/components/ChartGate";
import { API_BASE_URL } from "@/config/api";
import {
    ComposedChart,
    Area,
    Line,
    XAxis,
    YAxis,
    Tooltip,
    ResponsiveContainer,
    ReferenceLine,
    ReferenceArea,
} from "recharts";

interface SeasonalityData {
    heatmap: Array<{
        year: number;
        month_1?: number;
        month_2?: number;
        month_3?: number;
        month_4?: number;
        month_5?: number;
        month_6?: number;
        month_7?: number;
        month_8?: number;
        month_9?: number;
        month_10?: number;
        month_11?: number;
        month_12?: number;
    }>;
    monthly_averages: Array<{
        month: number;
        month_name: string;
        avg_return: number;
    }>;
    monthly_medians: Array<{
        month: number;
        month_name: string;
        median_return: number;
    }>;
    years_analyzed: number;
    current_month: number;
    current_month_avg: number;
    last_updated: string;
}

interface CumulativeData {
    data: Array<{
        day: number;
        cumulative_return: number;
    }>;
    years_analyzed: number;
}

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

export default function SeasonalityChart() {
    const [data, setData] = useState<SeasonalityData | null>(null);
    const [cumulativeData, setCumulativeData] = useState<CumulativeData | null>(null);
    const [loading, setLoading] = useState(true);
    const [cumulativeLoading, setCumulativeLoading] = useState(false);
    const [error, setError] = useState<string | null>(null);

    // Fullscreen and zoom state
    const [isFullscreen, setIsFullscreen] = useState(false);
    const [refAreaLeft, setRefAreaLeft] = useState<number | null>(null);
    const [refAreaRight, setRefAreaRight] = useState<number | null>(null);
    const [zoomLeft, setZoomLeft] = useState<number | null>(null);
    const [zoomRight, setZoomRight] = useState<number | null>(null);

    const fetchData = async () => {
        setLoading(true);
        try {
            const res = await fetch(`${API_BASE_URL}/api/seasonality/data`);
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

    const fetchCumulativeData = async () => {
        setCumulativeLoading(true);
        try {
            const res = await fetch(`${API_BASE_URL}/api/seasonality/cumulative`);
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

    const years = useMemo(() => {
        if (!data?.heatmap) return [];
        return [...new Set(data.heatmap.map((d) => d.year))].sort((a, b) => b - a).slice(0, 12);
    }, [data]);

    // Zoomed cumulative data
    const zoomedCumulativeData = useMemo(() => {
        if (!cumulativeData?.data || !zoomLeft || !zoomRight) return cumulativeData?.data || [];
        const leftIdx = cumulativeData.data.findIndex(d => d.day === zoomLeft);
        const rightIdx = cumulativeData.data.findIndex(d => d.day === zoomRight);
        if (leftIdx === -1 || rightIdx === -1) return cumulativeData.data;
        const start = Math.min(leftIdx, rightIdx);
        const end = Math.max(leftIdx, rightIdx);
        return cumulativeData.data.slice(start, end + 1);
    }, [cumulativeData?.data, zoomLeft, zoomRight]);

    // Zoom handlers
    const handleMouseDown = (e: any) => {
        if (e && e.activeLabel !== undefined) {
            setRefAreaLeft(e.activeLabel);
            setRefAreaRight(e.activeLabel);
        }
    };

    const handleMouseMove = (e: any) => {
        if (refAreaLeft !== null && e && e.activeLabel !== undefined) {
            setRefAreaRight(e.activeLabel);
        }
    };

    const handleMouseUp = () => {
        if (refAreaLeft !== null && refAreaRight !== null && refAreaLeft !== refAreaRight && cumulativeData?.data) {
            const leftIdx = cumulativeData.data.findIndex(d => d.day === refAreaLeft);
            const rightIdx = cumulativeData.data.findIndex(d => d.day === refAreaRight);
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

    const currentMonth = new Date().getMonth();

    return (
        <div className="p-4 lg:p-6">
            {/* Header */}
            <motion.div
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.3 }}
                className="mb-2"
            >
                <div className="flex items-center justify-end">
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

            {/* Main Content - Wrapped in ChartGate */}
            {data && (
                <ChartGate accessLevel="free" chartName="Seasonality Analysis">
                    <motion.div
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.3, delay: 0.1 }}
                        className="space-y-3"
                    >
                        {/* Monthly Average + Median Bars */}
                        <div className="glass-card p-4">
                            <h3 className="text-sm font-semibold text-white mb-3">Monthly Performance Statistics</h3>
                            <div className="grid grid-cols-12 gap-2">
                                {data.monthly_averages.map((m, idx) => {
                                    const isCurrentMonth = idx === currentMonth;
                                    const medianData = data.monthly_medians?.[idx];
                                    const medianReturn = medianData?.median_return ?? 0;
                                    return (
                                        <div
                                            key={m.month}
                                            className={`text-center ${isCurrentMonth ? "ring-1 ring-green-500/50 rounded-lg" : ""}`}
                                        >
                                            <div
                                                className="h-20 rounded-lg flex flex-col justify-end relative overflow-hidden"
                                                style={{ backgroundColor: "rgba(255,255,255,0.02)" }}
                                            >
                                                <div
                                                    className={`w-full transition-all ${m.avg_return >= 0 ? "bg-green-500/80" : "bg-red-500/80"}`}
                                                    style={{
                                                        height: `${Math.min(100, Math.abs(m.avg_return) * 2.5)}%`,
                                                    }}
                                                />
                                            </div>
                                            <div className={`text-[9px] mt-1 ${isCurrentMonth ? "text-green-400 font-bold" : "text-white/60"}`}>
                                                {m.month_name}
                                            </div>
                                            <div className={`text-[10px] font-semibold ${m.avg_return >= 0 ? "text-green-400" : "text-red-400"}`}>
                                                {m.avg_return >= 0 ? "+" : ""}{m.avg_return.toFixed(2)}%
                                            </div>
                                            <div className={`text-[9px] ${medianReturn >= 0 ? "text-cyan-400/80" : "text-orange-400/80"}`}>
                                                Med: {medianReturn >= 0 ? "+" : ""}{medianReturn.toFixed(1)}%
                                            </div>
                                        </div>
                                    );
                                })}
                            </div>
                        </div>

                        {/* Fullscreen Modal for Cumulative Chart */}
                        {isFullscreen && cumulativeData && cumulativeData.data.length > 0 && (
                            <div
                                className="fixed inset-0 z-50 bg-black/95 backdrop-blur-md flex flex-col"
                                onClick={(e) => {
                                    if (e.target === e.currentTarget) setIsFullscreen(false);
                                }}
                            >
                                <div className="flex items-center justify-between p-4 border-b border-white/10">
                                    <div className="flex items-center gap-3">
                                        <h3 className="text-lg font-semibold text-white">Cumulative Seasonality Chart</h3>
                                        <div className="flex items-center gap-1 text-xs">
                                            <div className="w-3 h-2 rounded-sm bg-green-500/50" />
                                            <span className="text-slate-400">Cumulative Return</span>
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
                                <div
                                    className="flex-1 p-4 relative"
                                    onDoubleClick={handleZoomReset}
                                >
                                    <div className="absolute inset-0 flex items-center justify-center pointer-events-none z-0">
                                        <span className="text-[120px] font-bold text-white/[0.06] tracking-wider">
                                            AlphaNatt
                                        </span>
                                    </div>
                                    <ResponsiveContainer width="100%" height="100%">
                                        <ComposedChart
                                            data={zoomedCumulativeData}
                                            margin={{ top: 10, right: 10, left: 10, bottom: 30 }}
                                            onMouseDown={handleMouseDown}
                                            onMouseMove={handleMouseMove}
                                            onMouseUp={handleMouseUp}
                                        >
                                            <defs>
                                                <linearGradient id="cumulativeGradientPosFS" x1="0" y1="1" x2="0" y2="0">
                                                    <stop offset="0%" stopColor="#22c55e" stopOpacity={0.05} />
                                                    <stop offset="100%" stopColor="#22c55e" stopOpacity={0.3} />
                                                </linearGradient>
                                            </defs>
                                            <XAxis
                                                dataKey="day"
                                                stroke="#475569"
                                                fontSize={11}
                                                tickLine={false}
                                                axisLine={{ stroke: '#475569' }}
                                                ticks={[1, 32, 60, 91, 121, 152, 182, 213, 244, 274, 305, 335]}
                                                tickFormatter={(value) => {
                                                    const monthNames = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
                                                    const dayToMonth: Record<number, number> = {1: 0, 32: 1, 60: 2, 91: 3, 121: 4, 152: 5, 182: 6, 213: 7, 244: 8, 274: 9, 305: 10, 335: 11};
                                                    return monthNames[dayToMonth[value] ?? 0] || '';
                                                }}
                                                tick={{ fill: '#64748b', fontSize: 11 }}
                                                interval={0}
                                            />
                                            <YAxis
                                                stroke="#475569"
                                                fontSize={11}
                                                tickFormatter={(v) => `${v.toFixed(0)}%`}
                                                domain={['dataMin', 'dataMax']}
                                            />
                                            <Tooltip
                                                contentStyle={{ backgroundColor: "#1e293b", border: "1px solid rgba(255,255,255,0.1)", borderRadius: "8px" }}
                                                labelFormatter={(value) => `Day ${value}`}
                                                formatter={(value: number) => [`${value.toFixed(2)}%`, 'Cumulative']}
                                            />
                                            <ReferenceLine y={0} stroke="#64748b" strokeWidth={2} />
                                            <Area
                                                type="monotone"
                                                dataKey="cumulative_return"
                                                stroke="none"
                                                fill="url(#cumulativeGradientPosFS)"
                                                baseValue={0}
                                                isAnimationActive={false}
                                            />
                                            <Line
                                                type="monotone"
                                                dataKey="cumulative_return"
                                                stroke="#22c55e"
                                                strokeWidth={2.5}
                                                dot={false}
                                            />
                                            {refAreaLeft !== null && refAreaRight !== null && (
                                                <ReferenceArea
                                                    x1={refAreaLeft}
                                                    x2={refAreaRight}
                                                    stroke="rgba(78, 205, 196, 0.8)"
                                                    strokeWidth={1}
                                                    fill="rgba(78, 205, 196, 0.2)"
                                                    fillOpacity={0.3}
                                                />
                                            )}
                                        </ComposedChart>
                                    </ResponsiveContainer>
                                </div>
                            </div>
                        )}

                        {/* Cumulative Seasonality Chart */}
                        <div className="glass-card p-4">
                            <div className="flex items-center justify-between mb-3">
                                <div>
                                    <h3 className="text-sm font-semibold text-white">Cumulative Seasonality Chart</h3>
                                    <p className="text-[10px] text-white/60">Average daily % change cumulated across the year ({cumulativeData?.years_analyzed || 10}-year average)</p>
                                </div>
                                <div className="flex items-center gap-2">
                                    {isZoomed && (
                                        <span className="text-[10px] text-cyan-400">
                                            Zoomed • Double-click to reset
                                        </span>
                                    )}
                                    <button
                                        onClick={() => setIsFullscreen(true)}
                                        className="p-1.5 rounded-lg bg-white/5 border border-white/10 hover:bg-white/10 hover:border-purple-500/30 transition-all"
                                        title="View Fullscreen"
                                    >
                                        <Maximize2 className="w-3.5 h-3.5 text-slate-400 hover:text-purple-400" />
                                    </button>
                                </div>
                            </div>

                            {cumulativeLoading ? (
                                <div className="h-[280px] flex items-center justify-center">
                                    <div className="text-slate-400 text-sm">Loading chart data...</div>
                                </div>
                            ) : cumulativeData && cumulativeData.data.length > 0 ? (
                                <>
                                    <div className="h-[280px] relative overflow-hidden" onDoubleClick={handleZoomReset}>
                                        <div className="absolute inset-0 flex items-center justify-center pointer-events-none z-0">
                                            <span className="text-[60px] font-bold text-white/[0.06] tracking-wider">
                                                AlphaNatt
                                            </span>
                                        </div>

                                        <ResponsiveContainer width="100%" height="100%">
                                            <ComposedChart
                                                data={zoomedCumulativeData}
                                                margin={{ top: 10, right: 10, left: 10, bottom: 30 }}
                                                onMouseDown={handleMouseDown}
                                                onMouseMove={handleMouseMove}
                                                onMouseUp={handleMouseUp}
                                            >
                                                <defs>
                                                    <linearGradient id="cumulativeGradientPos" x1="0" y1="1" x2="0" y2="0">
                                                        <stop offset="0%" stopColor="#22c55e" stopOpacity={0.05} />
                                                        <stop offset="100%" stopColor="#22c55e" stopOpacity={0.3} />
                                                    </linearGradient>
                                                </defs>

                                                <XAxis
                                                    dataKey="day"
                                                    stroke="#475569"
                                                    fontSize={9}
                                                    tickLine={false}
                                                    axisLine={{ stroke: '#475569' }}
                                                    ticks={[1, 32, 60, 91, 121, 152, 182, 213, 244, 274, 305, 335]}
                                                    tickFormatter={(value) => {
                                                        const monthNames = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
                                                        const dayToMonth: Record<number, number> = {1: 0, 32: 1, 60: 2, 91: 3, 121: 4, 152: 5, 182: 6, 213: 7, 244: 8, 274: 9, 305: 10, 335: 11};
                                                        return monthNames[dayToMonth[value] ?? 0] || '';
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
                                                    labelFormatter={(value) => `Day ${value}`}
                                                    formatter={(value: number) => [`${value.toFixed(2)}%`, 'Cumulative']}
                                                />
                                                <ReferenceLine y={0} stroke="#64748b" strokeWidth={2} />

                                                <Area
                                                    type="monotone"
                                                    dataKey="cumulative_return"
                                                    stroke="none"
                                                    fill="url(#cumulativeGradientPos)"
                                                    baseValue={0}
                                                    isAnimationActive={false}
                                                />

                                                <Line
                                                    type="monotone"
                                                    dataKey="cumulative_return"
                                                    stroke="#22c55e"
                                                    strokeWidth={2}
                                                    dot={false}
                                                />

                                                {/* Zoom selection area */}
                                                {refAreaLeft !== null && refAreaRight !== null && (
                                                    <ReferenceArea
                                                        x1={refAreaLeft}
                                                        x2={refAreaRight}
                                                        stroke="rgba(78, 205, 196, 0.8)"
                                                        strokeWidth={1}
                                                        fill="rgba(78, 205, 196, 0.2)"
                                                        fillOpacity={0.3}
                                                    />
                                                )}
                                            </ComposedChart>
                                        </ResponsiveContainer>
                                    </div>

                                    <div className="flex items-center justify-between mt-3 text-[10px]">
                                        <div className="flex items-center gap-4">
                                            <div className="flex items-center gap-1">
                                                <div className="w-3 h-2 rounded-sm bg-green-500/50" />
                                                <span className="text-slate-400">Cumulative Return</span>
                                            </div>
                                        </div>
                                        <div className="text-white/60">
                                            Year-End: <span className={cumulativeData.data[cumulativeData.data.length - 1]?.cumulative_return >= 0 ? 'text-green-400' : 'text-red-400'}>
                                                {cumulativeData.data[cumulativeData.data.length - 1]?.cumulative_return >= 0 ? '+' : ''}{cumulativeData.data[cumulativeData.data.length - 1]?.cumulative_return.toFixed(2)}%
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

                            <div className="grid gap-1 mb-1" style={{ gridTemplateColumns: "50px repeat(12, 1fr)" }}>
                                <div className="text-[10px] text-slate-600 text-center">Year</div>
                                {MONTHS.map((m, idx) => (
                                    <div
                                        key={m}
                                        className={`text-[10px] text-center ${idx === currentMonth ? "text-green-400 font-bold" : "text-white/60"}`}
                                    >
                                        {m}
                                    </div>
                                ))}
                            </div>

                            {years.map((year) => {
                                const yearData = data.heatmap.find((d) => d.year === year);
                                return (
                                    <div
                                        key={year}
                                        className="grid gap-1 mb-1"
                                        style={{ gridTemplateColumns: "50px repeat(12, 1fr)" }}
                                    >
                                        <div className="text-[10px] text-slate-400 text-center py-1">{year}</div>
                                        {MONTHS.map((_, monthIdx) => {
                                            const monthKey = `month_${monthIdx + 1}` as keyof typeof yearData;
                                            const returnValue = yearData ? yearData[monthKey] as number | undefined : undefined;
                                            const isCurrentCell = year === new Date().getFullYear() && monthIdx === currentMonth;
                                            return (
                                                <div
                                                    key={monthIdx}
                                                    className={`h-7 rounded flex items-center justify-center text-[9px] font-medium transition-all hover:scale-105 cursor-default ${returnValue !== undefined && returnValue !== null ? getReturnColor(returnValue) : "bg-slate-800/50"
                                                        } ${isCurrentCell ? "ring-1 ring-white/50" : ""}`}
                                                    title={returnValue !== undefined && returnValue !== null ? `${year} ${MONTHS[monthIdx]}: ${returnValue.toFixed(1)}%` : "No data"}
                                                >
                                                    {returnValue !== undefined && returnValue !== null ? `${returnValue > 0 ? "+" : ""}${returnValue.toFixed(2)}` : "—"}
                                                </div>
                                            );
                                        })}
                                    </div>
                                );
                            })}

                            {/* Average Row */}
                            <div
                                className="grid gap-1 mt-2 pt-2 border-t border-white/5"
                                style={{ gridTemplateColumns: "50px repeat(12, 1fr)" }}
                            >
                                <div className="text-[10px] text-slate-400 text-center py-1 font-medium">AVG</div>
                                {data.monthly_averages.map((m, idx) => (
                                    <div
                                        key={idx}
                                        className={`h-7 rounded flex items-center justify-center text-[9px] font-bold ${getReturnColor(m.avg_return)}`}
                                    >
                                        {m.avg_return > 0 ? "+" : ""}{m.avg_return.toFixed(2)}
                                    </div>
                                ))}
                            </div>

                            {/* Median Row */}
                            {data.monthly_medians && (
                                <div
                                    className="grid gap-1 mt-1"
                                    style={{ gridTemplateColumns: "50px repeat(12, 1fr)" }}
                                >
                                    <div className="text-[10px] text-slate-400 text-center py-1 font-medium">MED</div>
                                    {data.monthly_medians.map((m, idx) => (
                                        <div
                                            key={idx}
                                            className={`h-7 rounded flex items-center justify-center text-[9px] font-bold ${getReturnColor(m.median_return)}`}
                                        >
                                            {m.median_return > 0 ? "+" : ""}{m.median_return.toFixed(2)}
                                        </div>
                                    ))}
                                </div>
                            )}
                        </div>
                    </motion.div>

                    {/* Description Section */}
                    <motion.div
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.3, delay: 0.2 }}
                        className="mt-4 p-4 rounded-xl border border-white/10 bg-black/30"
                    >
                        <h3 className="text-sm font-semibold text-white mb-2">Bitcoin Seasonality Explained</h3>
                        <p className="text-xs text-slate-400 mb-3">
                            Bitcoin Seasonality shows historical monthly return patterns based on 10+ years of data.
                            This analysis helps identify months that have historically performed well versus those showing weakness.
                        </p>

                        <h4 className="text-xs font-semibold text-white/80 mb-1">Reading the Charts:</h4>
                        <ul className="text-[11px] text-slate-400 space-y-1 mb-3">
                            <li><span className="text-green-400">Green months:</span> Historically positive returns - favorable periods</li>
                            <li><span className="text-red-400">Red months:</span> Historically negative returns - periods of weakness</li>
                            <li><span className="text-cyan-400">Current month:</span> Highlighted with a ring indicator</li>
                        </ul>

                        <h4 className="text-xs font-semibold text-white/80 mb-1">Key Components:</h4>
                        <ul className="text-[11px] space-y-1">
                            <li><span className="text-white">Monthly Statistics:</span> <span className="text-slate-400">Average and median returns for each month</span></li>
                            <li><span className="text-white">Cumulative Chart:</span> <span className="text-slate-400">Daily cumulative returns throughout the year</span></li>
                            <li><span className="text-white">Heatmap:</span> <span className="text-slate-400">Year-by-year breakdown of monthly performance</span></li>
                        </ul>

                        <p className="text-[10px] text-white/40 mt-3">
                            Note: Past performance is not indicative of future results. Use as a timing guide, not a guarantee.
                        </p>
                    </motion.div>
                </ChartGate>
            )}
        </div>
    );
}
