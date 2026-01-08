"use client";

import { useEffect, useState, useMemo } from "react";
import { motion } from "framer-motion";
import { Activity, RefreshCw, TrendingUp, TrendingDown, Minus, Maximize2, Minimize2 } from "lucide-react";
import { API_BASE_URL } from "@/config/api";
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

interface ProbableRange {
    lower: number;
    upper: number;
    lower_pct: number;
    upper_pct: number;
}

interface HistoricalDataPoint {
    date: string;
    price: number;
    signal: number;
    upper_band: number;
    lower_band: number;
}

interface Statistics {
    bullish_count: number;
    bearish_count: number;
    neutral_count: number;
    bullish_avg_drawdown: number;
    bearish_avg_drawdown: number;
    neutral_avg_drawdown: number;
}

interface VAMSData {
    asset: string;
    ticker: string;
    current_price: number;
    current_signal: number;
    signal_label: string;
    signal_color: string;
    probable_range: ProbableRange;
    historical_data: HistoricalDataPoint[];
    statistics: Statistics;
    last_updated: string;
}

// Signal colors
const COLORS = {
    bullish: "#22c55e",
    neutral: "#eab308",
    bearish: "#ef4444",
};

export default function VAMSChart() {
    const [data, setData] = useState<VAMSData | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);
    const [activeAsset, setActiveAsset] = useState<"bitcoin" | "ethereum">("bitcoin");

    // Fullscreen and zoom state
    const [isFullscreen, setIsFullscreen] = useState(false);
    const [refAreaLeft, setRefAreaLeft] = useState<string | null>(null);
    const [refAreaRight, setRefAreaRight] = useState<string | null>(null);
    const [zoomLeft, setZoomLeft] = useState<string | null>(null);
    const [zoomRight, setZoomRight] = useState<string | null>(null);

    const fetchData = async (asset: string) => {
        setLoading(true);
        try {
            const res = await fetch(`${API_BASE_URL}/api/vams/data?asset=${asset}&days=1825`);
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
        fetchData(activeAsset);
    }, [activeAsset]);

    // Process chart data - add colored zone segments
    const chartData = useMemo(() => {
        if (!data) return [];
        return data.historical_data.map((point) => ({
            date: point.date,
            price: point.price,
            signal: point.signal,
            upper_band: point.upper_band,
            lower_band: point.lower_band,
        }));
    }, [data]);

    // Zoomed data
    const zoomedChartData = useMemo(() => {
        if (!zoomLeft || !zoomRight) return chartData;
        const leftIdx = chartData.findIndex(d => d.date === zoomLeft);
        const rightIdx = chartData.findIndex(d => d.date === zoomRight);
        if (leftIdx === -1 || rightIdx === -1) return chartData;
        const start = Math.min(leftIdx, rightIdx);
        const end = Math.max(leftIdx, rightIdx);
        return chartData.slice(start, end + 1);
    }, [chartData, zoomLeft, zoomRight]);

    // Recent data for bottom chart (last 90 days)
    const recentChartData = useMemo(() => {
        if (!data) return [];
        const recent = data.historical_data.slice(-90);
        return recent.map((point) => ({
            date: point.date,
            price: point.price,
            signal: point.signal,
            upper_band: point.upper_band,
            lower_band: point.lower_band,
        }));
    }, [data]);

    // Generate signal zone segments for background coloring
    const signalZones = useMemo(() => {
        if (zoomedChartData.length === 0) return [];

        const zones: { start: string; end: string; signal: number }[] = [];
        let currentZone = { start: zoomedChartData[0].date, signal: zoomedChartData[0].signal };

        for (let i = 1; i < zoomedChartData.length; i++) {
            if (zoomedChartData[i].signal !== currentZone.signal) {
                zones.push({
                    start: currentZone.start,
                    end: zoomedChartData[i - 1].date,
                    signal: currentZone.signal,
                });
                currentZone = { start: zoomedChartData[i].date, signal: zoomedChartData[i].signal };
            }
        }
        // Push the last zone
        zones.push({
            start: currentZone.start,
            end: zoomedChartData[zoomedChartData.length - 1].date,
            signal: currentZone.signal,
        });

        return zones;
    }, [zoomedChartData]);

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
        if (refAreaLeft && refAreaRight && refAreaLeft !== refAreaRight) {
            const leftIdx = chartData.findIndex(d => d.date === refAreaLeft);
            const rightIdx = chartData.findIndex(d => d.date === refAreaRight);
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

    const getSignalIcon = (signal: number) => {
        if (signal >= 2) return <TrendingUp className="w-5 h-5" />;
        if (signal <= -2) return <TrendingDown className="w-5 h-5" />;
        return <Minus className="w-5 h-5" />;
    };

    const getSignalColor = (signal: number) => {
        if (signal >= 2) return COLORS.bullish;
        if (signal <= -2) return COLORS.bearish;
        return COLORS.neutral;
    };

    const getZoneColor = (signal: number) => {
        if (signal >= 2) return COLORS.bullish;
        if (signal <= -2) return COLORS.bearish;
        return COLORS.neutral;
    };

    // Custom tooltip
    const CustomTooltip = ({ active, payload, label }: any) => {
        if (active && payload && payload.length) {
            const price = payload.find((p: any) => p.dataKey === "price")?.value;
            const signal = payload.find((p: any) => p.dataKey === "signal")?.value;
            const upper = payload.find((p: any) => p.dataKey === "upper_band")?.value;
            const lower = payload.find((p: any) => p.dataKey === "lower_band")?.value;
            const signalColor = getSignalColor(signal || 0);
            const signalLabel = signal >= 2 ? "BULLISH" : signal <= -2 ? "BEARISH" : "NEUTRAL";

            return (
                <div className="bg-black/95 border border-white/20 rounded-lg p-3 backdrop-blur-sm shadow-xl">
                    <p className="text-[10px] text-white/60 mb-2">{label}</p>
                    <div className="space-y-1">
                        <div className="flex items-center justify-between gap-4">
                            <span className="text-xs text-white/60">Price:</span>
                            <span className="text-sm font-bold text-white">
                                ${price?.toLocaleString()}
                            </span>
                        </div>
                        <div className="flex items-center justify-between gap-4">
                            <span className="text-xs text-white/60">VAMS:</span>
                            <span className="text-sm font-bold" style={{ color: signalColor }}>
                                {signal} ({signalLabel})
                            </span>
                        </div>
                        <div className="flex items-center justify-between gap-4 pt-1 border-t border-white/10">
                            <span className="text-xs text-white/60">Range:</span>
                            <span className="text-xs text-white/80">
                                ${lower?.toLocaleString()} - ${upper?.toLocaleString()}
                            </span>
                        </div>
                    </div>
                </div>
            );
        }
        return null;
    };

    // Chart rendering helper
    const renderChart = (chartDataToUse: any[], height: string, showBands: boolean = true) => (
        <div className="h-full w-full">
            <ResponsiveContainer width="100%" height="100%">
                <ComposedChart
                    data={chartDataToUse}
                    margin={{ top: 15, right: 55, bottom: 25, left: 35 }}
                    onMouseDown={handleMouseDown}
                    onMouseMove={handleMouseMove}
                    onMouseUp={handleMouseUp}
                >
                    {/* Background signal zones */}
                    {signalZones.map((zone, idx) => (
                        <ReferenceArea
                            key={idx}
                            x1={zone.start}
                            x2={zone.end}
                            fill={getZoneColor(zone.signal)}
                            fillOpacity={0.3}
                        />
                    ))}

                    <XAxis
                        dataKey="date"
                        stroke="#475569"
                        fontSize={9}
                        tickFormatter={(value) => {
                            const date = new Date(value);
                            const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
                            return `${months[date.getMonth()]} '${date.getFullYear().toString().slice(-2)}`;
                        }}
                        interval={Math.max(1, Math.floor(chartDataToUse.length / 8))}
                        axisLine={{ stroke: "#475569" }}
                        tickLine={{ stroke: "#475569" }}
                        tick={{ fill: "#94a3b8" }}
                    />

                    <YAxis
                        stroke="#475569"
                        fontSize={9}
                        domain={["dataMin", "dataMax"]}
                        scale="log"
                        axisLine={{ stroke: "#475569", strokeWidth: 1 }}
                        tickLine={{ stroke: "#475569" }}
                        tick={{ fill: "#fff" }}
                        tickFormatter={(v) => {
                            if (v >= 1000) return `$${(v / 1000).toFixed(0)}K`;
                            return `$${v.toFixed(0)}`;
                        }}
                    />

                    <Tooltip content={<CustomTooltip />} />

                    {/* Probable range bands */}
                    {showBands && (
                        <>
                            <Line
                                type="monotone"
                                dataKey="upper_band"
                                stroke="#ef4444"
                                strokeWidth={1.5}
                                strokeDasharray="4 4"
                                dot={false}
                                connectNulls
                                isAnimationActive={false}
                            />
                            <Line
                                type="monotone"
                                dataKey="lower_band"
                                stroke="#22c55e"
                                strokeWidth={1.5}
                                strokeDasharray="4 4"
                                dot={false}
                                connectNulls
                                isAnimationActive={false}
                            />
                        </>
                    )}

                    {/* Price line */}
                    <Line
                        type="monotone"
                        dataKey="price"
                        stroke="#ffffff"
                        strokeWidth={2}
                        dot={false}
                        connectNulls
                        isAnimationActive={false}
                    />

                    {/* Zoom selection area */}
                    {refAreaLeft && refAreaRight && (
                        <ReferenceArea
                            x1={refAreaLeft}
                            x2={refAreaRight}
                            stroke="rgba(82, 183, 136, 0.8)"
                            strokeWidth={1}
                            fill="rgba(82, 183, 136, 0.2)"
                            fillOpacity={0.3}
                        />
                    )}
                </ComposedChart>
            </ResponsiveContainer>
        </div>
    );

    return (
        <div className="p-3 lg:p-4 min-h-full pb-24">
            {/* Header */}
            <motion.div
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.3 }}
                className="mb-2"
            >
                <div className="flex items-center justify-between">
                    <div className="flex items-center gap-3">
                        <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-green-500/20 to-red-500/20 border border-green-500/30 flex items-center justify-center">
                            <Activity className="w-4 h-4 text-green-400" />
                        </div>
                        <div>
                            <h1 className="text-lg font-bold">
                                <span className="text-green-400">VAMS</span>{" "}
                                <span className="text-white">& Probable Range</span>
                            </h1>
                            <p className="text-[9px] text-white/60">
                                Volatility-Adjusted Momentum Signal (42 Macro Style)
                            </p>
                        </div>
                    </div>
                    <div className="flex items-center gap-2">
                        <span className="text-[9px] text-white/40 italic">
                            Drag to zoom. Double-click to reset.
                        </span>
                        <button
                            onClick={() => setIsFullscreen(true)}
                            className="p-1.5 rounded-lg bg-white/5 border border-white/10 hover:bg-white/10 hover:border-green-500/30 transition-all"
                            title="View Fullscreen"
                        >
                            <Maximize2 className="w-3.5 h-3.5 text-slate-400 hover:text-green-400" />
                        </button>
                        <button
                            onClick={() => fetchData(activeAsset)}
                            disabled={loading}
                            className="p-1.5 rounded-lg bg-white/5 border border-white/10 hover:bg-white/10 transition-all"
                        >
                            <RefreshCw className={`w-3.5 h-3.5 text-slate-400 ${loading ? "animate-spin" : ""}`} />
                        </button>
                    </div>
                </div>
            </motion.div>

            {/* Asset Tabs */}
            <motion.div
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.3, delay: 0.05 }}
                className="flex gap-2 mb-3"
            >
                <button
                    onClick={() => setActiveAsset("bitcoin")}
                    className={`px-4 py-2 rounded-lg text-sm font-semibold transition-all ${
                        activeAsset === "bitcoin"
                            ? "bg-orange-500/20 border border-orange-500/50 text-orange-400"
                            : "bg-white/5 border border-white/10 text-white/60 hover:bg-white/10"
                    }`}
                >
                    Bitcoin (BTC)
                </button>
                <button
                    onClick={() => setActiveAsset("ethereum")}
                    className={`px-4 py-2 rounded-lg text-sm font-semibold transition-all ${
                        activeAsset === "ethereum"
                            ? "bg-blue-500/20 border border-blue-500/50 text-blue-400"
                            : "bg-white/5 border border-white/10 text-white/60 hover:bg-white/10"
                    }`}
                >
                    Ethereum (ETH)
                </button>
            </motion.div>

            {/* Loading */}
            {loading && !data && (
                <div className="glass-card p-8 text-center flex items-center justify-center" style={{ height: "calc(100vh - 300px)", minHeight: "400px" }}>
                    <div>
                        <RefreshCw className="w-8 h-8 text-green-400 animate-spin mx-auto mb-3" />
                        <p className="text-slate-400 text-sm">Calculating VAMS Signal...</p>
                    </div>
                </div>
            )}

            {/* Error */}
            {error && (
                <div className="glass-card p-3 border-red-500/30 mb-2 text-sm">
                    <p className="text-red-400">Error: {error}</p>
                </div>
            )}

            {/* Main Content */}
            {data && (
                <>
                    {/* Signal Card */}
                    <motion.div
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.3, delay: 0.1 }}
                        className="glass-card p-3 mb-3"
                    >
                        <div className="flex items-center justify-between">
                            <div className="flex items-center gap-4">
                                <div
                                    className="w-12 h-12 rounded-xl flex items-center justify-center"
                                    style={{ backgroundColor: `${data.signal_color}20` }}
                                >
                                    <span style={{ color: data.signal_color }}>
                                        {getSignalIcon(data.current_signal)}
                                    </span>
                                </div>
                                <div>
                                    <div className="text-[8px] uppercase tracking-wider text-slate-500">
                                        {data.ticker} VAMS Signal
                                    </div>
                                    <div
                                        className="text-2xl font-bold"
                                        style={{ color: data.signal_color }}
                                    >
                                        {data.signal_label}
                                    </div>
                                    <div className="text-xs text-white/60">
                                        Score: {data.current_signal}
                                    </div>
                                </div>
                            </div>
                            <div className="text-right">
                                <div className="text-[8px] uppercase tracking-wider text-slate-500">
                                    Current Price
                                </div>
                                <div className="text-2xl font-bold text-white">
                                    ${data.current_price.toLocaleString()}
                                </div>
                                <div className="text-xs text-white/60">
                                    Range: ${data.probable_range.lower.toLocaleString()} - ${data.probable_range.upper.toLocaleString()}
                                </div>
                            </div>
                        </div>
                    </motion.div>

                    {/* Statistics Row */}
                    <motion.div
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.3, delay: 0.15 }}
                        className="grid grid-cols-3 gap-2 mb-3"
                    >
                        <div className="glass-card p-2 text-center">
                            <div className="text-[9px] text-white/50 mb-1">Bullish Avg DD</div>
                            <div className="text-lg font-bold" style={{ color: COLORS.bullish }}>
                                {data.statistics.bullish_avg_drawdown}%
                            </div>
                            <div className="text-[8px] text-white/40">n={data.statistics.bullish_count}</div>
                        </div>
                        <div className="glass-card p-2 text-center">
                            <div className="text-[9px] text-white/50 mb-1">Neutral Avg DD</div>
                            <div className="text-lg font-bold" style={{ color: COLORS.neutral }}>
                                {data.statistics.neutral_avg_drawdown}%
                            </div>
                            <div className="text-[8px] text-white/40">n={data.statistics.neutral_count}</div>
                        </div>
                        <div className="glass-card p-2 text-center">
                            <div className="text-[9px] text-white/50 mb-1">Bearish Avg DD</div>
                            <div className="text-lg font-bold" style={{ color: COLORS.bearish }}>
                                {data.statistics.bearish_avg_drawdown}%
                            </div>
                            <div className="text-[8px] text-white/40">n={data.statistics.bearish_count}</div>
                        </div>
                    </motion.div>

                    {/* Fullscreen Modal */}
                    {isFullscreen && chartData.length > 0 && (
                        <div
                            className="fixed inset-0 z-50 bg-black/95 backdrop-blur-md flex flex-col"
                            onClick={(e) => {
                                if (e.target === e.currentTarget) setIsFullscreen(false);
                            }}
                        >
                            <div className="flex items-center justify-between p-4 border-b border-white/10">
                                <div className="flex items-center gap-3">
                                    <h3 className="text-lg font-semibold text-white">
                                        VAMS - {data.ticker}
                                    </h3>
                                    {isZoomed && (
                                        <span className="text-xs text-green-400 ml-4">
                                            Zoomed - Double-click to reset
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
                                    <span className="text-[120px] font-bold text-white/[0.04] tracking-wider">
                                        AlphaNatt
                                    </span>
                                </div>
                                {renderChart(zoomedChartData, "100%")}
                            </div>
                        </div>
                    )}

                    {/* Main Chart */}
                    {chartData.length > 0 && (
                        <motion.div
                            initial={{ opacity: 0, y: 10 }}
                            animate={{ opacity: 1, y: 0 }}
                            transition={{ duration: 0.3, delay: 0.2 }}
                            className="glass-card rounded-xl overflow-hidden border border-white/10 relative mb-3"
                            style={{ height: "350px" }}
                            onDoubleClick={handleZoomReset}
                        >
                            {/* AlphaNatt Watermark */}
                            <div className="absolute inset-0 flex items-center justify-center pointer-events-none z-10">
                                <span className="text-[40px] font-bold text-white/[0.04] tracking-widest uppercase">
                                    AlphaNatt
                                </span>
                            </div>

                            {renderChart(zoomedChartData, "100%")}

                            {/* Bottom Legend */}
                            <div className="absolute bottom-0 left-0 right-0 flex items-center justify-center gap-6 py-1.5 bg-black/70 backdrop-blur-sm border-t border-white/10">
                                <div className="flex items-center gap-1.5">
                                    <div className="w-3 h-0.5 bg-white rounded-full"></div>
                                    <span className="text-[9px] text-white/60">{data.ticker} Price</span>
                                </div>
                                <div className="flex items-center gap-1.5">
                                    <div className="w-3 h-0.5 bg-red-500" style={{ borderStyle: "dashed" }}></div>
                                    <span className="text-[9px] text-white/60">Upper Range</span>
                                </div>
                                <div className="flex items-center gap-1.5">
                                    <div className="w-3 h-0.5 bg-green-500" style={{ borderStyle: "dashed" }}></div>
                                    <span className="text-[9px] text-white/60">Lower Range</span>
                                </div>
                                <div className="flex items-center gap-1.5">
                                    <div className="w-3 h-3 rounded-sm" style={{ background: `linear-gradient(to right, ${COLORS.bullish}, ${COLORS.neutral}, ${COLORS.bearish})` }}></div>
                                    <span className="text-[9px] text-white/60">VAMS Zone</span>
                                </div>
                            </div>
                        </motion.div>
                    )}

                    {/* Recent Period Chart */}
                    {recentChartData.length > 0 && (
                        <motion.div
                            initial={{ opacity: 0, y: 10 }}
                            animate={{ opacity: 1, y: 0 }}
                            transition={{ duration: 0.3, delay: 0.25 }}
                            className="glass-card rounded-xl overflow-hidden border border-white/10 relative mb-4"
                            style={{ height: "200px" }}
                        >
                            <div className="absolute top-2 left-3 z-20">
                                <span className="text-[10px] font-semibold text-white/60">Recent 90 Days</span>
                            </div>

                            <div className="h-full w-full pt-4">
                                <ResponsiveContainer width="100%" height="100%">
                                    <ComposedChart
                                        data={recentChartData}
                                        margin={{ top: 15, right: 55, bottom: 25, left: 35 }}
                                    >
                                        {/* Background zones for recent data */}
                                        {(() => {
                                            const zones: { start: string; end: string; signal: number }[] = [];
                                            if (recentChartData.length === 0) return null;

                                            let currentZone = { start: recentChartData[0].date, signal: recentChartData[0].signal };
                                            for (let i = 1; i < recentChartData.length; i++) {
                                                if (recentChartData[i].signal !== currentZone.signal) {
                                                    zones.push({
                                                        start: currentZone.start,
                                                        end: recentChartData[i - 1].date,
                                                        signal: currentZone.signal,
                                                    });
                                                    currentZone = { start: recentChartData[i].date, signal: recentChartData[i].signal };
                                                }
                                            }
                                            zones.push({
                                                start: currentZone.start,
                                                end: recentChartData[recentChartData.length - 1].date,
                                                signal: currentZone.signal,
                                            });

                                            return zones.map((zone, idx) => (
                                                <ReferenceArea
                                                    key={idx}
                                                    x1={zone.start}
                                                    x2={zone.end}
                                                    fill={getZoneColor(zone.signal)}
                                                    fillOpacity={0.3}
                                                />
                                            ));
                                        })()}

                                        <XAxis
                                            dataKey="date"
                                            stroke="#475569"
                                            fontSize={8}
                                            tickFormatter={(value) => {
                                                const date = new Date(value);
                                                return `${date.getMonth() + 1}/${date.getDate()}`;
                                            }}
                                            interval={Math.floor(recentChartData.length / 6)}
                                            axisLine={{ stroke: "#475569" }}
                                            tickLine={{ stroke: "#475569" }}
                                            tick={{ fill: "#94a3b8" }}
                                        />

                                        <YAxis
                                            stroke="#475569"
                                            fontSize={8}
                                            domain={["dataMin", "dataMax"]}
                                            axisLine={{ stroke: "#475569", strokeWidth: 1 }}
                                            tickLine={{ stroke: "#475569" }}
                                            tick={{ fill: "#fff" }}
                                            tickFormatter={(v) => {
                                                if (v >= 1000) return `$${(v / 1000).toFixed(0)}K`;
                                                return `$${v.toFixed(0)}`;
                                            }}
                                        />

                                        <Tooltip content={<CustomTooltip />} />

                                        {/* Probable range bands */}
                                        <Line
                                            type="monotone"
                                            dataKey="upper_band"
                                            stroke="#ef4444"
                                            strokeWidth={1.5}
                                            strokeDasharray="4 4"
                                            dot={false}
                                            connectNulls
                                            isAnimationActive={false}
                                        />
                                        <Line
                                            type="monotone"
                                            dataKey="lower_band"
                                            stroke="#22c55e"
                                            strokeWidth={1.5}
                                            strokeDasharray="4 4"
                                            dot={false}
                                            connectNulls
                                            isAnimationActive={false}
                                        />

                                        {/* Price line */}
                                        <Line
                                            type="monotone"
                                            dataKey="price"
                                            stroke="#ffffff"
                                            strokeWidth={2}
                                            dot={false}
                                            connectNulls
                                            isAnimationActive={false}
                                        />
                                    </ComposedChart>
                                </ResponsiveContainer>
                            </div>
                        </motion.div>
                    )}

                    {/* Description */}
                    <motion.div
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.3, delay: 0.3 }}
                        className="p-4 rounded-xl border border-white/10 bg-black/30"
                    >
                        <h3 className="text-sm font-semibold text-white mb-2">Volatility-Adjusted Momentum Signal (VAMS)</h3>
                        <p className="text-xs text-slate-400 mb-3">
                            VAMS is a risk-adjusted momentum indicator inspired by 42 Macro methodology.
                            It divides momentum by volatility, then applies Z-score normalization and EMA smoothing to identify favorable risk/reward regimes.
                        </p>

                        <h4 className="text-xs font-semibold text-white/80 mb-1">Calculation:</h4>
                        <ul className="text-[11px] text-slate-400 space-y-0.5 mb-3">
                            <li><span className="text-[#52b788]">Momentum:</span> 21-day SMA of log returns, annualized</li>
                            <li><span className="text-[#52b788]">Volatility:</span> 21-day standard deviation of returns, annualized</li>
                            <li><span className="text-[#52b788]">Raw VAMS:</span> Momentum / Volatility (risk-adjusted)</li>
                            <li><span className="text-[#52b788]">Final Signal:</span> Z-score normalized and EMA smoothed with dynamic thresholds</li>
                        </ul>

                        <h4 className="text-xs font-semibold text-white/80 mb-1">Signal Interpretation:</h4>
                        <ul className="text-[11px] space-y-1">
                            <li><span style={{ color: COLORS.bullish }}>Bullish (+2):</span> <span className="text-slate-400">Strong positive risk-adjusted momentum - favorable for longs</span></li>
                            <li><span style={{ color: COLORS.neutral }}>Neutral (0):</span> <span className="text-slate-400">Mixed signals - momentum and volatility diverging</span></li>
                            <li><span style={{ color: COLORS.bearish }}>Bearish (-2):</span> <span className="text-slate-400">Negative risk-adjusted momentum - elevated drawdown risk</span></li>
                        </ul>

                        <h4 className="text-xs font-semibold text-white/80 mt-3 mb-1">Probable Range:</h4>
                        <p className="text-[11px] text-slate-400">
                            The dashed lines show the probable trading range based on 2x ATR (Average True Range).
                            Price exceeding these bounds often signals overbought/oversold conditions.
                        </p>
                    </motion.div>
                </>
            )}
        </div>
    );
}
