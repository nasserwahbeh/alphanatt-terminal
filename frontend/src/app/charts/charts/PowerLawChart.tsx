"use client";

import { useEffect, useState, useMemo } from "react";
import { API_BASE_URL } from "@/config/api";
import { motion } from "framer-motion";
import { TrendingUp, RefreshCw, Maximize2, Minimize2 } from "lucide-react";
import {
    XAxis,
    YAxis,
    Tooltip,
    ResponsiveContainer,
    Line,
    ComposedChart,
    Scatter,
    ReferenceArea,
} from "recharts";

interface PowerLawDataPoint {
    date: string;
    price: number;
    days_since_genesis: number;
    predicted_price: number;
    log_deviation: number;
    deviation_percentile: number;
}

interface PowerLawData {
    data: PowerLawDataPoint[];
    regression_a: number;
    regression_b: number;
    r_squared: number;
    support_multiplier: number;
    resistance_multiplier: number;
    current_price: number;
    current_percentile: number;
    fair_value: number;
    last_updated: string;
}

// Color interpolation for deviation percentile (Blue -> Cyan -> Green -> Yellow -> Red)
const getPercentileColor = (percentile: number): string => {
    // Clamp percentile to 0-100
    const p = Math.max(0, Math.min(100, percentile));

    if (p <= 25) {
        // Blue to Cyan (0-25%)
        const t = p / 25;
        const r = Math.round(0 + t * 0);
        const g = Math.round(0 + t * 255);
        const b = Math.round(255);
        return `rgb(${r}, ${g}, ${b})`;
    } else if (p <= 50) {
        // Cyan to Green (25-50%)
        const t = (p - 25) / 25;
        const r = Math.round(0);
        const g = Math.round(255);
        const b = Math.round(255 - t * 255);
        return `rgb(${r}, ${g}, ${b})`;
    } else if (p <= 75) {
        // Green to Yellow (50-75%)
        const t = (p - 50) / 25;
        const r = Math.round(0 + t * 255);
        const g = Math.round(255);
        const b = Math.round(0);
        return `rgb(${r}, ${g}, ${b})`;
    } else {
        // Yellow to Red (75-100%)
        const t = (p - 75) / 25;
        const r = Math.round(255);
        const g = Math.round(255 - t * 255);
        const b = Math.round(0);
        return `rgb(${r}, ${g}, ${b})`;
    }
};

export default function PowerLawChart() {
    const [data, setData] = useState<PowerLawData | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);

    // Fullscreen and zoom state
    const [isFullscreen, setIsFullscreen] = useState(false);
    const [refAreaLeft, setRefAreaLeft] = useState<string | null>(null);
    const [refAreaRight, setRefAreaRight] = useState<string | null>(null);
    const [zoomLeft, setZoomLeft] = useState<string | null>(null);
    const [zoomRight, setZoomRight] = useState<string | null>(null);

    const fetchData = async () => {
        setLoading(true);
        try {
            const res = await fetch(`${API_BASE_URL}/api/power-law/data`);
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

    // Process chart data with support/resistance lines
    const chartData = useMemo(() => {
        if (!data) return [];
        return data.data.map((point) => ({
            date: point.date,
            price: point.price,
            predicted: point.predicted_price,
            support: point.predicted_price * data.support_multiplier,
            resistance: point.predicted_price * data.resistance_multiplier,
            percentile: point.deviation_percentile,
            color: getPercentileColor(point.deviation_percentile),
        }));
    }, [data]);

    // Zoomed data for chart
    const zoomedChartData = useMemo(() => {
        if (!zoomLeft || !zoomRight) return chartData;
        const leftIdx = chartData.findIndex(d => d.date === zoomLeft);
        const rightIdx = chartData.findIndex(d => d.date === zoomRight);
        if (leftIdx === -1 || rightIdx === -1) return chartData;
        const start = Math.min(leftIdx, rightIdx);
        const end = Math.max(leftIdx, rightIdx);
        return chartData.slice(start, end + 1);
    }, [chartData, zoomLeft, zoomRight]);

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

    // Custom tooltip
    const CustomTooltip = ({ active, payload, label }: any) => {
        if (active && payload && payload.length) {
            const price = payload.find((p: any) => p.dataKey === "price")?.value;
            const predicted = payload.find((p: any) => p.dataKey === "predicted")?.value;
            const percentile = payload.find((p: any) => p.dataKey === "percentile")?.value;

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
                            <span className="text-xs text-white/60">Fair Value:</span>
                            <span className="text-sm font-semibold text-green-400">
                                ${predicted?.toLocaleString()}
                            </span>
                        </div>
                        <div className="flex items-center justify-between gap-4">
                            <span className="text-xs text-white/60">Percentile:</span>
                            <span
                                className="text-sm font-bold"
                                style={{ color: getPercentileColor(percentile || 50) }}
                            >
                                {percentile?.toFixed(0)}%
                            </span>
                        </div>
                    </div>
                </div>
            );
        }
        return null;
    };

    // Custom dot renderer for colored price points
    const renderColoredDot = (props: any): React.ReactElement => {
        const { cx, cy, payload } = props;
        if (!cx || !cy || !payload) return <g />;
        return (
            <circle
                cx={cx}
                cy={cy}
                r={2}
                fill={payload.color}
                stroke="none"
            />
        );
    };

    // Color bar gradient for legend
    const ColorBar = () => (
        <div className="flex flex-col items-center gap-1">
            <span className="text-[9px] text-white/50">100%</span>
            <div
                className="w-3 h-32 rounded-sm"
                style={{
                    background: "linear-gradient(to bottom, #ff0000, #ffff00, #00ff00, #00ffff, #0000ff)"
                }}
            />
            <span className="text-[9px] text-white/50">0%</span>
            <span className="text-[8px] text-white/40 mt-1 -rotate-90 origin-center whitespace-nowrap" style={{ marginTop: '20px' }}>
                Deviation %ile
            </span>
        </div>
    );

    return (
        <div className="p-3 lg:p-4 min-h-full pb-24">
            {/* Header */}
            <motion.div
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.3 }}
                className="mb-4"
            >
                <div className="flex items-center justify-between">
                    <div className="flex items-center gap-3">
                        <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-orange-500/20 to-red-500/20 border border-orange-500/30 flex items-center justify-center">
                            <TrendingUp className="w-4 h-4 text-orange-400" />
                        </div>
                        <div>
                            <h1 className="text-lg font-bold">
                                <span className="text-orange-400">Bitcoin</span>{" "}
                                <span className="text-white">Power Law</span>
                            </h1>
                            <p className="text-[9px] text-white/60">
                                Log-log regression model with deviation percentiles
                            </p>
                        </div>
                    </div>
                    <div className="flex items-center gap-2">
                        {isZoomed && (
                            <span className="text-[10px] text-cyan-400">
                                Zoomed - Double-click to reset
                            </span>
                        )}
                        <button
                            onClick={() => setIsFullscreen(true)}
                            className="p-1.5 rounded-lg bg-white/5 border border-white/10 hover:bg-white/10 hover:border-purple-500/30 transition-all"
                            title="View Fullscreen"
                        >
                            <Maximize2 className="w-3.5 h-3.5 text-slate-400 hover:text-purple-400" />
                        </button>
                        <button
                            onClick={fetchData}
                            disabled={loading}
                            className="p-1.5 rounded-lg bg-white/5 border border-white/10 hover:bg-white/10 transition-all"
                        >
                            <RefreshCw className={`w-3.5 h-3.5 text-slate-400 ${loading ? "animate-spin" : ""}`} />
                        </button>
                    </div>
                </div>
            </motion.div>

            {/* Current Stats */}
            {data && (
                <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.3, delay: 0.1 }}
                    className="grid grid-cols-2 lg:grid-cols-4 gap-3 mb-4"
                >
                    <div className="p-3 rounded-xl bg-white/5 border border-white/10">
                        <div className="text-[10px] text-white/50 uppercase tracking-wider mb-1">Current Price</div>
                        <div className="text-lg font-bold text-white">${data.current_price.toLocaleString()}</div>
                    </div>
                    <div className="p-3 rounded-xl bg-white/5 border border-white/10">
                        <div className="text-[10px] text-white/50 uppercase tracking-wider mb-1">Fair Value</div>
                        <div className="text-lg font-bold text-green-400">${data.fair_value.toLocaleString()}</div>
                    </div>
                    <div className="p-3 rounded-xl bg-white/5 border border-white/10">
                        <div className="text-[10px] text-white/50 uppercase tracking-wider mb-1">Deviation %ile</div>
                        <div
                            className="text-lg font-bold"
                            style={{ color: getPercentileColor(data.current_percentile) }}
                        >
                            {data.current_percentile.toFixed(0)}%
                        </div>
                    </div>
                    <div className="p-3 rounded-xl bg-white/5 border border-white/10">
                        <div className="text-[10px] text-white/50 uppercase tracking-wider mb-1">R-Squared</div>
                        <div className="text-lg font-bold text-purple-400">{(data.r_squared * 100).toFixed(1)}%</div>
                    </div>
                </motion.div>
            )}

            {/* Loading state */}
            {loading && !data && (
                <div className="glass-card p-8 text-center flex items-center justify-center" style={{ height: "calc(100vh - 320px)", minHeight: "400px" }}>
                    <div>
                        <RefreshCw className="w-8 h-8 text-orange-400 animate-spin mx-auto mb-3" />
                        <p className="text-slate-400 text-sm">Calculating Power Law...</p>
                    </div>
                </div>
            )}

            {/* Error state */}
            {error && (
                <div className="glass-card p-3 border-red-500/30 mb-2 text-sm">
                    <p className="text-red-400">Error: {error}</p>
                </div>
            )}

            {/* Fullscreen Modal */}
            {isFullscreen && data && chartData.length > 0 && (
                <div
                    className="fixed inset-0 z-50 bg-black/95 backdrop-blur-md flex flex-col"
                    onClick={(e) => {
                        if (e.target === e.currentTarget) setIsFullscreen(false);
                    }}
                >
                    <div className="flex items-center justify-between p-4 border-b border-white/10">
                        <div className="flex items-center gap-3">
                            <h3 className="text-lg font-semibold text-white">Bitcoin Power Law</h3>
                            {isZoomed && (
                                <span className="text-xs text-cyan-400 ml-4">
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
                        className="flex-1 p-4 relative flex"
                        onDoubleClick={handleZoomReset}
                    >
                        <div className="absolute inset-0 flex items-center justify-center pointer-events-none z-0">
                            <span className="text-[120px] font-bold text-white/[0.06] tracking-wider">
                                AlphaNatt
                            </span>
                        </div>
                        <div className="flex-1">
                            <ResponsiveContainer width="100%" height="100%">
                                <ComposedChart
                                    data={zoomedChartData}
                                    margin={{ top: 20, right: 60, bottom: 25, left: 60 }}
                                    onMouseDown={handleMouseDown}
                                    onMouseMove={handleMouseMove}
                                    onMouseUp={handleMouseUp}
                                >
                                    <XAxis
                                        dataKey="date"
                                        stroke="#444"
                                        fontSize={10}
                                        tickFormatter={(v) => v.slice(0, 4)}
                                        interval="preserveStartEnd"
                                    />
                                    <YAxis
                                        stroke="#444"
                                        fontSize={10}
                                        scale="log"
                                        domain={["auto", "auto"]}
                                        tickFormatter={(v) => v >= 1000 ? `$${(v / 1000).toFixed(0)}K` : `$${v}`}
                                    />
                                    <Tooltip content={<CustomTooltip />} />
                                    {/* Resistance line (magenta) */}
                                    <Line type="monotone" dataKey="resistance" stroke="#ff00ff" strokeWidth={1.5} dot={false} strokeDasharray="4 4" />
                                    {/* Regression line (green) */}
                                    <Line type="monotone" dataKey="predicted" stroke="#00ff00" strokeWidth={2} dot={false} />
                                    {/* Support line (red) */}
                                    <Line type="monotone" dataKey="support" stroke="#ff0000" strokeWidth={1.5} dot={false} strokeDasharray="4 4" />
                                    {/* Price scatter with colored dots */}
                                    <Scatter dataKey="price" shape={renderColoredDot} />
                                    {/* Hidden line for percentile tooltip */}
                                    <Line type="monotone" dataKey="percentile" stroke="transparent" dot={false} />
                                    {refAreaLeft && refAreaRight && (
                                        <ReferenceArea x1={refAreaLeft} x2={refAreaRight} strokeOpacity={0.3} fill="rgba(78, 205, 196, 0.3)" fillOpacity={0.3} />
                                    )}
                                </ComposedChart>
                            </ResponsiveContainer>
                        </div>
                        <div className="ml-4 flex items-center">
                            <ColorBar />
                        </div>
                    </div>
                </div>
            )}

            {/* Main Chart */}
            {data && chartData.length > 0 && (
                <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.3, delay: 0.2 }}
                    className="rounded-xl overflow-hidden border border-white/10 relative flex"
                    style={{ backgroundColor: "#0d0d0d", height: "calc(100vh - 380px)", minHeight: "400px" }}
                    onDoubleClick={handleZoomReset}
                >
                    {/* AlphaNatt Watermark */}
                    <div className="absolute inset-0 flex items-center justify-center pointer-events-none z-10">
                        <span className="text-[40px] font-bold text-white/[0.06] tracking-widest uppercase">
                            AlphaNatt
                        </span>
                    </div>

                    <div className="flex-1 h-full">
                        <ResponsiveContainer width="100%" height="100%">
                            <ComposedChart
                                data={zoomedChartData}
                                margin={{ top: 20, right: 20, bottom: 25, left: 60 }}
                                onMouseDown={handleMouseDown}
                                onMouseMove={handleMouseMove}
                                onMouseUp={handleMouseUp}
                            >
                                <XAxis
                                    dataKey="date"
                                    stroke="#444"
                                    fontSize={9}
                                    tickFormatter={(value) => {
                                        const year = value.slice(0, 4);
                                        return year;
                                    }}
                                    interval={Math.floor(zoomedChartData.length / 10)}
                                    axisLine={{ stroke: "#333" }}
                                    tickLine={{ stroke: "#333" }}
                                    tick={{ fill: "#888" }}
                                    height={25}
                                />
                                <YAxis
                                    stroke="#444"
                                    fontSize={9}
                                    scale="log"
                                    domain={["auto", "auto"]}
                                    tickFormatter={(v) => {
                                        if (v >= 100000) return `$${(v / 1000).toFixed(0)}K`;
                                        if (v >= 1000) return `$${(v / 1000).toFixed(1)}K`;
                                        if (v >= 1) return `$${v.toFixed(0)}`;
                                        return `$${v.toFixed(2)}`;
                                    }}
                                    axisLine={{ stroke: "#333" }}
                                    tickLine={{ stroke: "#333" }}
                                    tick={{ fill: "#888" }}
                                />
                                <Tooltip content={<CustomTooltip />} />

                                {/* Resistance line (magenta) */}
                                <Line
                                    type="monotone"
                                    dataKey="resistance"
                                    stroke="#ff00ff"
                                    strokeWidth={1.5}
                                    dot={false}
                                    strokeDasharray="4 4"
                                    isAnimationActive={false}
                                />

                                {/* Regression line (green) */}
                                <Line
                                    type="monotone"
                                    dataKey="predicted"
                                    stroke="#00ff00"
                                    strokeWidth={2}
                                    dot={false}
                                    isAnimationActive={false}
                                />

                                {/* Support line (red) */}
                                <Line
                                    type="monotone"
                                    dataKey="support"
                                    stroke="#ff0000"
                                    strokeWidth={1.5}
                                    dot={false}
                                    strokeDasharray="4 4"
                                    isAnimationActive={false}
                                />

                                {/* Price scatter with colored dots */}
                                <Scatter
                                    dataKey="price"
                                    shape={renderColoredDot}
                                    isAnimationActive={false}
                                />

                                {/* Hidden line for percentile tooltip */}
                                <Line type="monotone" dataKey="percentile" stroke="transparent" dot={false} />

                                {/* Zoom selection area */}
                                {refAreaLeft && refAreaRight && (
                                    <ReferenceArea
                                        x1={refAreaLeft}
                                        x2={refAreaRight}
                                        strokeOpacity={0.3}
                                        fill="rgba(78, 205, 196, 0.3)"
                                        fillOpacity={0.3}
                                    />
                                )}
                            </ComposedChart>
                        </ResponsiveContainer>
                    </div>

                    {/* Color Bar */}
                    <div className="w-12 flex items-center justify-center border-l border-white/10 bg-black/30">
                        <ColorBar />
                    </div>

                    {/* Bottom Legend */}
                    <div className="absolute bottom-0 left-0 right-12 flex items-center justify-center gap-6 py-1.5 bg-black/70">
                        <div className="flex items-center gap-1.5">
                            <div className="w-3 h-3 rounded-full" style={{ background: "linear-gradient(to right, #0000ff, #00ff00, #ff0000)" }}></div>
                            <span className="text-[9px] text-white/50">Price</span>
                        </div>
                        <div className="flex items-center gap-1.5">
                            <div className="w-4 h-0.5 bg-[#00ff00] rounded"></div>
                            <span className="text-[9px] text-white/50">Regression</span>
                        </div>
                        <div className="flex items-center gap-1.5">
                            <div className="w-4 h-0.5 bg-[#ff0000] rounded" style={{ backgroundImage: "repeating-linear-gradient(90deg, #ff0000, #ff0000 4px, transparent 4px, transparent 8px)" }}></div>
                            <span className="text-[9px] text-white/50">Support</span>
                        </div>
                        <div className="flex items-center gap-1.5">
                            <div className="w-4 h-0.5 bg-[#ff00ff] rounded" style={{ backgroundImage: "repeating-linear-gradient(90deg, #ff00ff, #ff00ff 4px, transparent 4px, transparent 8px)" }}></div>
                            <span className="text-[9px] text-white/50">Resistance</span>
                        </div>
                    </div>
                </motion.div>
            )}

            {/* Description */}
            {data && (
                <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.3, delay: 0.3 }}
                    className="mt-4 p-4 rounded-xl border border-white/10 bg-black/30"
                >
                    <h3 className="text-sm font-semibold text-white mb-2">Bitcoin Power Law Explained</h3>
                    <p className="text-xs text-slate-400 mb-3">
                        The power law is the linear regression prediction of the log of Bitcoin price using the log of time
                        (days since genesis). This model captures Bitcoin's long-term growth trajectory.
                    </p>

                    <h4 className="text-xs font-semibold text-white/80 mb-1">Colors Explained:</h4>
                    <ul className="text-[11px] text-slate-400 space-y-0.5 mb-3">
                        <li><span className="text-blue-400">Blue (0-25%):</span> Price significantly below the power law - historically oversold</li>
                        <li><span className="text-cyan-400">Cyan (25-50%):</span> Price below fair value - potential accumulation zone</li>
                        <li><span className="text-green-400">Green (50%):</span> Price at fair value according to the model</li>
                        <li><span className="text-yellow-400">Yellow (50-75%):</span> Price above fair value - caution zone</li>
                        <li><span className="text-red-400">Red (75-100%):</span> Price significantly above power law - historically overbought</li>
                    </ul>

                    <p className="text-[10px] text-slate-500 italic">
                        Note: This model assumes Bitcoin's past performance is indicative of the future. Unanticipated events
                        may alter this behavior. Do not take price predictions as financial advice.
                    </p>
                </motion.div>
            )}
        </div>
    );
}
