"use client";

import { useEffect, useState, useMemo } from "react";
import { motion } from "framer-motion";
import {
    ArrowLeft,
    RefreshCw,
    Search,
    TrendingUp,
    TrendingDown,
    ExternalLink,
    Image as ImageIcon,
    DollarSign,
    AlertTriangle,
    ChevronDown,
    ChevronUp,
    X,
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
    AreaChart,
    Area,
} from "recharts";

// Types
interface NFTCollection {
    id: string;
    name: string;
    symbol: string | null;
    contract_address: string | null;
    asset_platform: string | null;
    image_url: string | null;
    floor_price_usd: number | null;
    floor_price_native: number | null;
    native_currency: string | null;
    market_cap_usd: number | null;
    volume_24h_usd: number | null;
    volume_24h_native: number | null;
    change_24h: number | null;
    total_supply: number | null;
    owners_count: number | null;
}

interface NFTChartPoint {
    date: string;
    floor_price_usd: number | null;
    floor_price_native: number | null;
    market_cap_usd: number | null;
    volume_24h_usd: number | null;
}

interface MarketplaceTicker {
    marketplace: string;
    marketplace_url: string | null;
    floor_price_usd: number | null;
    floor_price_native: number | null;
    native_currency: string | null;
    volume_24h_usd: number | null;
}

interface ArbitrageOpportunity {
    buy_on: string;
    buy_price_usd: number;
    sell_on: string;
    sell_price_usd: number;
    spread_percentage: number;
    potential_profit_usd: number;
}

interface NFTDetailData {
    collection: NFTCollection;
    price_history: NFTChartPoint[];
    marketplace_prices: MarketplaceTicker[];
    arbitrage_opportunity: ArbitrageOpportunity | null;
    last_updated: string;
}

interface CollectionsResponse {
    collections: NFTCollection[];
    total: number;
    page: number;
    per_page: number;
    last_updated: string;
}

export default function NFTAnalyticsPage() {
    const [collections, setCollections] = useState<NFTCollection[]>([]);
    const [selectedCollection, setSelectedCollection] = useState<NFTDetailData | null>(null);
    const [loading, setLoading] = useState(true);
    const [detailLoading, setDetailLoading] = useState(false);
    const [error, setError] = useState<string | null>(null);
    const [searchQuery, setSearchQuery] = useState("");
    const [sortBy, setSortBy] = useState<"market_cap" | "volume" | "floor">("market_cap");
    const [sortAsc, setSortAsc] = useState(false);

    // Fetch collections on mount
    useEffect(() => {
        fetchCollections();
    }, []);

    const fetchCollections = async () => {
        setLoading(true);
        setError(null);

        try {
            const res = await fetch(`${API_BASE_URL}/api/nft-analytics/collections?per_page=100`);
            if (!res.ok) throw new Error(`HTTP ${res.status}`);
            const data: CollectionsResponse = await res.json();
            setCollections(data.collections);
        } catch (err) {
            setError(err instanceof Error ? err.message : "Failed to fetch collections");
        } finally {
            setLoading(false);
        }
    };

    const fetchCollectionDetail = async (nftId: string) => {
        setDetailLoading(true);

        try {
            const res = await fetch(`${API_BASE_URL}/api/nft-analytics/collection/${nftId}?days=90`);
            if (!res.ok) throw new Error(`HTTP ${res.status}`);
            const data: NFTDetailData = await res.json();
            setSelectedCollection(data);
        } catch (err) {
            setError(err instanceof Error ? err.message : "Failed to fetch collection details");
        } finally {
            setDetailLoading(false);
        }
    };

    // Format number
    const formatNumber = (num: number | null) => {
        if (num === null || num === undefined) return "-";
        if (num >= 1e9) return `${(num / 1e9).toFixed(2)}B`;
        if (num >= 1e6) return `${(num / 1e6).toFixed(2)}M`;
        if (num >= 1e3) return `${(num / 1e3).toFixed(2)}K`;
        return num.toFixed(2);
    };

    // Format price
    const formatPrice = (num: number | null) => {
        if (num === null || num === undefined) return "-";
        if (num < 0.01) return num.toFixed(4);
        return num.toFixed(2);
    };

    // Filtered and sorted collections
    const displayedCollections = useMemo(() => {
        let filtered = collections;

        // Search filter
        if (searchQuery) {
            const query = searchQuery.toLowerCase();
            filtered = filtered.filter(c =>
                c.name.toLowerCase().includes(query) ||
                c.symbol?.toLowerCase().includes(query)
            );
        }

        // Sort
        filtered = [...filtered].sort((a, b) => {
            let aVal = 0, bVal = 0;
            switch (sortBy) {
                case "market_cap":
                    aVal = a.market_cap_usd || 0;
                    bVal = b.market_cap_usd || 0;
                    break;
                case "volume":
                    aVal = a.volume_24h_usd || 0;
                    bVal = b.volume_24h_usd || 0;
                    break;
                case "floor":
                    aVal = a.floor_price_usd || 0;
                    bVal = b.floor_price_usd || 0;
                    break;
            }
            return sortAsc ? aVal - bVal : bVal - aVal;
        });

        return filtered;
    }, [collections, searchQuery, sortBy, sortAsc]);

    // Chart tooltip
    const ChartTooltip = ({ active, payload, label }: any) => {
        if (active && payload?.length) {
            return (
                <div className="bg-black/95 border border-white/10 rounded-lg p-3 backdrop-blur-sm">
                    <p className="text-xs text-white/60 mb-1">{label}</p>
                    {payload.map((p: any, i: number) => (
                        <p key={i} className="text-sm font-semibold" style={{ color: p.stroke }}>
                            {p.name}: ${formatNumber(p.value)}
                        </p>
                    ))}
                </div>
            );
        }
        return null;
    };

    // Sort header component
    const SortHeader = ({ label, field }: { label: string; field: typeof sortBy }) => (
        <th
            className="text-right py-2 px-2 cursor-pointer hover:text-white transition-colors"
            onClick={() => {
                if (sortBy === field) {
                    setSortAsc(!sortAsc);
                } else {
                    setSortBy(field);
                    setSortAsc(false);
                }
            }}
        >
            <div className="flex items-center justify-end gap-1">
                {label}
                {sortBy === field && (
                    sortAsc ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />
                )}
            </div>
        </th>
    );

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
                        <button
                            onClick={fetchCollections}
                            disabled={loading}
                            className="p-2 rounded-lg bg-white/5 border border-white/10 hover:bg-white/10 transition-all"
                        >
                            <RefreshCw className={`w-4 h-4 text-white ${loading ? "animate-spin" : ""}`} />
                        </button>
                    </div>

                    <div className="mt-4">
                        <h1 className="text-2xl font-bold text-white mb-2">NFT Analytics</h1>
                        <p className="text-sm text-white/60">
                            Track NFT collection floor prices, market caps, and marketplace arbitrage opportunities.
                            Data powered by CoinGecko.
                        </p>
                    </div>
                </motion.div>

                {/* Search Bar */}
                <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.4, delay: 0.1 }}
                    className="glass-card p-4 mb-6"
                >
                    <div className="relative">
                        <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-white/40" />
                        <input
                            type="text"
                            value={searchQuery}
                            onChange={(e) => setSearchQuery(e.target.value)}
                            placeholder="Search NFT collections..."
                            className="w-full pl-10 pr-4 py-3 rounded-lg bg-black/30 border border-white/10 text-white text-sm placeholder-white/40 focus:outline-none focus:border-[#4ecdc4]/50 transition-all"
                        />
                    </div>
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
                        <div className="animate-pulse text-2xl mb-2">🖼️</div>
                        <p className="text-white text-sm">Loading NFT collections...</p>
                    </div>
                )}

                {/* Detail Modal */}
                {selectedCollection && (
                    <motion.div
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        exit={{ opacity: 0 }}
                        className="fixed inset-0 z-50 bg-black/90 backdrop-blur-md overflow-y-auto"
                    >
                        <div className="min-h-screen p-4 md:p-8">
                            <div className="max-w-5xl mx-auto">
                                {/* Close Button */}
                                <button
                                    onClick={() => setSelectedCollection(null)}
                                    className="mb-4 p-2 rounded-lg bg-white/5 border border-white/10 hover:bg-white/10 transition-all"
                                >
                                    <X className="w-5 h-5 text-white" />
                                </button>

                                {detailLoading ? (
                                    <div className="glass-card p-12 text-center">
                                        <div className="animate-pulse text-2xl mb-2">🖼️</div>
                                        <p className="text-white text-sm">Loading collection details...</p>
                                    </div>
                                ) : (
                                    <div className="space-y-4">
                                        {/* Collection Header */}
                                        <div className="glass-card p-6">
                                            <div className="flex items-start gap-4">
                                                {selectedCollection.collection.image_url && (
                                                    <img
                                                        src={selectedCollection.collection.image_url}
                                                        alt={selectedCollection.collection.name}
                                                        className="w-20 h-20 rounded-xl object-cover"
                                                    />
                                                )}
                                                <div className="flex-1">
                                                    <h2 className="text-2xl font-bold text-white">
                                                        {selectedCollection.collection.name}
                                                    </h2>
                                                    <p className="text-sm text-white/60 mt-1">
                                                        {selectedCollection.collection.asset_platform || "Ethereum"}
                                                        {selectedCollection.collection.total_supply && ` • ${formatNumber(selectedCollection.collection.total_supply)} items`}
                                                        {selectedCollection.collection.owners_count && ` • ${formatNumber(selectedCollection.collection.owners_count)} owners`}
                                                    </p>
                                                </div>
                                            </div>

                                            {/* Stats Grid */}
                                            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mt-6">
                                                <div className="text-center p-3 rounded-lg bg-white/5">
                                                    <div className="text-xs text-white/40 mb-1">Floor Price</div>
                                                    <div className="text-xl font-bold text-white">
                                                        ${formatPrice(selectedCollection.collection.floor_price_usd)}
                                                    </div>
                                                    {selectedCollection.collection.floor_price_native && (
                                                        <div className="text-xs text-white/40">
                                                            {selectedCollection.collection.floor_price_native.toFixed(3)} {selectedCollection.collection.native_currency?.toUpperCase()}
                                                        </div>
                                                    )}
                                                </div>
                                                <div className="text-center p-3 rounded-lg bg-white/5">
                                                    <div className="text-xs text-white/40 mb-1">Market Cap</div>
                                                    <div className="text-xl font-bold text-white">
                                                        ${formatNumber(selectedCollection.collection.market_cap_usd)}
                                                    </div>
                                                </div>
                                                <div className="text-center p-3 rounded-lg bg-white/5">
                                                    <div className="text-xs text-white/40 mb-1">24h Volume</div>
                                                    <div className="text-xl font-bold text-white">
                                                        ${formatNumber(selectedCollection.collection.volume_24h_usd)}
                                                    </div>
                                                </div>
                                                <div className="text-center p-3 rounded-lg bg-white/5">
                                                    <div className="text-xs text-white/40 mb-1">24h Change</div>
                                                    <div className={`text-xl font-bold ${(selectedCollection.collection.change_24h || 0) >= 0 ? "text-[#22c55e]" : "text-[#ef4444]"}`}>
                                                        {(selectedCollection.collection.change_24h || 0) >= 0 ? "+" : ""}
                                                        {(selectedCollection.collection.change_24h || 0).toFixed(2)}%
                                                    </div>
                                                </div>
                                            </div>
                                        </div>

                                        {/* Arbitrage Alert */}
                                        {selectedCollection.arbitrage_opportunity && (
                                            <div className="glass-card p-4 border-[#eab308]/30 bg-[#eab308]/10">
                                                <div className="flex items-center gap-3">
                                                    <AlertTriangle className="w-5 h-5 text-[#eab308]" />
                                                    <div>
                                                        <div className="text-sm font-semibold text-[#eab308]">
                                                            Arbitrage Opportunity Detected!
                                                        </div>
                                                        <div className="text-xs text-white/70 mt-1">
                                                            Buy on <span className="text-white font-medium">{selectedCollection.arbitrage_opportunity.buy_on}</span> at ${selectedCollection.arbitrage_opportunity.buy_price_usd.toFixed(2)}
                                                            {" → "}
                                                            Sell on <span className="text-white font-medium">{selectedCollection.arbitrage_opportunity.sell_on}</span> at ${selectedCollection.arbitrage_opportunity.sell_price_usd.toFixed(2)}
                                                            {" = "}
                                                            <span className="text-[#22c55e] font-semibold">+{selectedCollection.arbitrage_opportunity.spread_percentage.toFixed(1)}% profit</span>
                                                        </div>
                                                    </div>
                                                </div>
                                            </div>
                                        )}

                                        {/* Price History Chart */}
                                        {selectedCollection.price_history.length > 0 && (
                                            <div className="glass-card p-4">
                                                <h3 className="text-sm font-semibold text-white mb-3">Floor Price History (90 days)</h3>
                                                <div className="h-[250px]">
                                                    <ResponsiveContainer width="100%" height="100%">
                                                        <AreaChart data={selectedCollection.price_history}>
                                                            <defs>
                                                                <linearGradient id="floorGradient" x1="0" y1="0" x2="0" y2="1">
                                                                    <stop offset="5%" stopColor="#4ecdc4" stopOpacity={0.3} />
                                                                    <stop offset="95%" stopColor="#4ecdc4" stopOpacity={0} />
                                                                </linearGradient>
                                                            </defs>
                                                            <XAxis
                                                                dataKey="date"
                                                                stroke="#475569"
                                                                fontSize={10}
                                                                tickFormatter={(v) => v.slice(5, 10)}
                                                            />
                                                            <YAxis
                                                                stroke="#475569"
                                                                fontSize={10}
                                                                tickFormatter={(v) => `$${formatNumber(v)}`}
                                                            />
                                                            <Tooltip content={<ChartTooltip />} />
                                                            <Area
                                                                type="monotone"
                                                                dataKey="floor_price_usd"
                                                                name="Floor Price"
                                                                stroke="#4ecdc4"
                                                                fill="url(#floorGradient)"
                                                                strokeWidth={2}
                                                            />
                                                        </AreaChart>
                                                    </ResponsiveContainer>
                                                </div>
                                            </div>
                                        )}

                                        {/* Marketplace Comparison */}
                                        {selectedCollection.marketplace_prices.length > 0 && (
                                            <div className="glass-card p-4">
                                                <h3 className="text-sm font-semibold text-white mb-3">Marketplace Comparison</h3>
                                                <div className="overflow-x-auto">
                                                    <table className="w-full text-sm">
                                                        <thead>
                                                            <tr className="text-white/40 text-xs border-b border-white/10">
                                                                <th className="text-left py-2 px-2">Marketplace</th>
                                                                <th className="text-right py-2 px-2">Floor (USD)</th>
                                                                <th className="text-right py-2 px-2">Floor (Native)</th>
                                                                <th className="text-right py-2 px-2">24h Volume</th>
                                                                <th className="text-center py-2 px-2">Link</th>
                                                            </tr>
                                                        </thead>
                                                        <tbody>
                                                            {selectedCollection.marketplace_prices.map((mp, i) => (
                                                                <tr key={i} className="border-b border-white/5 hover:bg-white/5 transition-colors">
                                                                    <td className="py-2 px-2 text-white font-medium capitalize">
                                                                        {mp.marketplace.replace(/_/g, " ")}
                                                                    </td>
                                                                    <td className="py-2 px-2 text-right text-white">
                                                                        ${formatPrice(mp.floor_price_usd)}
                                                                    </td>
                                                                    <td className="py-2 px-2 text-right text-white/60">
                                                                        {mp.floor_price_native?.toFixed(4)} {mp.native_currency?.toUpperCase()}
                                                                    </td>
                                                                    <td className="py-2 px-2 text-right text-white/60">
                                                                        ${formatNumber(mp.volume_24h_usd)}
                                                                    </td>
                                                                    <td className="py-2 px-2 text-center">
                                                                        {mp.marketplace_url && (
                                                                            <a
                                                                                href={mp.marketplace_url}
                                                                                target="_blank"
                                                                                rel="noopener noreferrer"
                                                                                className="text-[#4ecdc4] hover:text-white transition-colors"
                                                                            >
                                                                                <ExternalLink className="w-3 h-3 inline" />
                                                                            </a>
                                                                        )}
                                                                    </td>
                                                                </tr>
                                                            ))}
                                                        </tbody>
                                                    </table>
                                                </div>
                                            </div>
                                        )}
                                    </div>
                                )}
                            </div>
                        </div>
                    </motion.div>
                )}

                {/* Collections Table */}
                {!loading && collections.length > 0 && (
                    <motion.div
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.4, delay: 0.2 }}
                        className="glass-card p-4"
                    >
                        <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
                            <ImageIcon className="w-4 h-4 text-[#4ecdc4]" />
                            Top NFT Collections ({displayedCollections.length})
                        </h3>
                        <div className="overflow-x-auto">
                            <table className="w-full text-sm">
                                <thead>
                                    <tr className="text-white/40 text-xs border-b border-white/10">
                                        <th className="text-left py-2 px-2">#</th>
                                        <th className="text-left py-2 px-2">Collection</th>
                                        <SortHeader label="Floor" field="floor" />
                                        <th className="text-right py-2 px-2">24h %</th>
                                        <SortHeader label="Market Cap" field="market_cap" />
                                        <SortHeader label="24h Volume" field="volume" />
                                        <th className="text-right py-2 px-2">Owners</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {displayedCollections.map((collection, i) => (
                                        <tr
                                            key={collection.id}
                                            onClick={() => fetchCollectionDetail(collection.id)}
                                            className="border-b border-white/5 hover:bg-white/5 transition-colors cursor-pointer"
                                        >
                                            <td className="py-3 px-2 text-white/60">{i + 1}</td>
                                            <td className="py-3 px-2">
                                                <div className="flex items-center gap-3">
                                                    {collection.image_url ? (
                                                        <img
                                                            src={collection.image_url}
                                                            alt={collection.name}
                                                            className="w-8 h-8 rounded-lg object-cover"
                                                        />
                                                    ) : (
                                                        <div className="w-8 h-8 rounded-lg bg-white/10 flex items-center justify-center">
                                                            <ImageIcon className="w-4 h-4 text-white/40" />
                                                        </div>
                                                    )}
                                                    <div>
                                                        <div className="text-white font-medium">{collection.name}</div>
                                                        <div className="text-xs text-white/40">
                                                            {collection.asset_platform || "Ethereum"}
                                                        </div>
                                                    </div>
                                                </div>
                                            </td>
                                            <td className="py-3 px-2 text-right text-white">
                                                ${formatPrice(collection.floor_price_usd)}
                                            </td>
                                            <td className={`py-3 px-2 text-right font-medium ${(collection.change_24h || 0) >= 0 ? "text-[#22c55e]" : "text-[#ef4444]"}`}>
                                                {collection.change_24h !== null ? (
                                                    <div className="flex items-center justify-end gap-1">
                                                        {collection.change_24h >= 0 ? (
                                                            <TrendingUp className="w-3 h-3" />
                                                        ) : (
                                                            <TrendingDown className="w-3 h-3" />
                                                        )}
                                                        {Math.abs(collection.change_24h).toFixed(1)}%
                                                    </div>
                                                ) : "-"}
                                            </td>
                                            <td className="py-3 px-2 text-right text-white">
                                                ${formatNumber(collection.market_cap_usd)}
                                            </td>
                                            <td className="py-3 px-2 text-right text-white/60">
                                                ${formatNumber(collection.volume_24h_usd)}
                                            </td>
                                            <td className="py-3 px-2 text-right text-white/60">
                                                {formatNumber(collection.owners_count)}
                                            </td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>
                    </motion.div>
                )}
                </div>
            </div>
        </AuthGate>
    );
}
