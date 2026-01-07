"use client";

import { useEffect, useState, useMemo } from "react";
import { motion } from "framer-motion";
import {
    ArrowLeft,
    RefreshCw,
    Search,
    Users,
    TrendingUp,
    ExternalLink,
    PieChart,
    ChevronDown,
} from "lucide-react";
import Link from "next/link";
import { API_BASE_URL } from "@/config/api";
import AuthGate from "@/components/AuthGate";
import {
    LineChart,
    Line,
    XAxis,
    YAxis,
    Tooltip,
    ResponsiveContainer,
    PieChart as RechartsPie,
    Pie,
    Cell,
} from "recharts";

// Types
interface TokenHolder {
    rank: number;
    address: string;
    address_label: string | null;
    balance: number;
    percentage: number;
    usd_value: number | null;
    explorer_url: string;
}

interface HolderChartPoint {
    date: string;
    holder_count: number;
}

interface TokenInfo {
    name: string;
    symbol: string;
    address: string;
    network: string;
    network_name: string;
    price_usd: number | null;
    market_cap_usd: number | null;
    total_supply: number | null;
}

interface ConcentrationMetrics {
    top_10_percentage: number;
    top_50_percentage: number;
    gini_coefficient: number;
    total_holders_shown: number;
    whale_count: number;
}

interface WhaleData {
    token: TokenInfo;
    top_holders: TokenHolder[];
    holder_chart: HolderChartPoint[];
    concentration_metrics: ConcentrationMetrics;
    last_updated: string;
}

interface Network {
    id: string;
    name: string;
    explorer: string;
}

// Supported networks
const NETWORKS: Network[] = [
    { id: "eth", name: "Ethereum", explorer: "https://etherscan.io" },
    { id: "solana", name: "Solana", explorer: "https://solscan.io" },
    { id: "base", name: "Base", explorer: "https://basescan.org" },
    { id: "arbitrum", name: "Arbitrum", explorer: "https://arbiscan.io" },
    { id: "polygon_pos", name: "Polygon", explorer: "https://polygonscan.com" },
    { id: "bsc", name: "BNB Chain", explorer: "https://bscscan.com" },
];

// Example tokens for quick selection
const EXAMPLE_TOKENS = [
    { network: "eth", address: "0xdac17f958d2ee523a2206206994597c13d831ec7", name: "USDT" },
    { network: "eth", address: "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48", name: "USDC" },
    { network: "eth", address: "0x6982508145454ce325ddbe47a25d4ec3d2311933", name: "PEPE" },
    { network: "solana", address: "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v", name: "USDC" },
];

// Pie chart colors
const PIE_COLORS = ["#ef4444", "#f97316", "#eab308", "#22c55e", "#3b82f6", "#8b5cf6", "#ec4899", "#06b6d4", "#84cc16", "#64748b"];

export default function WhaleTrackerPage() {
    const [network, setNetwork] = useState<string>("eth");
    const [tokenAddress, setTokenAddress] = useState<string>("");
    const [data, setData] = useState<WhaleData | null>(null);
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
            const res = await fetch(`${API_BASE_URL}/api/whale-tracker/data/${network}/${tokenAddress.trim()}`);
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

    // Truncate address for display
    const truncateAddress = (addr: string) => {
        if (addr.length > 12) return `${addr.slice(0, 6)}...${addr.slice(-4)}`;
        return addr;
    };

    // Format large numbers
    const formatNumber = (num: number) => {
        if (num >= 1e9) return `${(num / 1e9).toFixed(2)}B`;
        if (num >= 1e6) return `${(num / 1e6).toFixed(2)}M`;
        if (num >= 1e3) return `${(num / 1e3).toFixed(2)}K`;
        return num.toFixed(2);
    };

    // Pie chart data for concentration
    const pieData = useMemo(() => {
        if (!data?.top_holders) return [];
        const top10 = data.top_holders.slice(0, 10);
        const top10Total = top10.reduce((sum, h) => sum + h.percentage, 0);
        const rest = 100 - top10Total;

        return [
            ...top10.map((h, i) => ({
                name: h.address_label || truncateAddress(h.address),
                value: h.percentage,
                color: PIE_COLORS[i % PIE_COLORS.length],
            })),
            ...(rest > 0 ? [{ name: "Others", value: rest, color: "#1e293b" }] : []),
        ];
    }, [data?.top_holders]);

    // Custom tooltip for holder chart
    const ChartTooltip = ({ active, payload, label }: any) => {
        if (active && payload?.length) {
            return (
                <div className="bg-black/95 border border-white/10 rounded-lg p-3 backdrop-blur-sm">
                    <p className="text-xs text-white/60 mb-1">{label}</p>
                    <p className="text-sm font-semibold text-[#4ecdc4]">
                        {payload[0].value.toLocaleString()} holders
                    </p>
                </div>
            );
        }
        return null;
    };

    // Get holder tier color
    const getHolderTierColor = (percentage: number) => {
        if (percentage >= 5) return "#ef4444"; // Whale - Red
        if (percentage >= 1) return "#f97316"; // Large - Orange
        if (percentage >= 0.1) return "#eab308"; // Medium - Yellow
        return "#22c55e"; // Small - Green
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
                        <h1 className="text-2xl font-bold text-white mb-2">Whale Tracker</h1>
                        <p className="text-sm text-white/60">
                            Track top token holders and whale concentration across multiple networks.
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
                                <span>Search</span>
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
                        <div className="animate-pulse text-2xl mb-2">🐋</div>
                        <p className="text-white text-sm">Fetching whale data...</p>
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
                                <div className="flex gap-6">
                                    {data.token.price_usd && data.token.price_usd > 0 && (
                                        <div className="text-right">
                                            <div className="text-xs text-white/40">Price</div>
                                            <div className="text-lg font-semibold text-white">
                                                ${data.token.price_usd < 0.01 ? data.token.price_usd.toExponential(2) : data.token.price_usd.toFixed(4)}
                                            </div>
                                        </div>
                                    )}
                                    {data.token.market_cap_usd && data.token.market_cap_usd > 0 && (
                                        <div className="text-right">
                                            <div className="text-xs text-white/40">Market Cap</div>
                                            <div className="text-lg font-semibold text-white">
                                                ${formatNumber(data.token.market_cap_usd)}
                                            </div>
                                        </div>
                                    )}
                                </div>
                            </div>
                        </div>

                        {/* Metrics Row */}
                        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                            <div className="glass-card p-4 text-center">
                                <div className="text-xs text-white/40 mb-1">Top 10 Hold</div>
                                <div className="text-2xl font-bold text-[#ef4444]">
                                    {data.concentration_metrics.top_10_percentage.toFixed(1)}%
                                </div>
                            </div>
                            <div className="glass-card p-4 text-center">
                                <div className="text-xs text-white/40 mb-1">Top 50 Hold</div>
                                <div className="text-2xl font-bold text-[#f97316]">
                                    {data.concentration_metrics.top_50_percentage.toFixed(1)}%
                                </div>
                            </div>
                            <div className="glass-card p-4 text-center">
                                <div className="text-xs text-white/40 mb-1">Whales (&gt;1%)</div>
                                <div className="text-2xl font-bold text-[#4ecdc4]">
                                    {data.concentration_metrics.whale_count}
                                </div>
                            </div>
                            <div className="glass-card p-4 text-center">
                                <div className="text-xs text-white/40 mb-1">Gini Index</div>
                                <div className="text-2xl font-bold text-white">
                                    {data.concentration_metrics.gini_coefficient.toFixed(3)}
                                </div>
                            </div>
                        </div>

                        {/* Charts Row */}
                        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                            {/* Holder History Chart */}
                            {data.holder_chart.length > 0 && (
                                <div className="glass-card p-4">
                                    <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
                                        <TrendingUp className="w-4 h-4 text-[#4ecdc4]" />
                                        Holder Count History
                                    </h3>
                                    <div className="h-[200px]">
                                        <ResponsiveContainer width="100%" height="100%">
                                            <LineChart data={data.holder_chart}>
                                                <XAxis
                                                    dataKey="date"
                                                    stroke="#475569"
                                                    fontSize={10}
                                                    tickFormatter={(v) => v.slice(5, 10)}
                                                />
                                                <YAxis
                                                    stroke="#475569"
                                                    fontSize={10}
                                                    tickFormatter={(v) => formatNumber(v)}
                                                />
                                                <Tooltip content={<ChartTooltip />} />
                                                <Line
                                                    type="monotone"
                                                    dataKey="holder_count"
                                                    stroke="#4ecdc4"
                                                    strokeWidth={2}
                                                    dot={false}
                                                />
                                            </LineChart>
                                        </ResponsiveContainer>
                                    </div>
                                </div>
                            )}

                            {/* Concentration Pie Chart */}
                            <div className="glass-card p-4">
                                <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
                                    <PieChart className="w-4 h-4 text-[#4ecdc4]" />
                                    Top 10 Holder Distribution
                                </h3>
                                <div className="h-[200px]">
                                    <ResponsiveContainer width="100%" height="100%">
                                        <RechartsPie>
                                            <Pie
                                                data={pieData}
                                                cx="50%"
                                                cy="50%"
                                                innerRadius={40}
                                                outerRadius={80}
                                                paddingAngle={2}
                                                dataKey="value"
                                            >
                                                {pieData.map((entry, index) => (
                                                    <Cell key={`cell-${index}`} fill={entry.color} />
                                                ))}
                                            </Pie>
                                            <Tooltip
                                                formatter={(value: number) => [`${value.toFixed(2)}%`, "Holdings"]}
                                                contentStyle={{
                                                    backgroundColor: "rgba(0,0,0,0.9)",
                                                    border: "1px solid rgba(255,255,255,0.1)",
                                                    borderRadius: "8px",
                                                }}
                                            />
                                        </RechartsPie>
                                    </ResponsiveContainer>
                                </div>
                            </div>
                        </div>

                        {/* Top Holders Table */}
                        <div className="glass-card p-4">
                            <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
                                <Users className="w-4 h-4 text-[#4ecdc4]" />
                                Top 100 Holders
                            </h3>
                            <div className="overflow-x-auto">
                                <table className="w-full text-sm">
                                    <thead>
                                        <tr className="text-white/40 text-xs border-b border-white/10">
                                            <th className="text-left py-2 px-2">#</th>
                                            <th className="text-left py-2 px-2">Address</th>
                                            <th className="text-right py-2 px-2">Balance</th>
                                            <th className="text-right py-2 px-2">% Supply</th>
                                            <th className="text-right py-2 px-2">USD Value</th>
                                            <th className="text-center py-2 px-2">Link</th>
                                        </tr>
                                    </thead>
                                    <tbody>
                                        {data.top_holders.slice(0, 100).map((holder) => (
                                            <tr
                                                key={holder.rank}
                                                className="border-b border-white/5 hover:bg-white/5 transition-colors"
                                            >
                                                <td className="py-2 px-2 text-white/60">{holder.rank}</td>
                                                <td className="py-2 px-2">
                                                    <div className="flex items-center gap-2">
                                                        <div
                                                            className="w-2 h-2 rounded-full"
                                                            style={{ backgroundColor: getHolderTierColor(holder.percentage) }}
                                                        />
                                                        <span className="text-white font-mono">
                                                            {holder.address_label || truncateAddress(holder.address)}
                                                        </span>
                                                    </div>
                                                </td>
                                                <td className="py-2 px-2 text-right text-white">
                                                    {formatNumber(holder.balance)}
                                                </td>
                                                <td className="py-2 px-2 text-right font-semibold" style={{ color: getHolderTierColor(holder.percentage) }}>
                                                    {holder.percentage.toFixed(2)}%
                                                </td>
                                                <td className="py-2 px-2 text-right text-white/60">
                                                    {holder.usd_value ? `$${formatNumber(holder.usd_value)}` : "-"}
                                                </td>
                                                <td className="py-2 px-2 text-center">
                                                    <a
                                                        href={holder.explorer_url}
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

                        {/* Legend */}
                        <div className="glass-card p-3">
                            <div className="flex flex-wrap gap-4 text-xs">
                                <div className="flex items-center gap-2">
                                    <div className="w-3 h-3 rounded-full bg-[#ef4444]" />
                                    <span className="text-white/60">Whale (&gt;5%)</span>
                                </div>
                                <div className="flex items-center gap-2">
                                    <div className="w-3 h-3 rounded-full bg-[#f97316]" />
                                    <span className="text-white/60">Large (1-5%)</span>
                                </div>
                                <div className="flex items-center gap-2">
                                    <div className="w-3 h-3 rounded-full bg-[#eab308]" />
                                    <span className="text-white/60">Medium (0.1-1%)</span>
                                </div>
                                <div className="flex items-center gap-2">
                                    <div className="w-3 h-3 rounded-full bg-[#22c55e]" />
                                    <span className="text-white/60">Small (&lt;0.1%)</span>
                                </div>
                            </div>
                        </div>
                    </motion.div>
                )}
                </div>
            </div>
        </AuthGate>
    );
}
