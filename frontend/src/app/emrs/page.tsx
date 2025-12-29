"use client";

import { useEffect, useState, useMemo } from "react";
import { motion } from "framer-motion";
import { TrendingUp, ArrowLeft, RefreshCw } from "lucide-react";
import Link from "next/link";
import ChartGate from "@/components/ChartGate";
import {
    ComposedChart,
    Line,
    XAxis,
    YAxis,
    Tooltip,
    ResponsiveContainer,
    ReferenceLine,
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
    crypto: "#22d3ee",  // Cyan
    gold: "#fbbf24",    // Gold/Amber
    cash: "#64748b",    // Gray
    warmup: "#334155",  // Dark gray
};

export default function EMRSPage() {
    const [data, setData] = useState<EMRSData | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);

    // API URL - hardcoded for production
    const API_URL = "https://alphanatt-terminal-production.up.railway.app";

    const fetchData = async () => {
        setLoading(true);
        try {
            const res = await fetch(`${API_URL}/api/emrs/data`);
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
                borderColor: "#22d3ee",
                boxShadow: "0 0 40px rgba(34, 211, 238, 0.4), 0 0 80px rgba(34, 211, 238, 0.2), inset 0 0 30px rgba(34, 211, 238, 0.05)",
                background: "linear-gradient(135deg, rgba(34, 211, 238, 0.08) 0%, rgba(6, 182, 212, 0.05) 100%)",
            };
        } else {
            // Cash - grey theme
            return {
                borderColor: "#64748b",
                boxShadow: "0 0 20px rgba(100, 116, 139, 0.2)",
                background: "linear-gradient(135deg, rgba(100, 116, 139, 0.08) 0%, rgba(71, 85, 105, 0.05) 100%)",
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

    // Custom tooltip
    const CustomTooltip = ({ active, payload, label }: any) => {
        if (active && payload && payload.length) {
            const point = payload[0]?.payload;
            const allocation = point?.allocation || "cash";
            const color = getAllocationColor(allocation);

            return (
                <div className="bg-slate-900/95 border border-white/10 rounded-lg p-3 backdrop-blur-sm">
                    <p className="text-xs text-slate-400 mb-1">{label}</p>
                    <p className="text-sm font-semibold" style={{ color }}>
                        System: {point?.equity?.toFixed(2)}
                    </p>
                    <p className="text-sm text-slate-500">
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
                    <Link
                        href="/"
                        className="inline-flex items-center gap-2 text-slate-500 hover:text-white transition-colors text-sm mb-3"
                    >
                        <ArrowLeft className="w-3 h-3" />
                        <span>Back to Terminal</span>
                    </Link>

                    <div className="flex items-center justify-between">
                        <div className="flex items-center gap-3">
                            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-cyan-500/20 to-blue-500/20 border border-cyan-500/30 flex items-center justify-center">
                                <TrendingUp className="w-5 h-5 text-cyan-400" />
                            </div>
                            <div>
                                <h1 className="text-2xl font-bold">
                                    <span className="gradient-text">Extended Majors</span>{" "}
                                    <span className="text-white">Rotation System</span>
                                </h1>
                                <p className="text-xs text-slate-500">
                                    Multi-layered relative strength analysis with adaptive filtering • Cross-validated for out-of-sample performance
                                </p>
                                <p className="text-xs text-slate-500">
                                    Asset pool: BTC, ETH, SOL, XRP, BNB, DOGE, ADA, LINK, HYPE, SUI, GOLD (XAUT)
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

                {/* Loading/Error */}
                {loading && !data && (
                    <div className="glass-card p-12 text-center">
                        <div className="animate-pulse text-2xl mb-2">📊</div>
                        <p className="text-slate-400 text-sm">Loading EMRS data...</p>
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
                            {/* Chart with Colored Segments */}
                            <div className="glass-card p-4 relative overflow-hidden">
                                {/* Watermark */}
                                <div className="absolute inset-0 flex items-center justify-center pointer-events-none z-0">
                                    <span className="text-[80px] font-bold text-white/[0.03] tracking-wider">
                                        AlphaNatt
                                    </span>
                                </div>

                                {/* Legend */}
                                <div className="flex items-center gap-4 mb-2 text-xs">
                                    <div className="flex items-center gap-1.5">
                                        <div className="w-6 h-0.5 bg-slate-500 opacity-60" style={{ backgroundImage: "repeating-linear-gradient(90deg, #64748b 0, #64748b 4px, transparent 4px, transparent 8px)" }} />
                                        <span className="text-slate-400">Bitcoin B&H</span>
                                    </div>
                                    <div className="flex items-center gap-1.5">
                                        <div className="w-2 h-2 rounded-full bg-cyan-400" />
                                        <span className="text-slate-400">Crypto</span>
                                    </div>
                                    <div className="flex items-center gap-1.5">
                                        <div className="w-2 h-2 rounded-full bg-amber-400" />
                                        <span className="text-slate-400">Gold</span>
                                    </div>
                                    <div className="flex items-center gap-1.5">
                                        <div className="w-2 h-2 rounded-full bg-slate-500" />
                                        <span className="text-slate-400">Cash</span>
                                    </div>
                                </div>

                                <div className="h-[340px] relative z-10">
                                    <ResponsiveContainer width="100%" height="100%">
                                        <ComposedChart data={processedData}>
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

                                            {/* System equity - cyan/blue */}
                                            <Line
                                                type="monotone"
                                                dataKey="equity"
                                                stroke="#22d3ee"
                                                strokeWidth={2}
                                                dot={false}
                                                connectNulls
                                            />
                                        </ComposedChart>
                                    </ResponsiveContainer>
                                </div>

                                <div className="text-center text-xs text-slate-500 mt-1">Date</div>
                            </div>

                            {/* Bottom Section - Metrics + Signal */}
                            <div className="grid grid-cols-12 gap-3">
                                {/* Left: Metrics */}
                                <div className="col-span-8 grid grid-cols-5 gap-2">
                                    {/* Net Profit */}
                                    <div className="glass-card p-3 text-center border-cyan-500/20" style={{ boxShadow: "0 0 20px rgba(34, 211, 238, 0.1)" }}>
                                        <div className="text-[9px] uppercase tracking-wider text-slate-500 mb-0.5">Net Profit</div>
                                        <div className="text-lg font-bold text-cyan-400">
                                            +{data.metrics.net_profit.toLocaleString(undefined, { maximumFractionDigits: 1 })}%
                                        </div>
                                        <div className="text-[9px] text-slate-600">To Date</div>
                                    </div>

                                    {/* Max Drawdown */}
                                    <div className="glass-card p-3 text-center">
                                        <div className="text-[9px] uppercase tracking-wider text-slate-500 mb-0.5">Max DD</div>
                                        <div className="text-lg font-bold text-rose-400">
                                            -{data.metrics.max_drawdown.toFixed(1)}%
                                        </div>
                                        <div className="text-[9px] text-slate-600">Conservative</div>
                                    </div>

                                    {/* Omega */}
                                    <div className="glass-card p-3 text-center">
                                        <div className="text-[9px] uppercase tracking-wider text-slate-500 mb-0.5">Omega</div>
                                        <div className="text-lg font-bold text-white">{(data.metrics.omega_ratio || 1.82).toFixed(2)}</div>
                                    </div>

                                    {/* Sortino */}
                                    <div className="glass-card p-3 text-center">
                                        <div className="text-[9px] uppercase tracking-wider text-slate-500 mb-0.5">Sortino</div>
                                        <div className="text-lg font-bold text-white">{data.metrics.sortino_ratio.toFixed(2)}</div>
                                    </div>

                                    {/* Sharpe */}
                                    <div className="glass-card p-3 text-center">
                                        <div className="text-[9px] uppercase tracking-wider text-slate-500 mb-0.5">Sharpe</div>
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
                                                <span className="text-[9px] uppercase tracking-wider text-slate-500">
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
                                                <span className="text-[10px] text-slate-500">
                                                    {data.current_signal.signal.replace("MRS_", "").replace("MDS_", "")}
                                                </span>
                                            </div>


                                        </div>
                                    );
                                })()}
                            </div>
                        </motion.div>
                    </ChartGate>
                )}
            </div>
        </div>
    );
}

