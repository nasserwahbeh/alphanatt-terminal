"use client";

import { useState, useMemo } from "react";
import { motion } from "framer-motion";
import {
    ArrowLeft,
    RefreshCw,
    Search,
    TrendingUp,
    TrendingDown,
    ExternalLink,
    Activity,
    DollarSign,
    ChevronDown,
    ArrowUpRight,
    ArrowDownRight,
} from "lucide-react";
import Link from "next/link";
import { API_BASE_URL } from "@/config/api";
import AuthGate from "@/components/AuthGate";
import {
    BarChart,
    Bar,
    XAxis,
    YAxis,
    Tooltip,
    ResponsiveContainer,
    PieChart,
    Pie,
    Cell,
} from "recharts";

// Types
interface TopTrader {
    rank: number;
    address: string;
    address_label: string | null;
    bought_usd: number;
    sold_usd: number;
    pnl_usd: number;
    pnl_percentage: number | null;
    trade_count: number;
    is_profitable: boolean;
    explorer_url: string;
}

interface RecentTrade {
    timestamp: string;
    type: string;
    amount_token: number;
    amount_usd: number;
    price_usd: number;
    trader_address: string;
    tx_hash: string | null;
    explorer_url: string;
}

interface TokenInfo {
    name: string;
    symbol: string;
    address: string;
    network: string;
    network_name: string;
    price_usd: number | null;
}

interface SmartMoneyMetrics {
    total_buy_volume_usd: number;
    total_sell_volume_usd: number;
    net_flow_usd: number;
    flow_signal: string;
    profitable_traders_pct: number;
    avg_pnl_usd: number;
}

interface SmartMoneyData {
    token: TokenInfo;
    top_traders: TopTrader[];
    recent_trades: RecentTrade[];
    metrics: SmartMoneyMetrics;
    last_updated: string;
}

interface Network {
    id: string;
    name: string;
}

// Supported networks
const NETWORKS: Network[] = [
    { id: "eth", name: "Ethereum" },
    { id: "solana", name: "Solana" },
    { id: "base", name: "Base" },
    { id: "arbitrum", name: "Arbitrum" },
    { id: "polygon_pos", name: "Polygon" },
    { id: "bsc", name: "BNB Chain" },
];

// Example tokens
const EXAMPLE_TOKENS = [
    { network: "eth", address: "0x6982508145454ce325ddbe47a25d4ec3d2311933", name: "PEPE" },
    { network: "eth", address: "0x95ad61b0a150d79219dcf64e1e6cc01f0b64c4ce", name: "SHIB" },
    { network: "base", address: "0x532f27101965dd16442e59d40670faf5ebb142e4", name: "BRETT" },
    { network: "solana", address: "DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263", name: "BONK" },
];

export default function SmartMoneyPage() {
    const [network, setNetwork] = useState<string>("eth");
    const [tokenAddress, setTokenAddress] = useState<string>("");
    const [data, setData] = useState<SmartMoneyData | null>(null);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState<string | null>(null);
    const [networkDropdownOpen, setNetworkDropdownOpen] = useState(false);

    const selectedNetwork = NETWORKS.find(n => n.id === network) || NETWORKS[0];

    const fetchData = async () => {
        if (!tokenAddress.trim()) {
            setError("Please enter a token address");
            return;
        }

        setLoading(true);
        setError(null);

        try {
            const res = await fetch(`${API_BASE_URL}/api/smart-money/data/${network}/${tokenAddress.trim()}`);
            if (!res.ok) {
                const errData = await res.json().catch(() => ({}));
                throw new Error(errData.detail || `HTTP ${res.status}: ${res.statusText}`);
            }
            const json = await res.json();
            setData(json);
        } catch (err) {
            setError(err instanceof Error ? err.message : "Unknown error");
            setData(null);
        } finally {
            setLoading(false);
        }
    };

    const handleExampleClick = (example: typeof EXAMPLE_TOKENS[0]) => {
        setNetwork(example.network);
        setTokenAddress(example.address);
    };

    const handleSubmit = (e: React.FormEvent) => {
        e.preventDefault();
        fetchData();
    };

    // Truncate address
    const truncateAddress = (addr: string) => {
        if (addr.length > 12) return `${addr.slice(0, 6)}...${addr.slice(-4)}`;
        return addr;
    };

    // Format large numbers
    const formatNumber = (num: number) => {
        if (Math.abs(num) >= 1e9) return `${(num / 1e9).toFixed(2)}B`;
        if (Math.abs(num) >= 1e6) return `${(num / 1e6).toFixed(2)}M`;
        if (Math.abs(num) >= 1e3) return `${(num / 1e3).toFixed(2)}K`;
        return num.toFixed(2);
    };

    // Format timestamp
    const formatTime = (ts: string) => {
        try {
            const date = new Date(ts);
            return date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
        } catch {
            return ts.slice(11, 16);
        }
    };

    // Flow signal color
    const getFlowColor = (signal: string) => {
        switch (signal) {
            case "ACCUMULATING": return "#22c55e";
            case "DISTRIBUTING": return "#ef4444";
            default: return "#eab308";
        }
    };

    // Pie chart data for buy/sell flow
    const flowPieData = useMemo(() => {
        if (!data?.metrics) return [];
        const total = data.metrics.total_buy_volume_usd + data.metrics.total_sell_volume_usd;
        if (total === 0) return [];
        return [
            { name: "Buys", value: data.metrics.total_buy_volume_usd, color: "#22c55e" },
            { name: "Sells", value: data.metrics.total_sell_volume_usd, color: "#ef4444" },
        ];
    }, [data?.metrics]);

    // Top traders bar chart data
    const tradersChartData = useMemo(() => {
        if (!data?.top_traders) return [];
        return data.top_traders.slice(0, 10).map((t, i) => ({
            name: `#${t.rank}`,
            pnl: t.pnl_usd,
            fill: t.is_profitable ? "#22c55e" : "#ef4444",
        }));
    }, [data?.top_traders]);

    // Custom tooltip
    const ChartTooltip = ({ active, payload, label }: any) => {
        if (active && payload?.length) {
            return (
                <div className="bg-black/95 border border-white/10 rounded-lg p-3 backdrop-blur-sm">
                    <p className="text-xs text-white/60 mb-1">{label}</p>
                    <p className="text-sm font-semibold" style={{ color: payload[0].payload.fill }}>
                        PnL: ${formatNumber(payload[0].value)}
                    </p>
                </div>
            );
        }
        return null;
    };

    return (
        <AuthGate accessLevel="free">
            <div className="min-h-screen px-4 py-6 md:px-8 lg:px-12">
                <div className="max-w-7xl mx-auto">
                    {/* Header */}
                    <motion.div
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.4 }}
                        className="mb-6"
                    >
                        <div className="flex items-center justify-between">
                            <Link
                            href="/"
                            className="inline-flex items-center gap-2 text-white hover:text-[#95d5b2] transition-colors text-sm"
                        >
                            <ArrowLeft className="w-3 h-3" />
                            <span>Back</span>
                        </Link>
                    </div>

                    <div className="mt-4">
                        <h1 className="text-2xl font-bold text-white mb-2">Smart Money Tracker</h1>
                        <p className="text-sm text-white/60">
                            Track top profitable traders and analyze smart money flow for any token.
                            Data powered by CoinGecko.
                        </p>
                    </div>
                </motion.div>

                {/* Search Form */}
                <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.4, delay: 0.1 }}
                    className="glass-card p-4 mb-6"
                >
                    <form onSubmit={handleSubmit} className="space-y-4">
                        <div className="flex flex-col md:flex-row gap-3">
                            {/* Network Selector */}
                            <div className="relative w-full md:w-48">
                                <button
                                    type="button"
                                    onClick={() => setNetworkDropdownOpen(!networkDropdownOpen)}
                                    className="w-full flex items-center justify-between px-4 py-3 rounded-lg bg-black/30 border border-white/10 text-white text-sm hover:border-white/20 transition-all"
                                >
                                    <span>{selectedNetwork.name}</span>
                                    <ChevronDown className={`w-4 h-4 transition-transform ${networkDropdownOpen ? "rotate-180" : ""}`} />
                                </button>
                                {networkDropdownOpen && (
                                    <div className="absolute top-full mt-1 w-full bg-black/95 border border-white/10 rounded-lg overflow-hidden z-20">
                                        {NETWORKS.map(n => (
                                            <button
                                                key={n.id}
                                                type="button"
                                                onClick={() => {
                                                    setNetwork(n.id);
                                                    setNetworkDropdownOpen(false);
                                                }}
                                                className={`w-full px-4 py-2 text-left text-sm hover:bg-white/10 transition-colors ${
                                                    n.id === network ? "text-[#4ecdc4] bg-white/5" : "text-white"
                                                }`}
                                            >
                                                {n.name}
                                            </button>
                                        ))}
                                    </div>
                                )}
                            </div>

                            {/* Token Address Input */}
                            <div className="flex-1">
                                <input
                                    type="text"
                                    value={tokenAddress}
                                    onChange={(e) => setTokenAddress(e.target.value)}
                                    placeholder="Enter token contract address..."
                                    className="w-full px-4 py-3 rounded-lg bg-black/30 border border-white/10 text-white text-sm placeholder-white/40 focus:outline-none focus:border-[#4ecdc4]/50 transition-all"
                                />
                            </div>

                            {/* Search Button */}
                            <button
                                type="submit"
                                disabled={loading}
                                className="px-6 py-3 rounded-lg bg-gradient-to-r from-[#4ecdc4] to-[#556cd6] text-white font-medium text-sm hover:opacity-90 transition-all disabled:opacity-50 flex items-center gap-2"
                            >
                                {loading ? (
                                    <RefreshCw className="w-4 h-4 animate-spin" />
                                ) : (
                                    <Search className="w-4 h-4" />
                                )}
                                <span>Analyze</span>
                            </button>
                        </div>

                        {/* Example Tokens */}
                        <div className="flex flex-wrap gap-2">
                            <span className="text-xs text-white/40">Try:</span>
                            {EXAMPLE_TOKENS.map((ex, i) => (
                                <button
                                    key={i}
                                    type="button"
                                    onClick={() => handleExampleClick(ex)}
                                    className="text-xs px-2 py-1 rounded bg-white/5 border border-white/10 text-white/60 hover:text-white hover:border-white/20 transition-all"
                                >
                                    {ex.name} ({ex.network.toUpperCase()})
                                </button>
                            ))}
                        </div>
                    </form>
                </motion.div>

                {/* Error */}
                {error && (
                    <div className="glass-card p-4 border-red-500/30 mb-6 text-sm">
                        <p className="text-red-400">{error}</p>
                    </div>
                )}

                {/* Loading */}
                {loading && (
                    <div className="glass-card p-12 text-center">
                        <div className="animate-pulse text-2xl mb-2">🧠</div>
                        <p className="text-white text-sm">Analyzing smart money...</p>
                    </div>
                )}

                {/* Results */}
                {data && !loading && (
                    <motion.div
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.4 }}
                        className="space-y-4"
                    >
                        {/* Token Info Header */}
                        <div className="glass-card p-4">
                            <div className="flex items-center justify-between flex-wrap gap-4">
                                <div>
                                    <h2 className="text-xl font-bold text-white">
                                        {data.token.name} ({data.token.symbol})
                                    </h2>
                                    <p className="text-xs text-white/60 mt-1">
                                        {data.token.network_name} • {truncateAddress(data.token.address)}
                                    </p>
                                </div>
                                <div className="flex items-center gap-4">
                                    {/* Flow Signal Badge */}
                                    <div
                                        className="px-4 py-2 rounded-lg border"
                                        style={{
                                            borderColor: getFlowColor(data.metrics.flow_signal),
                                            backgroundColor: `${getFlowColor(data.metrics.flow_signal)}20`,
                                        }}
                                    >
                                        <div className="text-xs text-white/60">Smart Money Flow</div>
                                        <div
                                            className="text-lg font-bold"
                                            style={{ color: getFlowColor(data.metrics.flow_signal) }}
                                        >
                                            {data.metrics.flow_signal}
                                        </div>
                                    </div>
                                </div>
                            </div>
                        </div>

                        {/* Metrics Row */}
                        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                            <div className="glass-card p-4 text-center">
                                <div className="text-xs text-white/40 mb-1">Total Buy Volume</div>
                                <div className="text-xl font-bold text-[#22c55e]">
                                    ${formatNumber(data.metrics.total_buy_volume_usd)}
                                </div>
                            </div>
                            <div className="glass-card p-4 text-center">
                                <div className="text-xs text-white/40 mb-1">Total Sell Volume</div>
                                <div className="text-xl font-bold text-[#ef4444]">
                                    ${formatNumber(data.metrics.total_sell_volume_usd)}
                                </div>
                            </div>
                            <div className="glass-card p-4 text-center">
                                <div className="text-xs text-white/40 mb-1">Net Flow</div>
                                <div className={`text-xl font-bold ${data.metrics.net_flow_usd >= 0 ? "text-[#22c55e]" : "text-[#ef4444]"}`}>
                                    {data.metrics.net_flow_usd >= 0 ? "+" : ""}${formatNumber(data.metrics.net_flow_usd)}
                                </div>
                            </div>
                            <div className="glass-card p-4 text-center">
                                <div className="text-xs text-white/40 mb-1">Profitable Traders</div>
                                <div className="text-xl font-bold text-[#4ecdc4]">
                                    {data.metrics.profitable_traders_pct.toFixed(1)}%
                                </div>
                            </div>
                        </div>

                        {/* Charts Row */}
                        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                            {/* Buy/Sell Flow Pie */}
                            <div className="glass-card p-4">
                                <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
                                    <DollarSign className="w-4 h-4 text-[#4ecdc4]" />
                                    Buy vs Sell Volume
                                </h3>
                                <div className="h-[200px] flex items-center justify-center">
                                    {flowPieData.length > 0 ? (
                                        <ResponsiveContainer width="100%" height="100%">
                                            <PieChart>
                                                <Pie
                                                    data={flowPieData}
                                                    cx="50%"
                                                    cy="50%"
                                                    innerRadius={50}
                                                    outerRadius={80}
                                                    paddingAngle={3}
                                                    dataKey="value"
                                                    label={({ name, percent }) => `${name} ${((percent ?? 0) * 100).toFixed(0)}%`}
                                                    labelLine={false}
                                                >
                                                    {flowPieData.map((entry, index) => (
                                                        <Cell key={`cell-${index}`} fill={entry.color} />
                                                    ))}
                                                </Pie>
                                                <Tooltip
                                                    formatter={(value: number) => [`$${formatNumber(value)}`, "Volume"]}
                                                    contentStyle={{
                                                        backgroundColor: "rgba(0,0,0,0.9)",
                                                        border: "1px solid rgba(255,255,255,0.1)",
                                                        borderRadius: "8px",
                                                    }}
                                                />
                                            </PieChart>
                                        </ResponsiveContainer>
                                    ) : (
                                        <p className="text-white/40 text-sm">No volume data</p>
                                    )}
                                </div>
                            </div>

                            {/* Top Traders PnL Chart */}
                            <div className="glass-card p-4">
                                <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
                                    <Activity className="w-4 h-4 text-[#4ecdc4]" />
                                    Top 10 Traders PnL
                                </h3>
                                <div className="h-[200px]">
                                    {tradersChartData.length > 0 ? (
                                        <ResponsiveContainer width="100%" height="100%">
                                            <BarChart data={tradersChartData}>
                                                <XAxis dataKey="name" stroke="#475569" fontSize={10} />
                                                <YAxis
                                                    stroke="#475569"
                                                    fontSize={10}
                                                    tickFormatter={(v) => `$${formatNumber(v)}`}
                                                />
                                                <Tooltip content={<ChartTooltip />} />
                                                <Bar dataKey="pnl" radius={[4, 4, 0, 0]}>
                                                    {tradersChartData.map((entry, index) => (
                                                        <Cell key={`cell-${index}`} fill={entry.fill} />
                                                    ))}
                                                </Bar>
                                            </BarChart>
                                        </ResponsiveContainer>
                                    ) : (
                                        <p className="text-white/40 text-sm text-center">No trader data</p>
                                    )}
                                </div>
                            </div>
                        </div>

                        {/* Top Traders Table */}
                        <div className="glass-card p-4">
                            <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
                                <TrendingUp className="w-4 h-4 text-[#4ecdc4]" />
                                Top Traders Leaderboard
                            </h3>
                            <div className="overflow-x-auto">
                                <table className="w-full text-sm">
                                    <thead>
                                        <tr className="text-white/40 text-xs border-b border-white/10">
                                            <th className="text-left py-2 px-2">#</th>
                                            <th className="text-left py-2 px-2">Address</th>
                                            <th className="text-right py-2 px-2">Bought</th>
                                            <th className="text-right py-2 px-2">Sold</th>
                                            <th className="text-right py-2 px-2">PnL</th>
                                            <th className="text-right py-2 px-2">%</th>
                                            <th className="text-right py-2 px-2">Trades</th>
                                            <th className="text-center py-2 px-2">Link</th>
                                        </tr>
                                    </thead>
                                    <tbody>
                                        {data.top_traders.slice(0, 50).map((trader) => (
                                            <tr
                                                key={trader.rank}
                                                className="border-b border-white/5 hover:bg-white/5 transition-colors"
                                            >
                                                <td className="py-2 px-2 text-white/60">{trader.rank}</td>
                                                <td className="py-2 px-2">
                                                    <span className="text-white font-mono">
                                                        {trader.address_label || truncateAddress(trader.address)}
                                                    </span>
                                                </td>
                                                <td className="py-2 px-2 text-right text-[#22c55e]">
                                                    ${formatNumber(trader.bought_usd)}
                                                </td>
                                                <td className="py-2 px-2 text-right text-[#ef4444]">
                                                    ${formatNumber(trader.sold_usd)}
                                                </td>
                                                <td className={`py-2 px-2 text-right font-semibold ${trader.is_profitable ? "text-[#22c55e]" : "text-[#ef4444]"}`}>
                                                    {trader.pnl_usd >= 0 ? "+" : ""}${formatNumber(trader.pnl_usd)}
                                                </td>
                                                <td className={`py-2 px-2 text-right ${trader.is_profitable ? "text-[#22c55e]" : "text-[#ef4444]"}`}>
                                                    {trader.pnl_percentage ? `${trader.pnl_percentage >= 0 ? "+" : ""}${trader.pnl_percentage.toFixed(1)}%` : "-"}
                                                </td>
                                                <td className="py-2 px-2 text-right text-white/60">
                                                    {trader.trade_count}
                                                </td>
                                                <td className="py-2 px-2 text-center">
                                                    <a
                                                        href={trader.explorer_url}
                                                        target="_blank"
                                                        rel="noopener noreferrer"
                                                        className="text-[#4ecdc4] hover:text-white transition-colors"
                                                    >
                                                        <ExternalLink className="w-3 h-3 inline" />
                                                    </a>
                                                </td>
                                            </tr>
                                        ))}
                                    </tbody>
                                </table>
                            </div>
                        </div>

                        {/* Recent Trades Feed */}
                        <div className="glass-card p-4">
                            <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
                                <Activity className="w-4 h-4 text-[#4ecdc4]" />
                                Recent Large Trades (24h)
                            </h3>
                            <div className="space-y-2 max-h-[300px] overflow-y-auto">
                                {data.recent_trades.slice(0, 50).map((trade, i) => (
                                    <div
                                        key={i}
                                        className="flex items-center justify-between py-2 px-3 rounded-lg bg-white/5 hover:bg-white/10 transition-colors"
                                    >
                                        <div className="flex items-center gap-3">
                                            <div className={`p-1.5 rounded ${trade.type === "buy" ? "bg-[#22c55e]/20" : "bg-[#ef4444]/20"}`}>
                                                {trade.type === "buy" ? (
                                                    <ArrowUpRight className="w-4 h-4 text-[#22c55e]" />
                                                ) : (
                                                    <ArrowDownRight className="w-4 h-4 text-[#ef4444]" />
                                                )}
                                            </div>
                                            <div>
                                                <div className="text-sm text-white font-medium">
                                                    {trade.type.toUpperCase()} ${formatNumber(trade.amount_usd)}
                                                </div>
                                                <div className="text-xs text-white/40">
                                                    {truncateAddress(trade.trader_address)} • {formatTime(trade.timestamp)}
                                                </div>
                                            </div>
                                        </div>
                                        <div className="text-right">
                                            <div className="text-xs text-white/60">
                                                @ ${trade.price_usd < 0.01 ? trade.price_usd.toExponential(2) : trade.price_usd.toFixed(4)}
                                            </div>
                                        </div>
                                    </div>
                                ))}
                                {data.recent_trades.length === 0 && (
                                    <p className="text-white/40 text-sm text-center py-4">No recent trades found</p>
                                )}
                            </div>
                        </div>
                    </motion.div>
                )}
                </div>
            </div>
        </AuthGate>
    );
}
