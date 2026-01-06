"use client";

import { useEffect, useState, useMemo } from "react";
import { API_BASE_URL } from "@/config/api";
import { motion } from "framer-motion";
import { RefreshCw, TrendingUp, TrendingDown, Wallet, DollarSign, Target, BarChart3, Maximize2, Minimize2 } from "lucide-react";
import {
    Line,
    XAxis,
    YAxis,
    Tooltip,
    ResponsiveContainer,
    Area,
    ComposedChart,
    Scatter,
    ReferenceArea,
} from "recharts";

interface HoldingDataPoint {
    timestamp: number;
    holdings: number;
    holdings_usd: number;
}

interface TransactionDataPoint {
    date: number;
    type: string;
    amount: number;
    value_usd: number;
    holding_balance: number;
    avg_entry_usd: number;
}

interface EntityTreasuryData {
    entity_id: string;
    entity_name: string;
    color: string;
    current_holdings: number;
    current_value_usd: number;
    avg_entry_price: number;
    unrealized_pnl: number;
    unrealized_pnl_pct: number;
    holdings_history: HoldingDataPoint[];
    transactions: TransactionDataPoint[];
    last_updated: string;
}

interface CombinedTreasuryData {
    btc_price: number;
    entities: EntityTreasuryData[];
    last_updated: string;
}

const ENTITIES = [
    { id: "strategy", name: "Strategy (MSTR)", color: "#4ecdc4" },
    { id: "united-states", name: "US Government", color: "#a855f7" },
];

export default function TreasuryChart() {
    const [data, setData] = useState<CombinedTreasuryData | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);
    const [selectedEntity, setSelectedEntity] = useState<string>("strategy");

    // Fullscreen and zoom state
    const [isFullscreen, setIsFullscreen] = useState(false);
    const [refAreaLeft, setRefAreaLeft] = useState<string | null>(null);
    const [refAreaRight, setRefAreaRight] = useState<string | null>(null);
    const [zoomLeft, setZoomLeft] = useState<string | null>(null);
    const [zoomRight, setZoomRight] = useState<string | null>(null);

    const fetchData = async () => {
        setLoading(true);
        try {
            const res = await fetch(`${API_BASE_URL}/api/treasury/combined`);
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

    // Get selected entity data
    const selectedEntityData = useMemo(() => {
        if (!data) return null;
        return data.entities.find(e => e.entity_id === selectedEntity) || data.entities[0];
    }, [data, selectedEntity]);

    // Process chart data
    const chartData = useMemo(() => {
        if (!selectedEntityData) return [];

        return selectedEntityData.holdings_history.map((point) => ({
            date: new Date(point.timestamp).toLocaleDateString("en-US", { month: "short", year: "2-digit" }),
            timestamp: point.timestamp,
            holdings: point.holdings,
            holdings_usd: point.holdings_usd,
            // Calculate implied BTC price from holdings
            btcPrice: point.holdings > 0 ? point.holdings_usd / point.holdings : 0,
        }));
    }, [selectedEntityData]);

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

    // Get transaction markers for scatter plot
    const transactionMarkers = useMemo(() => {
        if (!selectedEntityData) return [];

        return selectedEntityData.transactions.slice(0, 50).map((tx) => ({
            date: new Date(tx.date).toLocaleDateString("en-US", { month: "short", year: "2-digit" }),
            timestamp: tx.date,
            holdings: tx.holding_balance,
            type: tx.type,
            amount: tx.amount,
            value_usd: tx.value_usd,
        }));
    }, [selectedEntityData]);

    // Format large numbers
    const formatNumber = (num: number, decimals = 0) => {
        if (num >= 1e9) return `$${(num / 1e9).toFixed(1)}B`;
        if (num >= 1e6) return `$${(num / 1e6).toFixed(1)}M`;
        if (num >= 1e3) return `$${(num / 1e3).toFixed(1)}K`;
        return `$${num.toFixed(decimals)}`;
    };

    const formatBTC = (num: number) => {
        if (num >= 1e6) return `${(num / 1e6).toFixed(2)}M`;
        if (num >= 1e3) return `${(num / 1e3).toFixed(1)}K`;
        return num.toFixed(0);
    };

    // Custom tooltip
    const CustomTooltip = ({ active, payload, label }: any) => {
        if (active && payload && payload.length) {
            const holdings = payload.find((p: any) => p.dataKey === "holdings")?.value;
            const btcPrice = payload.find((p: any) => p.dataKey === "btcPrice")?.value;

            return (
                <div className="bg-black/95 border border-white/20 rounded-lg p-3 backdrop-blur-sm shadow-xl">
                    <p className="text-[10px] text-white/60 mb-2">{label}</p>
                    <div className="space-y-1">
                        <div className="flex items-center justify-between gap-4">
                            <span className="text-xs text-white/60">Holdings:</span>
                            <span className="text-sm font-bold text-[#4ecdc4]">
                                {formatBTC(holdings)} BTC
                            </span>
                        </div>
                        {btcPrice > 0 && (
                            <div className="flex items-center justify-between gap-4">
                                <span className="text-xs text-white/60">BTC Price:</span>
                                <span className="text-sm font-semibold text-white">
                                    {formatNumber(btcPrice)}
                                </span>
                            </div>
                        )}
                    </div>
                </div>
            );
        }
        return null;
    };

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
                    {/* Entity Selector */}
                    <div className="flex items-center gap-2">
                        {ENTITIES.map((entity) => (
                            <button
                                key={entity.id}
                                onClick={() => setSelectedEntity(entity.id)}
                                className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-all ${
                                    selectedEntity === entity.id
                                        ? "text-white"
                                        : "bg-white/5 text-white/60 hover:bg-white/10"
                                }`}
                                style={{
                                    backgroundColor: selectedEntity === entity.id ? entity.color + "30" : undefined,
                                    borderColor: selectedEntity === entity.id ? entity.color : "transparent",
                                    border: selectedEntity === entity.id ? `1px solid ${entity.color}` : "1px solid transparent",
                                }}
                            >
                                {entity.name}
                            </button>
                        ))}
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

            {/* Stats Cards */}
            {selectedEntityData && (
                <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.3, delay: 0.1 }}
                    className="grid grid-cols-2 lg:grid-cols-4 gap-3 mb-4"
                >
                    {/* Holdings */}
                    <div className="p-3 rounded-xl bg-white/5 border border-white/10">
                        <div className="flex items-center gap-2 mb-1">
                            <Wallet className="w-3.5 h-3.5 text-[#4ecdc4]" />
                            <span className="text-[10px] text-white/50 uppercase tracking-wider">Holdings</span>
                        </div>
                        <p className="text-lg font-bold text-white">
                            {formatBTC(selectedEntityData.current_holdings)} <span className="text-xs text-white/50">BTC</span>
                        </p>
                    </div>

                    {/* Value */}
                    <div className="p-3 rounded-xl bg-white/5 border border-white/10">
                        <div className="flex items-center gap-2 mb-1">
                            <DollarSign className="w-3.5 h-3.5 text-[#a855f7]" />
                            <span className="text-[10px] text-white/50 uppercase tracking-wider">Value</span>
                        </div>
                        <p className="text-lg font-bold text-white">
                            {formatNumber(selectedEntityData.current_value_usd)}
                        </p>
                    </div>

                    {/* Avg Entry */}
                    <div className="p-3 rounded-xl bg-white/5 border border-white/10">
                        <div className="flex items-center gap-2 mb-1">
                            <Target className="w-3.5 h-3.5 text-amber-400" />
                            <span className="text-[10px] text-white/50 uppercase tracking-wider">Avg Entry</span>
                        </div>
                        <p className="text-lg font-bold text-white">
                            {selectedEntityData.avg_entry_price > 0
                                ? formatNumber(selectedEntityData.avg_entry_price)
                                : <span className="text-white/40">N/A</span>}
                        </p>
                        {selectedEntityData.avg_entry_price === 0 && (
                            <p className="text-[9px] text-white/30 mt-0.5">Seized assets</p>
                        )}
                    </div>

                    {/* P&L */}
                    <div className="p-3 rounded-xl bg-white/5 border border-white/10">
                        <div className="flex items-center gap-2 mb-1">
                            {selectedEntityData.avg_entry_price > 0 ? (
                                selectedEntityData.unrealized_pnl >= 0 ? (
                                    <TrendingUp className="w-3.5 h-3.5 text-emerald-400" />
                                ) : (
                                    <TrendingDown className="w-3.5 h-3.5 text-red-400" />
                                )
                            ) : (
                                <BarChart3 className="w-3.5 h-3.5 text-white/40" />
                            )}
                            <span className="text-[10px] text-white/50 uppercase tracking-wider">Unrealized P&L</span>
                        </div>
                        {selectedEntityData.avg_entry_price > 0 ? (
                            <p className={`text-lg font-bold ${selectedEntityData.unrealized_pnl >= 0 ? "text-emerald-400" : "text-red-400"}`}>
                                {selectedEntityData.unrealized_pnl >= 0 ? "+" : ""}{formatNumber(selectedEntityData.unrealized_pnl)}
                                <span className="text-xs ml-1">
                                    ({selectedEntityData.unrealized_pnl_pct >= 0 ? "+" : ""}{selectedEntityData.unrealized_pnl_pct.toFixed(1)}%)
                                </span>
                            </p>
                        ) : (
                            <p className="text-lg font-bold text-white/40">N/A</p>
                        )}
                    </div>
                </motion.div>
            )}

            {/* Loading state */}
            {loading && !data && (
                <div className="glass-card p-8 text-center flex items-center justify-center" style={{ height: "calc(100vh - 320px)", minHeight: "400px" }}>
                    <div>
                        <RefreshCw className="w-8 h-8 text-[#4ecdc4] animate-spin mx-auto mb-3" />
                        <p className="text-slate-400 text-sm">Loading Treasury data...</p>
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
                            <h3 className="text-lg font-semibold text-white">Bitcoin Treasury - {selectedEntityData?.entity_name}</h3>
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
                                data={zoomedChartData}
                                margin={{ top: 20, right: 60, bottom: 25, left: 60 }}
                                onMouseDown={handleMouseDown}
                                onMouseMove={handleMouseMove}
                                onMouseUp={handleMouseUp}
                            >
                                <defs>
                                    <linearGradient id="holdingsGradientFS" x1="0" y1="0" x2="0" y2="1">
                                        <stop offset="0%" stopColor={selectedEntityData?.color || "#4ecdc4"} stopOpacity={0.4} />
                                        <stop offset="100%" stopColor={selectedEntityData?.color || "#4ecdc4"} stopOpacity={0.05} />
                                    </linearGradient>
                                </defs>
                                <XAxis dataKey="date" stroke="#444" fontSize={11} interval="preserveStartEnd" />
                                <YAxis yAxisId="left" stroke={selectedEntityData?.color || "#4ecdc4"} fontSize={11} domain={["dataMin", "dataMax"]} tickFormatter={(v) => formatBTC(v)} />
                                <YAxis yAxisId="right" orientation="right" stroke="#888" fontSize={11} domain={["dataMin", "dataMax"]} tickFormatter={(v) => v >= 1000 ? `$${(v / 1000).toFixed(0)}K` : `$${v.toFixed(0)}`} />
                                <Tooltip content={<CustomTooltip />} />
                                <Area yAxisId="left" type="stepAfter" dataKey="holdings" stroke={selectedEntityData?.color || "#4ecdc4"} strokeWidth={2.5} fill="url(#holdingsGradientFS)" />
                                <Line yAxisId="right" type="monotone" dataKey="btcPrice" stroke="#ffffff" strokeWidth={2} dot={false} connectNulls />
                                {refAreaLeft && refAreaRight && (
                                    <ReferenceArea x1={refAreaLeft} x2={refAreaRight} stroke="rgba(78, 205, 196, 0.8)" strokeWidth={1} fill="rgba(78, 205, 196, 0.2)" fillOpacity={0.3} />
                                )}
                            </ComposedChart>
                        </ResponsiveContainer>
                    </div>
                </div>
            )}

            {/* Main Chart */}
            {data && chartData.length > 0 && (
                <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.3, delay: 0.2 }}
                    className="rounded-xl overflow-hidden border border-white/10 relative"
                    style={{ backgroundColor: "#0d0d0d", height: "calc(100vh - 420px)", minHeight: "400px" }}
                    onDoubleClick={handleZoomReset}
                >
                    {/* AlphaNatt Watermark */}
                    <div className="absolute inset-0 flex items-center justify-center pointer-events-none z-10">
                        <span className="text-[40px] font-bold text-white/[0.06] tracking-widest uppercase">
                            AlphaNatt
                        </span>
                    </div>

                    <div className="h-full w-full">
                        <ResponsiveContainer width="100%" height="100%">
                            <ComposedChart
                                data={zoomedChartData}
                                margin={{ top: 20, right: 60, bottom: 25, left: 60 }}
                                onMouseDown={handleMouseDown}
                                onMouseMove={handleMouseMove}
                                onMouseUp={handleMouseUp}
                            >
                                <defs>
                                    <linearGradient id="holdingsGradient" x1="0" y1="0" x2="0" y2="1">
                                        <stop offset="0%" stopColor={selectedEntityData?.color || "#4ecdc4"} stopOpacity={0.4} />
                                        <stop offset="100%" stopColor={selectedEntityData?.color || "#4ecdc4"} stopOpacity={0.05} />
                                    </linearGradient>
                                </defs>

                                {/* X-Axis */}
                                <XAxis
                                    dataKey="date"
                                    stroke="#444"
                                    fontSize={9}
                                    interval={Math.max(1, Math.floor(chartData.length / 12))}
                                    axisLine={{ stroke: "#333" }}
                                    tickLine={{ stroke: "#333" }}
                                    tick={{ fill: "#888" }}
                                    height={35}
                                />

                                {/* Left Y-Axis - Holdings */}
                                <YAxis
                                    yAxisId="left"
                                    stroke="#444"
                                    fontSize={9}
                                    domain={["dataMin", "dataMax"]}
                                    axisLine={{ stroke: selectedEntityData?.color || "#4ecdc4" }}
                                    tickLine={{ stroke: "#555" }}
                                    tick={{ fill: selectedEntityData?.color || "#4ecdc4" }}
                                    tickFormatter={(v) => formatBTC(v)}
                                    label={{
                                        value: "BTC Holdings",
                                        angle: -90,
                                        position: "insideLeft",
                                        fill: selectedEntityData?.color || "#4ecdc4",
                                        fontSize: 10,
                                        offset: -10
                                    }}
                                />

                                {/* Right Y-Axis - BTC Price */}
                                <YAxis
                                    yAxisId="right"
                                    orientation="right"
                                    stroke="#ffffff"
                                    fontSize={9}
                                    domain={["dataMin", "dataMax"]}
                                    axisLine={{ stroke: "#ffffff50" }}
                                    tickLine={{ stroke: "#666" }}
                                    tick={{ fill: "#ffffff" }}
                                    tickFormatter={(v) => {
                                        if (v >= 1000) return `$${(v / 1000).toFixed(0)}K`;
                                        return `$${v.toFixed(0)}`;
                                    }}
                                    label={{
                                        value: "BTC Price",
                                        angle: 90,
                                        position: "insideRight",
                                        fill: "#ffffff",
                                        fontSize: 10,
                                        offset: -10
                                    }}
                                />

                                <Tooltip content={<CustomTooltip />} />

                                {/* Holdings Area */}
                                <Area
                                    yAxisId="left"
                                    type="stepAfter"
                                    dataKey="holdings"
                                    stroke={selectedEntityData?.color || "#4ecdc4"}
                                    strokeWidth={2}
                                    fill="url(#holdingsGradient)"
                                    isAnimationActive={false}
                                />

                                {/* BTC Price Line */}
                                <Line
                                    yAxisId="right"
                                    type="monotone"
                                    dataKey="btcPrice"
                                    stroke="#ffffff"
                                    strokeWidth={1.5}
                                    dot={false}
                                    connectNulls
                                    isAnimationActive={false}
                                />

                                {/* Zoom selection area */}
                                {refAreaLeft && refAreaRight && (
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

                    {/* Bottom Legend */}
                    <div className="absolute bottom-0 left-0 right-0 flex items-center justify-center gap-6 py-1.5 bg-black/70">
                        <div className="flex items-center gap-1.5">
                            <div className="w-3 h-3 rounded-sm" style={{ backgroundColor: selectedEntityData?.color || "#4ecdc4" }}></div>
                            <span className="text-[9px] text-white/50">BTC Holdings</span>
                        </div>
                        <div className="flex items-center gap-1.5">
                            <div className="w-3 h-0.5 bg-white rounded"></div>
                            <span className="text-[9px] text-white/50">BTC Price</span>
                        </div>
                    </div>
                </motion.div>
            )}

            {/* Recent Transactions */}
            {selectedEntityData && selectedEntityData.transactions.length > 0 && (
                <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.3, delay: 0.3 }}
                    className="mt-4 p-4 rounded-xl border border-white/10 bg-black/30"
                >
                    <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
                        <BarChart3 className="w-4 h-4 text-[#4ecdc4]" />
                        Recent Transactions
                    </h3>
                    <div className="space-y-2 max-h-[200px] overflow-y-auto">
                        {selectedEntityData.transactions.slice(0, 10).map((tx, i) => (
                            <div
                                key={i}
                                className="flex items-center justify-between p-2 rounded-lg bg-white/5"
                            >
                                <div className="flex items-center gap-3">
                                    <span className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase ${
                                        tx.type === "buy" ? "bg-emerald-500/20 text-emerald-400" : "bg-red-500/20 text-red-400"
                                    }`}>
                                        {tx.type}
                                    </span>
                                    <span className="text-xs text-white/60">
                                        {new Date(tx.date).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" })}
                                    </span>
                                </div>
                                <div className="text-right">
                                    <p className="text-xs font-semibold text-white">
                                        {tx.type === "buy" ? "+" : "-"}{formatBTC(Math.abs(tx.amount))} BTC
                                    </p>
                                    <p className="text-[10px] text-white/50">
                                        {formatNumber(tx.value_usd)}
                                    </p>
                                </div>
                            </div>
                        ))}
                    </div>
                </motion.div>
            )}

            {/* Description */}
            {data && (
                <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.3, delay: 0.4 }}
                    className="mt-4 p-4 rounded-xl border border-white/10 bg-black/30"
                >
                    <h3 className="text-sm font-semibold text-white mb-2">Bitcoin Treasury Tracker</h3>
                    <p className="text-xs text-slate-400 mb-3">
                        Track Bitcoin holdings of major institutional players. Strategy (formerly MicroStrategy) is the largest
                        corporate holder of Bitcoin, while the US Government holds seized Bitcoin from various enforcement actions.
                    </p>
                    <p className="text-[10px] text-slate-500">
                        Data source: CoinGecko Public Treasury API • Updated every 5 minutes
                    </p>
                </motion.div>
            )}
        </div>
    );
}
