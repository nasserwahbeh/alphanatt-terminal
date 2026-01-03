"use client";

import { useEffect, useState } from "react";
import { API_BASE_URL } from "@/config/api";
import { motion } from "framer-motion";
import { Users, RefreshCw, TrendingUp, TrendingDown } from "lucide-react";

interface CoinBreadthInfo {
    symbol: string;
    name: string;
    current_price: number;
    price_change_7d: number | null;
    price_change_30d: number | null;
    price_change_200d: number | null;
    above_30d: boolean;
    above_200d: boolean;
}

interface BreadthData {
    current_breadth_50: number;
    current_breadth_200: number;
    current_btc_price: number;
    coins_tracked: number;
    coins_above_30d: number;
    coins_above_200d: number;
    coin_details: CoinBreadthInfo[];
    last_updated: string;
}

// Zone colors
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
            const res = await fetch(`${API_BASE_URL}/api/crypto-breadth/data`);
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

    // Breadth gauge component
    const BreadthGauge = ({ value, label, color }: { value: number; label: string; color: string }) => (
        <div className="flex-1 p-4 rounded-xl bg-black/30 border border-white/10">
            <div className="text-[10px] uppercase tracking-wider text-slate-500 mb-2">{label}</div>
            <div className="text-3xl font-bold mb-3" style={{ color }}>
                {(value * 100).toFixed(1)}%
            </div>
            {/* Progress bar */}
            <div className="h-3 bg-white/10 rounded-full overflow-hidden">
                <motion.div
                    initial={{ width: 0 }}
                    animate={{ width: `${value * 100}%` }}
                    transition={{ duration: 0.8, ease: "easeOut" }}
                    className="h-full rounded-full"
                    style={{
                        background: `linear-gradient(90deg, ${ZONE_COLORS.extremeOversold}, ${ZONE_COLORS.oversold}, ${ZONE_COLORS.neutral}, ${ZONE_COLORS.overbought}, ${ZONE_COLORS.extremeOverbought})`,
                        backgroundSize: "500% 100%",
                        backgroundPosition: `${value * 100}% 0`
                    }}
                />
            </div>
            <div className="flex justify-between mt-1 text-[9px] text-slate-500">
                <span>0%</span>
                <span>50%</span>
                <span>100%</span>
            </div>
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
                        <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-green-500/20 to-cyan-500/20 border border-green-500/30 flex items-center justify-center">
                            <Users className="w-4 h-4 text-green-400" />
                        </div>
                        <div>
                            <h1 className="text-lg font-bold">
                                <span className="text-green-400">Crypto</span>{" "}
                                <span className="text-white">Breadth</span>
                            </h1>
                            <p className="text-[9px] text-white/60">
                                % of Top 100 Altcoins with Positive Momentum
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

            {/* Loading */}
            {loading && !data && (
                <div className="glass-card p-8 text-center">
                    <RefreshCw className="w-8 h-8 text-cyan-400 animate-spin mx-auto mb-3" />
                    <p className="text-slate-400 text-sm">Loading Crypto Breadth data...</p>
                </div>
            )}

            {/* Error */}
            {error && (
                <div className="glass-card p-3 border-red-500/30 mb-4 text-sm">
                    <p className="text-red-400">Error: {error}</p>
                </div>
            )}

            {/* Main Content */}
            {data && (
                <>
                    {/* Breadth Gauges */}
                    <motion.div
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.3, delay: 0.1 }}
                        className="flex gap-4 mb-4"
                    >
                        <BreadthGauge
                            value={data.current_breadth_50}
                            label="Breadth 30D (Proxy for 50 MA)"
                            color="#22d3ee"
                        />
                        <BreadthGauge
                            value={data.current_breadth_200}
                            label="Breadth 200D"
                            color="#fb923c"
                        />
                    </motion.div>

                    {/* Stats Row */}
                    <motion.div
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.3, delay: 0.15 }}
                        className="grid grid-cols-4 gap-3 mb-4"
                    >
                        <div className="p-3 rounded-lg bg-black/30 border border-white/10">
                            <div className="text-[9px] text-slate-500 uppercase">Coins Tracked</div>
                            <div className="text-xl font-bold text-white">{data.coins_tracked}</div>
                        </div>
                        <div className="p-3 rounded-lg bg-black/30 border border-white/10">
                            <div className="text-[9px] text-slate-500 uppercase">Above 30D</div>
                            <div className="text-xl font-bold text-cyan-400">{data.coins_above_30d}</div>
                        </div>
                        <div className="p-3 rounded-lg bg-black/30 border border-white/10">
                            <div className="text-[9px] text-slate-500 uppercase">Above 200D</div>
                            <div className="text-xl font-bold text-orange-400">{data.coins_above_200d}</div>
                        </div>
                        <div className="p-3 rounded-lg bg-black/30 border border-white/10">
                            <div className="text-[9px] text-slate-500 uppercase">BTC Price</div>
                            <div className="text-xl font-bold text-white">${data.current_btc_price.toLocaleString()}</div>
                        </div>
                    </motion.div>

                    {/* Zone Indicator */}
                    <motion.div
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.3, delay: 0.2 }}
                        className="mb-4 p-4 rounded-xl border border-white/10"
                        style={{
                            backgroundColor: `${getZoneColor(data.current_breadth_50)}15`,
                            borderColor: `${getZoneColor(data.current_breadth_50)}40`,
                        }}
                    >
                        <div className="flex items-center justify-between">
                            <div>
                                <div className="text-sm font-semibold" style={{ color: getZoneColor(data.current_breadth_50) }}>
                                    Market Condition: {getZoneName(data.current_breadth_50)}
                                </div>
                                <div className="text-xs text-slate-400 mt-1">
                                    {data.coins_above_30d} of {data.coins_tracked} altcoins showing positive 30-day momentum
                                </div>
                            </div>
                            <div
                                className="px-3 py-1.5 rounded-lg text-xs font-semibold"
                                style={{
                                    backgroundColor: `${getZoneColor(data.current_breadth_50)}30`,
                                    color: getZoneColor(data.current_breadth_50),
                                }}
                            >
                                {(data.current_breadth_50 * 100).toFixed(0)}% Bullish
                            </div>
                        </div>
                    </motion.div>

                    {/* Coin Table */}
                    <motion.div
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.3, delay: 0.25 }}
                        className="rounded-xl border border-white/10 overflow-hidden"
                    >
                        <div className="p-3 border-b border-white/10 bg-black/30">
                            <h3 className="text-sm font-semibold text-white">Top Altcoins Breakdown</h3>
                        </div>
                        <div className="max-h-[300px] overflow-y-auto">
                            <table className="w-full text-xs">
                                <thead className="bg-black/50 sticky top-0">
                                    <tr className="text-left text-slate-500">
                                        <th className="p-2">Coin</th>
                                        <th className="p-2 text-right">Price</th>
                                        <th className="p-2 text-right">7D</th>
                                        <th className="p-2 text-right">30D</th>
                                        <th className="p-2 text-right">200D</th>
                                        <th className="p-2 text-center">Status</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {data.coin_details.map((coin) => (
                                        <tr key={coin.symbol} className="border-t border-white/5 hover:bg-white/5">
                                            <td className="p-2">
                                                <span className="font-semibold text-white">{coin.symbol}</span>
                                                <span className="text-slate-500 ml-1 text-[10px]">{coin.name}</span>
                                            </td>
                                            <td className="p-2 text-right text-white">
                                                ${coin.current_price < 1 ? coin.current_price.toFixed(4) : coin.current_price.toLocaleString()}
                                            </td>
                                            <td className={`p-2 text-right ${(coin.price_change_7d || 0) >= 0 ? 'text-green-400' : 'text-red-400'}`}>
                                                {coin.price_change_7d?.toFixed(1) || '-'}%
                                            </td>
                                            <td className={`p-2 text-right ${(coin.price_change_30d || 0) >= 0 ? 'text-green-400' : 'text-red-400'}`}>
                                                {coin.price_change_30d?.toFixed(1) || '-'}%
                                            </td>
                                            <td className={`p-2 text-right ${(coin.price_change_200d || 0) >= 0 ? 'text-green-400' : 'text-red-400'}`}>
                                                {coin.price_change_200d?.toFixed(1) || '-'}%
                                            </td>
                                            <td className="p-2 text-center">
                                                <div className="flex items-center justify-center gap-1">
                                                    {coin.above_200d ? (
                                                        <TrendingUp className="w-3 h-3 text-green-400" />
                                                    ) : (
                                                        <TrendingDown className="w-3 h-3 text-red-400" />
                                                    )}
                                                </div>
                                            </td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>
                    </motion.div>

                    {/* Description */}
                    <motion.div
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.3, delay: 0.3 }}
                        className="mt-4 p-4 rounded-xl border border-white/10 bg-black/30"
                    >
                        <h3 className="text-sm font-semibold text-white mb-2">Crypto Breadth Explained</h3>
                        <p className="text-xs text-slate-400 mb-3">
                            Market Breadth measures the percentage of assets participating in a market move.
                            Crypto Breadth tracks the top 100 altcoins (excluding stablecoins and BTC) and measures
                            what percentage have positive price momentum.
                        </p>

                        <h4 className="text-xs font-semibold text-white/80 mb-1">Indicators:</h4>
                        <ul className="text-[11px] text-slate-400 space-y-1 mb-3">
                            <li><span className="text-cyan-400">Breadth 30D:</span> % of coins with positive 30-day price change (proxy for above 50-day MA)</li>
                            <li><span className="text-orange-400">Breadth 200D:</span> % of coins with positive 200-day price change (proxy for above 200-day MA)</li>
                        </ul>

                        <h4 className="text-xs font-semibold text-white/80 mb-1">Interpretation:</h4>
                        <ul className="text-[11px] space-y-1">
                            <li><span style={{ color: ZONE_COLORS.extremeOversold }}>Extreme Oversold (0-20%):</span> <span className="text-slate-400">Strong buying opportunity</span></li>
                            <li><span style={{ color: ZONE_COLORS.oversold }}>Oversold (20-40%):</span> <span className="text-slate-400">Potential buying opportunity</span></li>
                            <li><span style={{ color: ZONE_COLORS.neutral }}>Neutral (40-60%):</span> <span className="text-slate-400">Fair market conditions</span></li>
                            <li><span style={{ color: ZONE_COLORS.overbought }}>Overbought (60-80%):</span> <span className="text-slate-400">Caution advised</span></li>
                            <li><span style={{ color: ZONE_COLORS.extremeOverbought }}>Extreme Overbought (80-100%):</span> <span className="text-slate-400">High risk of correction</span></li>
                        </ul>
                    </motion.div>
                </>
            )}
        </div>
    );
}
