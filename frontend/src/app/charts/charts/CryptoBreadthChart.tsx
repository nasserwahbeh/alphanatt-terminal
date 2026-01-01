"use client";

import { useEffect, useState, useMemo } from "react";
import { API_BASE_URL } from "@/config/api";
import { motion } from "framer-motion";
import { Users, RefreshCw } from "lucide-react";
import {
    Line,
    XAxis,
    YAxis,
    Tooltip,
    ResponsiveContainer,
    ReferenceLine,
    ComposedChart,
    ReferenceArea,
} from "recharts";

interface BreadthDataPoint {
    date: string;
    breadth_50: number;
    breadth_200: number;
    price: number;
}

interface BreadthData {
    data: BreadthDataPoint[];
    current_breadth_50: number;
    current_breadth_200: number;
    current_btc_price: number;
    coins_tracked: number;
    last_updated: string;
}

// Capriole-inspired zone colors
const ZONE_COLORS = {
    extremeOversold: "#0f5132",
    oversold: "#198754",
    neutral: "#c4a000",
    overbought: "#fd7e14",
    extremeOverbought: "#dc3545"
};

export default function CryptoBreadthChart() {
    const [data, setData] = useState<BreadthData | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);

    const fetchData = async () => {
        setLoading(true);
        try {
            const res = await fetch(`${API_BASE_URL}/api/crypto-breadth/data?days=365`);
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

    // Y-axis: 0 to 1 (percentage)
    const Y_MIN = 0;
    const Y_MAX = 1;

    // Process data
    const chartData = useMemo(() => {
        if (!data) return [];
        return data.data.map((point) => ({
            date: point.date,
            breadth50: point.breadth_50,
            breadth200: point.breadth_200,
            price: point.price,
        }));
    }, [data]);

    const getZoneColor = (breadth: number) => {
        if (breadth < 0.2) return ZONE_COLORS.extremeOversold;
        if (breadth < 0.4) return ZONE_COLORS.oversold;
        if (breadth < 0.6) return ZONE_COLORS.neutral;
        if (breadth < 0.8) return ZONE_COLORS.overbought;
        return ZONE_COLORS.extremeOverbought;
    };

    const getZoneName = (breadth: number) => {
        if (breadth < 0.2) return "Extreme Oversold";
        if (breadth < 0.4) return "Oversold";
        if (breadth < 0.6) return "Neutral";
        if (breadth < 0.8) return "Overbought";
        return "Extreme Overbought";
    };

    const CustomTooltip = ({ active, payload, label }: any) => {
        if (active && payload && payload.length) {
            const breadth50 = payload.find((p: any) => p.dataKey === "breadth50")?.value;
            const breadth200 = payload.find((p: any) => p.dataKey === "breadth200")?.value;
            const price = payload.find((p: any) => p.dataKey === "price")?.value;

            return (
                <div className="bg-black/95 border border-white/20 rounded-lg p-3 backdrop-blur-sm shadow-xl">
                    <p className="text-[10px] text-white/60 mb-2">{label}</p>
                    <div className="space-y-1">
                        <div className="flex items-center justify-between gap-4">
                            <span className="text-xs text-white/60">Breadth 50:</span>
                            <span className="text-sm font-bold text-cyan-400">
                                {(breadth50 * 100)?.toFixed(1)}%
                            </span>
                        </div>
                        <div className="flex items-center justify-between gap-4">
                            <span className="text-xs text-white/60">Breadth 200:</span>
                            <span className="text-sm font-bold text-orange-400">
                                {(breadth200 * 100)?.toFixed(1)}%
                            </span>
                        </div>
                        {price && (
                            <div className="flex items-center justify-between gap-4 pt-1 border-t border-white/10">
                                <span className="text-xs text-white/60">BTC:</span>
                                <span className="text-sm font-semibold text-white">
                                    ${price.toLocaleString()}
                                </span>
                            </div>
                        )}
                    </div>
                </div>
            );
        }
        return null;
    };

    // Y-axis ticks: 0 to 1 in 0.1 increments
    const yAxisTicks = [0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0];

    return (
        <div className="p-3 lg:p-4 min-h-full pb-24">
            {/* Compact Header */}
            <motion.div
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.3 }}
                className="mb-2"
            >
                <div className="flex items-center justify-between">
                    <div className="flex items-center gap-3">
                        <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-green-500/20 to-cyan-500/20 border border-green-500/30 flex items-center justify-center">
                            <Users className="w-4 h-4 text-green-400" />
                        </div>
                        <div>
                            <h1 className="text-lg font-bold">
                                <span className="text-green-400">Crypto</span>{" "}
                                <span className="text-white">Breadth</span>
                            </h1>
                            <p className="text-[9px] text-white/60">
                                % of Altcoins Above Moving Averages
                            </p>
                        </div>
                    </div>
                    <button
                        onClick={fetchData}
                        disabled={loading}
                        className="p-1.5 rounded-lg bg-white/5 border border-white/10 hover:bg-white/10 transition-all"
                    >
                        <RefreshCw className={`w-3.5 h-3.5 text-slate-400 ${loading ? "animate-spin" : ""}`} />
                    </button>
                </div>
            </motion.div>

            {/* Compact Current Value */}
            {data && (
                <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.3, delay: 0.1 }}
                    className="glass-card p-2 mb-2"
                >
                    <div className="flex items-center justify-between">
                        <div className="flex gap-6">
                            <div>
                                <div className="text-[8px] uppercase tracking-wider text-slate-500">
                                    Breadth 50
                                </div>
                                <div className="text-2xl font-bold text-cyan-400">
                                    {(data.current_breadth_50 * 100).toFixed(1)}%
                                </div>
                            </div>
                            <div>
                                <div className="text-[8px] uppercase tracking-wider text-slate-500">
                                    Breadth 200
                                </div>
                                <div className="text-2xl font-bold text-orange-400">
                                    {(data.current_breadth_200 * 100).toFixed(1)}%
                                </div>
                            </div>
                        </div>
                        <div className="text-right">
                            <div
                                className="px-2 py-1 rounded-lg text-xs font-semibold"
                                style={{
                                    backgroundColor: `${getZoneColor(data.current_breadth_50)}20`,
                                    color: getZoneColor(data.current_breadth_50),
                                    border: `1px solid ${getZoneColor(data.current_breadth_50)}40`,
                                }}
                            >
                                {getZoneName(data.current_breadth_50)}
                            </div>
                            <div className="text-[8px] text-slate-500 mt-1">
                                {data.coins_tracked} altcoins tracked
                            </div>
                        </div>
                    </div>
                </motion.div>
            )}

            {/* Loading */}
            {loading && !data && (
                <div className="glass-card p-8 text-center flex items-center justify-center" style={{ height: "calc(100vh - 220px)", minHeight: "500px" }}>
                    <div>
                        <div className="animate-pulse text-2xl mb-2">📊</div>
                        <p className="text-slate-400 text-sm">Loading Crypto Breadth data...</p>
                    </div>
                </div>
            )}

            {/* Error */}
            {error && (
                <div className="glass-card p-3 border-red-500/30 mb-2 text-sm">
                    <p className="text-red-400">Error: {error}</p>
                </div>
            )}

            {/* Main Chart */}
            {data && chartData.length > 0 && (
                <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.3, delay: 0.2 }}
                    className="rounded-xl overflow-hidden border border-white/10 relative"
                    style={{ backgroundColor: "#0d0d0d", height: "calc(100vh - 220px)", minHeight: "500px" }}
                >
                    {/* AlphaNatt Watermark */}
                    <div className="absolute inset-0 flex items-center justify-center pointer-events-none z-10">
                        <span className="text-[40px] font-bold text-white/[0.03] tracking-widest uppercase">
                            AlphaNatt
                        </span>
                    </div>

                    <div className="h-full w-full">
                        <ResponsiveContainer width="100%" height="100%">
                            <ComposedChart data={chartData} margin={{ top: 15, right: 55, bottom: 25, left: 40 }}>
                                {/* Background Zone Bands */}
                                {/* Extreme Overbought: 0.8-1.0 */}
                                <ReferenceArea
                                    yAxisId="left"
                                    y1={0.8}
                                    y2={1.0}
                                    fill="#4a1a1a"
                                    fillOpacity={0.6}
                                    label={{ value: "Extreme Overbought", position: "insideLeft", fill: "#aaa", fontSize: 10 }}
                                />
                                {/* Overbought: 0.6-0.8 */}
                                <ReferenceArea
                                    yAxisId="left"
                                    y1={0.6}
                                    y2={0.8}
                                    fill="#3d2d1a"
                                    fillOpacity={0.4}
                                    label={{ value: "Overbought", position: "insideLeft", fill: "#aaa", fontSize: 10 }}
                                />
                                {/* Neutral: 0.4-0.6 */}
                                <ReferenceArea
                                    yAxisId="left"
                                    y1={0.4}
                                    y2={0.6}
                                    fill="#2d2d1a"
                                    fillOpacity={0.3}
                                    label={{ value: "Neutral", position: "insideLeft", fill: "#aaa", fontSize: 10 }}
                                />
                                {/* Oversold: 0.2-0.4 */}
                                <ReferenceArea
                                    yAxisId="left"
                                    y1={0.2}
                                    y2={0.4}
                                    fill="#1a3d1a"
                                    fillOpacity={0.4}
                                    label={{ value: "Oversold", position: "insideLeft", fill: "#aaa", fontSize: 10 }}
                                />
                                {/* Extreme Oversold: 0-0.2 */}
                                <ReferenceArea
                                    yAxisId="left"
                                    y1={0}
                                    y2={0.2}
                                    fill="#0a3d3d"
                                    fillOpacity={0.6}
                                    label={{ value: "Extreme Oversold", position: "insideLeft", fill: "#aaa", fontSize: 10 }}
                                />

                                {/* X-Axis with year below June */}
                                <XAxis
                                    dataKey="date"
                                    stroke="#444"
                                    fontSize={9}
                                    tickFormatter={(value) => {
                                        const date = new Date(value);
                                        const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
                                        const month = months[date.getMonth()];
                                        if (date.getMonth() === 5) { // June
                                            return `${month}\n${date.getFullYear()}`;
                                        }
                                        return month;
                                    }}
                                    interval={Math.floor(chartData.length / 18)}
                                    axisLine={{ stroke: "#333" }}
                                    tickLine={{ stroke: "#333" }}
                                    tick={{ fill: "#888" }}
                                    height={35}
                                />

                                {/* Left Y-Axis - Breadth % */}
                                <YAxis
                                    yAxisId="left"
                                    stroke="#ffffff"
                                    fontSize={9}
                                    domain={[Y_MIN, Y_MAX]}
                                    ticks={yAxisTicks}
                                    axisLine={{ stroke: "#ffffff", strokeWidth: 1 }}
                                    tickLine={{ stroke: "#555" }}
                                    tick={{ fill: "#ffffff" }}
                                    tickFormatter={(v) => `${(v * 100).toFixed(0)}%`}
                                />

                                {/* Right Y-Axis - BTC Price (log scale) */}
                                <YAxis
                                    yAxisId="right"
                                    orientation="right"
                                    stroke="#ffffff"
                                    fontSize={9}
                                    domain={["dataMin", "dataMax"]}
                                    scale="log"
                                    axisLine={{ stroke: "#ffffff", strokeWidth: 1 }}
                                    tickLine={{ stroke: "#666" }}
                                    tick={{ fill: "#ffffff" }}
                                    tickFormatter={(v) => {
                                        if (v >= 1000) return `$${(v / 1000).toFixed(0)}K`;
                                        return `$${v.toFixed(0)}`;
                                    }}
                                />

                                <Tooltip content={<CustomTooltip />} />

                                {/* Horizontal gridlines */}
                                {yAxisTicks.map((y) => (
                                    <ReferenceLine
                                        key={y}
                                        yAxisId="left"
                                        y={y}
                                        stroke={y === 0.5 ? "#666" : "#333"}
                                        strokeWidth={y === 0.5 ? 1 : 0.5}
                                        strokeDasharray={y === 0.5 ? "4 4" : "2 2"}
                                    />
                                ))}

                                {/* Breadth 50 Line - Cyan */}
                                <Line
                                    yAxisId="left"
                                    type="monotone"
                                    dataKey="breadth50"
                                    stroke="#22d3ee"
                                    strokeWidth={2}
                                    dot={false}
                                    connectNulls
                                    isAnimationActive={false}
                                    name="Breadth 50"
                                />

                                {/* Breadth 200 Line - Orange */}
                                <Line
                                    yAxisId="left"
                                    type="monotone"
                                    dataKey="breadth200"
                                    stroke="#fb923c"
                                    strokeWidth={2}
                                    dot={false}
                                    connectNulls
                                    isAnimationActive={false}
                                    name="Breadth 200"
                                />

                                {/* BTC Price Line - white, thinner */}
                                <Line
                                    yAxisId="right"
                                    type="monotone"
                                    dataKey="price"
                                    stroke="#ffffff"
                                    strokeWidth={1}
                                    dot={false}
                                    connectNulls
                                    isAnimationActive={false}
                                    opacity={0.5}
                                />
                            </ComposedChart>
                        </ResponsiveContainer>
                    </div>

                    {/* Bottom Legend */}
                    <div className="absolute bottom-0 left-0 right-0 flex items-center justify-center gap-6 py-1.5 bg-black/70">
                        <div className="flex items-center gap-1.5">
                            <div className="w-4 h-0.5 bg-cyan-400 rounded"></div>
                            <span className="text-[9px] text-white/50">Breadth 50</span>
                        </div>
                        <div className="flex items-center gap-1.5">
                            <div className="w-4 h-0.5 bg-orange-400 rounded"></div>
                            <span className="text-[9px] text-white/50">Breadth 200</span>
                        </div>
                        <div className="flex items-center gap-1.5">
                            <div className="w-3 h-0.5 bg-white/50 rounded"></div>
                            <span className="text-[9px] text-white/50">BTC Price</span>
                        </div>
                    </div>
                </motion.div>
            )}

            {/* Description Section */}
            {data && (
                <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.3, delay: 0.3 }}
                    className="mt-4 p-4 rounded-xl border border-white/10 bg-black/30"
                >
                    <h3 className="text-sm font-semibold text-white mb-2">Crypto Breadth Explained</h3>
                    <p className="text-xs text-slate-400 mb-3">
                        Market Breadth is a measure for strength in equities markets. Crypto Breadth applies the Market Breadth formula
                        to major altcoins. It measures the percentage of coins trading above their moving averages.
                        1 = all coins above their MA, 0 = all coins below their MA.
                    </p>

                    <h4 className="text-xs font-semibold text-white/80 mb-1">What You&apos;re Seeing:</h4>
                    <ul className="text-[11px] text-slate-400 space-y-1 mb-3">
                        <li><span className="text-cyan-400">Breadth 50:</span> % of altcoins above their 50-day moving average</li>
                        <li><span className="text-orange-400">Breadth 200:</span> % of altcoins above their 200-day moving average</li>
                        <li><span className="text-white/70">BTC Price:</span> Bitcoin price for reference (log scale)</li>
                    </ul>

                    <h4 className="text-xs font-semibold text-white/80 mb-1">Interpretation:</h4>
                    <ul className="text-[11px] space-y-1 mb-3">
                        <li><span className="text-[#0f5132]">Extreme Oversold (0-20%):</span> <span className="text-slate-400">Strong buying opportunity - most coins deeply oversold</span></li>
                        <li><span className="text-[#198754]">Oversold (20-40%):</span> <span className="text-slate-400">Potential buying opportunity</span></li>
                        <li><span className="text-[#c4a000]">Neutral (40-60%):</span> <span className="text-slate-400">Fair market conditions</span></li>
                        <li><span className="text-[#fd7e14]">Overbought (60-80%):</span> <span className="text-slate-400">Potential selling pressure</span></li>
                        <li><span className="text-[#dc3545]">Extreme Overbought (80-100%):</span> <span className="text-slate-400">High risk of correction</span></li>
                    </ul>

                    <h4 className="text-xs font-semibold text-white/80 mb-1">Current Status:</h4>
                    <ul className="text-[11px] text-slate-400 space-y-0.5">
                        <li>• Altcoins Tracked: {data.coins_tracked}</li>
                        <li>• Breadth 50: <span className="text-cyan-400">{(data.current_breadth_50 * 100).toFixed(1)}%</span></li>
                        <li>• Breadth 200: <span className="text-orange-400">{(data.current_breadth_200 * 100).toFixed(1)}%</span></li>
                        <li>• BTC Price: ${data.current_btc_price.toLocaleString()}</li>
                    </ul>
                </motion.div>
            )}
        </div>
    );
}
