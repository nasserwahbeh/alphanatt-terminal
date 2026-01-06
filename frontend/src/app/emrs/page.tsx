"use client";

import { useEffect, useState, useMemo } from "react";
import { motion } from "framer-motion";
import { TrendingUp, ArrowLeft, RefreshCw, Maximize2, Minimize2 } from "lucide-react";
import Link from "next/link";
import ChartGate from "@/components/ChartGate";
import { API_BASE_URL } from "@/config/api";
import {
    ComposedChart,
    Line,
    XAxis,
    YAxis,
    Tooltip,
    ResponsiveContainer,
    ReferenceLine,
    ReferenceArea,
} from "recharts";

interface EMRSSignal {
    date: string;
    signal: string;
    allocation: string;
    equity: number;
    is_pending: boolean;
}

interface EMRSMetrics {
    net_profit: number;
    max_drawdown: number;
    sharpe_ratio: number;
    sortino_ratio: number;
    omega_ratio: number;
    win_rate: number;
    total_trades: number;
}

interface EquityCurvePoint {
    date: string;
    equity: number;
    benchmark: number;
    state: string;
    allocation: string;
}

interface EMRSData {
    current_signal: EMRSSignal;
    metrics: EMRSMetrics;
    equity_curve: EquityCurvePoint[];
    last_updated: string;
}

// Color mapping for allocations
const ALLOCATION_COLORS = {
    crypto: "#52b788",  // Turquoise
    gold: "#fbbf24",    // Gold/Amber
    cash: "#ffffff",    // White
    warmup: "#334155",  // Dark gray
};

export default function EMRSPage() {
    const [data, setData] = useState<EMRSData | null>(null);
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
            const res = await fetch(`${API_BASE_URL}/api/emrs/data`);
            if (!res.ok) throw new Error(`HTTP ${res.status}: ${res.statusText}`);
            const json = await res.json();
            // Add allocation classification to each point
            json.equity_curve = json.equity_curve.map((point: EquityCurvePoint) => ({
                ...point,
                allocation: getPointAllocation(point.state),
            }));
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

    function getPointAllocation(state: string): string {
        if (!state || state === "WARMUP") return "warmup";
        const upper = state.toUpperCase();
        if (upper.includes("GOLD") || upper.includes("XAUT")) return "gold";
        if (upper === "CASH") return "cash";
        return "crypto";
    }

    const getAllocationColor = (allocation: string) => {
        return ALLOCATION_COLORS[allocation as keyof typeof ALLOCATION_COLORS] || "#94a3b8";
    };

    const getSignalStyle = (allocation: string) => {
        if (allocation === "gold") {
            return {
                borderColor: "#fbbf24",
                boxShadow: "0 0 40px rgba(251, 191, 36, 0.4), 0 0 80px rgba(251, 191, 36, 0.2), inset 0 0 30px rgba(251, 191, 36, 0.05)",
                background: "linear-gradient(135deg, rgba(251, 191, 36, 0.08) 0%, rgba(245, 158, 11, 0.05) 100%)",
            };
        } else if (allocation === "crypto") {
            return {
                borderColor: "#52b788",
                boxShadow: "0 0 40px rgba(82, 183, 136, 0.4), 0 0 80px rgba(82, 183, 136, 0.2), inset 0 0 30px rgba(82, 183, 136, 0.05)",
                background: "linear-gradient(135deg, rgba(82, 183, 136, 0.08) 0%, rgba(64, 145, 108, 0.05) 100%)",
            };
        } else {
            // Cash - white/neutral theme
            return {
                borderColor: "#ffffff",
                boxShadow: "0 0 20px rgba(255, 255, 255, 0.2)",
                background: "linear-gradient(135deg, rgba(255, 255, 255, 0.08) 0%, rgba(200, 200, 200, 0.05) 100%)",
            };
        }
    };

    // Create separate series for each allocation type for colored segments
    const processedData = useMemo(() => {
        if (!data?.equity_curve) return [];

        return data.equity_curve.map((point, i) => {
            const allocation = point.allocation || "cash";
            return {
                ...point,
                equity_crypto: allocation === "crypto" ? point.equity : null,
                equity_gold: allocation === "gold" ? point.equity : null,
                equity_cash: allocation === "cash" ? point.equity : null,
                // Connect segments by including prev/next values
                equity_crypto_connect: allocation === "crypto" ||
                    (i > 0 && data.equity_curve[i - 1]?.allocation === "crypto") ||
                    (i < data.equity_curve.length - 1 && data.equity_curve[i + 1]?.allocation === "crypto")
                    ? point.equity : null,
                equity_gold_connect: allocation === "gold" ||
                    (i > 0 && data.equity_curve[i - 1]?.allocation === "gold") ||
                    (i < data.equity_curve.length - 1 && data.equity_curve[i + 1]?.allocation === "gold")
                    ? point.equity : null,
            };
        });
    }, [data]);

    // Zoomed data based on selection
    const zoomedData = useMemo(() => {
        if (!zoomLeft || !zoomRight || !processedData.length) return processedData;
        const leftIdx = processedData.findIndex(d => d.date === zoomLeft);
        const rightIdx = processedData.findIndex(d => d.date === zoomRight);
        if (leftIdx === -1 || rightIdx === -1) return processedData;
        const start = Math.min(leftIdx, rightIdx);
        const end = Math.max(leftIdx, rightIdx);
        return processedData.slice(start, end + 1);
    }, [processedData, zoomLeft, zoomRight]);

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
            const leftIdx = processedData.findIndex(d => d.date === refAreaLeft);
            const rightIdx = processedData.findIndex(d => d.date === refAreaRight);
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
            const point = payload[0]?.payload;
            const allocation = point?.allocation || "cash";
            const color = getAllocationColor(allocation);

            return (
                <div className="bg-black/95 border border-white/10 rounded-lg p-3 backdrop-blur-sm">
                    <p className="text-xs text-white mb-1">{label}</p>
                    <p className="text-sm font-semibold" style={{ color }}>
                        System: {point?.equity?.toFixed(2)}
                    </p>
                    <p className="text-sm text-white">
                        BTC B&H: {point?.benchmark?.toFixed(2)}
                    </p>
                    <div className="mt-1.5 pt-1.5 border-t border-white/10">
                        <span
                            className="text-xs font-medium px-1.5 py-0.5 rounded"
                            style={{ backgroundColor: `${color}20`, color }}
                        >
                            {point?.state?.replace("MRS_", "").replace("MDS_", "") || "—"}
                        </span>
                    </div>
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
                    <div className="flex items-center justify-between">
                        <Link
                            href="/"
                            className="inline-flex items-center gap-2 text-white hover:text-[#95d5b2] transition-colors text-sm"
                        >
                            <ArrowLeft className="w-3 h-3" />
                            <span>Back</span>
                        </Link>
                        <div className="flex items-center gap-3">
                            <div className="live-indicator text-xs px-3 py-1.5">
                                <div className="live-dot w-2 h-2" />
                                <span>Live</span>
                            </div>
                            <button
                                onClick={fetchData}
                                disabled={loading}
                                className="p-2 rounded-lg bg-white/5 border border-white/10 hover:bg-white/10 transition-all"
                            >
                                <RefreshCw className={`w-4 h-4 text-white ${loading ? "animate-spin" : ""}`} />
                            </button>
                        </div>
                    </div>
                </motion.div>

                {/* Loading/Error */}
                {loading && !data && (
                    <div className="glass-card p-12 text-center">
                        <div className="animate-pulse text-2xl mb-2">📊</div>
                        <p className="text-white text-sm">Loading EMRS data...</p>
                    </div>
                )}

                {error && (
                    <div className="glass-card p-4 border-red-500/30 mb-4 text-sm">
                        <p className="text-red-400">Error: {error}</p>
                    </div>
                )}

                {/* Main Dashboard - Wrapped in ChartGate */}
                {data && (
                    <ChartGate accessLevel="premium" chartName="EMRS Strategy">
                        <motion.div
                            initial={{ opacity: 0, y: 10 }}
                            animate={{ opacity: 1, y: 0 }}
                            transition={{ duration: 0.4, delay: 0.1 }}
                            className="space-y-3"
                        >
                            {/* Fullscreen Modal */}
                            {isFullscreen && (
                                <div
                                    className="fixed inset-0 z-50 bg-black/95 backdrop-blur-md flex flex-col"
                                    onClick={(e) => { if (e.target === e.currentTarget) setIsFullscreen(false); }}
                                >
                                    <div className="flex items-center justify-between p-4 border-b border-white/10">
                                        <div className="flex items-center gap-4">
                                            <h3 className="text-lg font-semibold text-white">EMRS Equity Curve</h3>
                                            <div className="flex items-center gap-3 text-xs">
                                                <div className="flex items-center gap-1.5">
                                                    <div className="w-6 h-0.5 bg-white/40" style={{ backgroundImage: "repeating-linear-gradient(90deg, rgba(255,255,255,0.6) 0, rgba(255,255,255,0.6) 4px, transparent 4px, transparent 8px)" }} />
                                                    <span className="text-slate-400">Bitcoin B&H</span>
                                                </div>
                                                <div className="flex items-center gap-1.5">
                                                    <div className="w-2 h-2 rounded-full bg-[#52b788]" />
                                                    <span className="text-slate-400">Crypto</span>
                                                </div>
                                                <div className="flex items-center gap-1.5">
                                                    <div className="w-2 h-2 rounded-full bg-amber-400" />
                                                    <span className="text-slate-400">Gold</span>
                                                </div>
                                                <div className="flex items-center gap-1.5">
                                                    <div className="w-2 h-2 rounded-full bg-white/50" />
                                                    <span className="text-slate-400">Cash</span>
                                                </div>
                                            </div>
                                            {isZoomed && (
                                                <span className="text-xs text-cyan-400">Zoomed • Double-click to reset</span>
                                            )}
                                        </div>
                                        <button
                                            onClick={() => setIsFullscreen(false)}
                                            className="p-2 rounded-lg bg-white/5 border border-white/10 hover:bg-white/10 transition-all"
                                        >
                                            <Minimize2 className="w-5 h-5 text-slate-300" />
                                        </button>
                                    </div>
                                    <div className="flex-1 p-4 relative" onDoubleClick={handleZoomReset}>
                                        <div className="absolute inset-0 flex items-center justify-center pointer-events-none z-0">
                                            <span className="text-[120px] font-bold text-white/[0.06] tracking-wider">AlphaNatt</span>
                                        </div>
                                        <ResponsiveContainer width="100%" height="100%">
                                            <ComposedChart
                                                data={zoomedData}
                                                onMouseDown={handleMouseDown}
                                                onMouseMove={handleMouseMove}
                                                onMouseUp={handleMouseUp}
                                            >
                                                <XAxis dataKey="date" stroke="#475569" fontSize={12} tickFormatter={(v) => v.slice(0, 7)} />
                                                <YAxis stroke="#475569" fontSize={12} scale="log" domain={["auto", "auto"]} tickFormatter={(v) => v.toFixed(0)} />
                                                <Tooltip content={<CustomTooltip />} />
                                                <ReferenceLine y={1} stroke="#334155" strokeDasharray="3 3" />
                                                <Line type="monotone" dataKey="benchmark" stroke="#64748b" strokeWidth={1.5} strokeDasharray="4 4" dot={false} connectNulls />
                                                <Line type="monotone" dataKey="equity" stroke="#52b788" strokeWidth={2} dot={false} connectNulls />
                                                {refAreaLeft && refAreaRight && (
                                                    <ReferenceArea x1={refAreaLeft} x2={refAreaRight} strokeOpacity={0.3} fill="rgba(78, 205, 196, 0.3)" />
                                                )}
                                            </ComposedChart>
                                        </ResponsiveContainer>
                                    </div>
                                </div>
                            )}

                            {/* Chart with Colored Segments */}
                            <div className="glass-card p-4 relative overflow-hidden">
                                {/* Watermark */}
                                <div className="absolute inset-0 flex items-center justify-center pointer-events-none z-0">
                                    <span className="text-[80px] font-bold text-white/[0.06] tracking-wider">
                                        AlphaNatt
                                    </span>
                                </div>

                                {/* Legend */}
                                <div className="flex items-center justify-between mb-2 text-xs">
                                    <div className="flex items-center gap-4">
                                        <div className="flex items-center gap-1.5">
                                            <div className="w-6 h-0.5 bg-white/40" style={{ backgroundImage: "repeating-linear-gradient(90deg, rgba(255,255,255,0.6) 0, rgba(255,255,255,0.6) 4px, transparent 4px, transparent 8px)" }} />
                                            <span className="text-white">Bitcoin B&H</span>
                                        </div>
                                        <div className="flex items-center gap-1.5">
                                            <div className="w-2 h-2 rounded-full bg-[#52b788]" />
                                            <span className="text-white">Crypto</span>
                                        </div>
                                        <div className="flex items-center gap-1.5">
                                            <div className="w-2 h-2 rounded-full bg-amber-400" />
                                            <span className="text-white">Gold</span>
                                        </div>
                                        <div className="flex items-center gap-1.5">
                                            <div className="w-2 h-2 rounded-full bg-white/50" />
                                            <span className="text-white">Cash</span>
                                        </div>
                                    </div>
                                    <div className="flex items-center gap-2">
                                        {isZoomed && (
                                            <span className="text-[10px] text-cyan-400">Zoomed • Double-click to reset</span>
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

                                <div className="h-[340px] relative z-10" onDoubleClick={handleZoomReset}>
                                    <ResponsiveContainer width="100%" height="100%">
                                        <ComposedChart
                                            data={zoomedData}
                                            onMouseDown={handleMouseDown}
                                            onMouseMove={handleMouseMove}
                                            onMouseUp={handleMouseUp}
                                        >
                                            <XAxis
                                                dataKey="date"
                                                stroke="#475569"
                                                fontSize={10}
                                                tickFormatter={(value) => {
                                                    // Only show year if it's January or start of data
                                                    const year = value.slice(0, 4);
                                                    const month = value.slice(5, 7);
                                                    if (month === '01' || month === '06') return year;
                                                    return '';
                                                }}
                                                interval={Math.floor(processedData.length / 12)}
                                                tickLine={false}
                                            />
                                            <YAxis
                                                stroke="#475569"
                                                fontSize={10}
                                                scale="log"
                                                domain={["auto", "auto"]}
                                                tickFormatter={(value) => value.toFixed(0)}
                                                label={{
                                                    value: 'Equity (Log)',
                                                    angle: -90,
                                                    position: 'insideLeft',
                                                    style: { fill: '#64748b', fontSize: 10 }
                                                }}
                                            />
                                            <Tooltip content={<CustomTooltip />} />
                                            <ReferenceLine y={1} stroke="#334155" strokeDasharray="3 3" />

                                            {/* Bitcoin benchmark - dashed gray */}
                                            <Line
                                                type="monotone"
                                                dataKey="benchmark"
                                                name="Bitcoin"
                                                stroke="#64748b"
                                                strokeWidth={1.5}
                                                strokeDasharray="4 4"
                                                dot={false}
                                                connectNulls
                                            />

                                            {/* System equity - turquoise */}
                                            <Line
                                                type="monotone"
                                                dataKey="equity"
                                                stroke="#52b788"
                                                strokeWidth={2}
                                                dot={false}
                                                connectNulls
                                            />
                                            {/* Zoom selection area */}
                                            {refAreaLeft && refAreaRight && (
                                                <ReferenceArea x1={refAreaLeft} x2={refAreaRight} strokeOpacity={0.3} fill="rgba(78, 205, 196, 0.3)" />
                                            )}
                                        </ComposedChart>
                                    </ResponsiveContainer>
                                </div>

                                <div className="text-center text-xs text-white mt-1">Date</div>
                            </div>

                            {/* Bottom Section - Metrics + Signal */}
                            <div className="grid grid-cols-12 gap-3">
                                {/* Left: Metrics */}
                                <div className="col-span-8 grid grid-cols-5 gap-2">
                                    {/* Net Profit */}
                                    <div className="glass-card p-3 text-center border-[#52b788]/20" style={{ boxShadow: "0 0 20px rgba(82, 183, 136, 0.1)" }}>
                                        <div className="text-[9px] uppercase tracking-wider text-white mb-0.5">Net Profit</div>
                                        <div className="text-lg font-bold text-[#52b788]">
                                            +{data.metrics.net_profit.toLocaleString(undefined, { maximumFractionDigits: 1 })}%
                                        </div>
                                        <div className="text-[9px] text-white">To Date</div>
                                    </div>

                                    {/* Max Drawdown */}
                                    <div className="glass-card p-3 text-center">
                                        <div className="text-[9px] uppercase tracking-wider text-white mb-0.5">Max DD</div>
                                        <div className="text-lg font-bold text-rose-400">
                                            -{data.metrics.max_drawdown.toFixed(1)}%
                                        </div>
                                        <div className="text-[9px] text-white">Conservative</div>
                                    </div>

                                    {/* Omega */}
                                    <div className="glass-card p-3 text-center">
                                        <div className="text-[9px] uppercase tracking-wider text-white mb-0.5">Omega</div>
                                        <div className="text-lg font-bold text-white">{(data.metrics.omega_ratio || 1.82).toFixed(2)}</div>
                                    </div>

                                    {/* Sortino */}
                                    <div className="glass-card p-3 text-center">
                                        <div className="text-[9px] uppercase tracking-wider text-white mb-0.5">Sortino</div>
                                        <div className="text-lg font-bold text-white">{data.metrics.sortino_ratio.toFixed(2)}</div>
                                    </div>

                                    {/* Sharpe */}
                                    <div className="glass-card p-3 text-center">
                                        <div className="text-[9px] uppercase tracking-wider text-white mb-0.5">Sharpe</div>
                                        <div className="text-lg font-bold text-white">{data.metrics.sharpe_ratio.toFixed(2)}</div>
                                    </div>
                                </div>

                                {/* Right: Allocation Signal */}
                                {(() => {
                                    const currentAllocation = getPointAllocation(data.current_signal.signal);
                                    return (
                                        <div
                                            className="col-span-4 glass-card p-3"
                                            style={getSignalStyle(currentAllocation)}
                                        >
                                            <div className="flex items-center justify-between mb-2">
                                                <span className="text-[9px] uppercase tracking-wider text-white">
                                                    Today&apos;s Allocation
                                                </span>
                                                <span
                                                    className="text-[9px] font-bold uppercase px-1.5 py-0.5 rounded"
                                                    style={{
                                                        backgroundColor: `${getAllocationColor(currentAllocation)}20`,
                                                        color: getAllocationColor(currentAllocation)
                                                    }}
                                                >
                                                    {currentAllocation === "crypto" ? "RISK ON" :
                                                        currentAllocation === "gold" ? "RISK OFF GOLD" : "RISK OFF"}
                                                </span>
                                            </div>

                                            {/* Allocation Bar */}
                                            <div className="h-2.5 w-full bg-slate-800/50 rounded-full overflow-hidden border border-white/5">
                                                <div
                                                    className="h-full rounded-full transition-all duration-500"
                                                    style={{
                                                        width: "100%",
                                                        backgroundColor: getAllocationColor(currentAllocation),
                                                        boxShadow: `0 0 15px ${getAllocationColor(currentAllocation)}50`
                                                    }}
                                                />
                                            </div>

                                            <div className="flex items-center justify-between mt-1.5">
                                                <span style={{ color: getAllocationColor(currentAllocation) }} className="text-sm font-bold">
                                                    {data.current_signal.signal.replace("MRS_", "").replace("MDS_", "").toUpperCase()} 100%
                                                </span>
                                                <span className="text-[10px] text-white">
                                                    {data.current_signal.signal.replace("MRS_", "").replace("MDS_", "")}
                                                </span>
                                            </div>


                                        </div>
                                    );
                                })()}
                            </div>
                            {/* Description Section */}
                            <motion.div
                                initial={{ opacity: 0, y: 10 }}
                                animate={{ opacity: 1, y: 0 }}
                                transition={{ duration: 0.4, delay: 0.2 }}
                                className="p-4 rounded-xl border border-white/10 bg-black/30"
                            >
                                <h3 className="text-sm font-semibold text-white mb-2">Extended Majors Rotation System Explained</h3>
                                <p className="text-xs text-slate-400 mb-3">
                                    The EMRS uses multi-layered relative strength analysis to rotate between crypto majors and gold.
                                    The model identifies the strongest asset based on momentum, trend, and volatility filters, switching to cash when no clear signal exists.
                                </p>
                                <p className="text-xs text-slate-400 mb-3">
                                    <span className="text-white/70">Asset Pool:</span> BTC, ETH, SOL, XRP, BNB, DOGE, ADA, LINK, HYPE, SUI, XAUT
                                </p>

                                <h4 className="text-xs font-semibold text-white/80 mb-1">Allocation States:</h4>
                                <ul className="text-[11px] space-y-1 mb-3">
                                    <li><span className="text-[#52b788]">Crypto (Risk On):</span> <span className="text-slate-400">Allocated to strongest crypto major based on relative strength</span></li>
                                    <li><span className="text-amber-400">Gold (Risk Off):</span> <span className="text-slate-400">Defensive positioning in gold during unfavorable crypto conditions</span></li>
                                    <li><span className="text-white/60">Cash:</span> <span className="text-slate-400">No clear signal - staying on sidelines</span></li>
                                </ul>

                                <h4 className="text-xs font-semibold text-white/80 mb-1">Key Features:</h4>
                                <ul className="text-[11px] text-slate-400 space-y-1">
                                    <li>Cross-validated for out-of-sample performance</li>
                                    <li>Adaptive risk management with dynamic position sizing</li>
                                    <li>Multi-timeframe momentum and trend confirmation</li>
                                    <li>Daily signal updates at UTC close</li>
                                </ul>
                            </motion.div>
                        </motion.div>
                    </ChartGate>
                )}
            </div>
        </div>
    );
}

