"use client";

import { useEffect, useState, useRef } from "react";
import { motion } from "framer-motion";
import { Flame, RefreshCw, Search, ChevronDown, X } from "lucide-react";
import ChartGate from "@/components/ChartGate";
import { API_BASE_URL } from "@/config/api";

interface LiquidationZone {
    price: number;
    intensity: number;
}

interface OHLCPoint {
    date: string;
    open: number;
    high: number;
    low: number;
    close: number;
}

interface LiquidationData {
    symbol: string;
    current_price: number;
    long_zone: LiquidationZone | null;
    short_zone: LiquidationZone | null;
    heatmap: number[][];
    price_levels: number[];
    timestamps: string[];
    ohlc_data: OHLCPoint[];
    interval: string;
    n_bars: number;
    last_updated: string;
}

interface TokensResponse {
    tokens: string[];
    popular: string[];
    count: number;
}

const TIMEFRAMES = [
    { key: "7d", label: "1W" },
    { key: "14d", label: "2W" },
    { key: "1m", label: "1M" },
    { key: "3m", label: "3M" },
    { key: "6m", label: "6M" },
    { key: "1y", label: "1Y" },
];

export default function LiquidationChart() {
    const [data, setData] = useState<LiquidationData | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);
    const [symbol, setSymbol] = useState("BTC");
    const [timeframe, setTimeframe] = useState("7d");
    const plotContainerRef = useRef<HTMLDivElement>(null);

    // Token dropdown state
    const [tokens, setTokens] = useState<string[]>([]);
    const [popularTokens, setPopularTokens] = useState<string[]>(["BTC", "ETH", "SOL", "XRP"]);
    const [searchQuery, setSearchQuery] = useState("");
    const [isDropdownOpen, setIsDropdownOpen] = useState(false);
    const dropdownRef = useRef<HTMLDivElement>(null);

    // Fetch available tokens on mount
    useEffect(() => {
        const fetchTokens = async () => {
            try {
                const res = await fetch(`${API_BASE_URL}/api/liquidation/tokens`);
                if (res.ok) {
                    const data: TokensResponse = await res.json();
                    setTokens(data.tokens);
                    setPopularTokens(data.popular);
                }
            } catch (err) {
                console.error("Failed to fetch tokens:", err);
            }
        };
        fetchTokens();
    }, []);

    // Close dropdown when clicking outside
    useEffect(() => {
        const handleClickOutside = (event: MouseEvent) => {
            if (dropdownRef.current && !dropdownRef.current.contains(event.target as Node)) {
                setIsDropdownOpen(false);
            }
        };
        document.addEventListener("mousedown", handleClickOutside);
        return () => document.removeEventListener("mousedown", handleClickOutside);
    }, []);

    // Filter tokens based on search
    const filteredTokens = searchQuery
        ? tokens.filter(t => t.toLowerCase().includes(searchQuery.toLowerCase()))
        : tokens;

    const handleSelectToken = (token: string) => {
        setSymbol(token);
        setIsDropdownOpen(false);
        setSearchQuery("");
    };

    const fetchData = async () => {
        setLoading(true);
        try {
            const res = await fetch(`${API_BASE_URL}/api/liquidation/data?symbol=${symbol}&timeframe=${timeframe}`);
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
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [symbol, timeframe]);

    // Render Plotly chart when data changes
    useEffect(() => {
        if (!data || !plotContainerRef.current) return;

        // eslint-disable-next-line @typescript-eslint/no-explicit-any
        let Plotly: any;

        // Dynamically import Plotly
        import('plotly.js-dist-min' as any).then((module) => {
            Plotly = module;
            const container = plotContainerRef.current;
            if (!container) return;

            // Ice theme colorscale (matches IV heatmap)
            const colorscale = [
                [0.00, 'rgb(2, 5, 15)'],       // Deep dark blue
                [0.10, 'rgb(5, 15, 40)'],      // Dark blue
                [0.20, 'rgb(10, 30, 70)'],     // Navy
                [0.30, 'rgb(20, 50, 100)'],    // Blue
                [0.40, 'rgb(30, 80, 140)'],    // Medium blue
                [0.50, 'rgb(40, 110, 180)'],   // Bright blue
                [0.60, 'rgb(50, 150, 210)'],   // Cyan-blue
                [0.70, 'rgb(70, 190, 230)'],   // Cyan
                [0.80, 'rgb(120, 220, 240)'],  // Light cyan
                [0.90, 'rgb(200, 240, 250)'],  // Very light cyan
                [1.00, 'rgb(255, 255, 255)'],  // White (hottest)
            ];

            // Determine tick format based on price magnitude
            const getTickFormat = (price: number): string => {
                if (price >= 1000) return '$,.0f';
                if (price >= 10) return '$,.1f';
                if (price >= 1) return '$,.2f';
                if (price >= 0.01) return '$,.4f';
                return '$,.6f';
            };
            const tickFormat = getTickFormat(data.current_price);

            // Get decimal places for hover template
            const getHoverDecimals = (price: number): number => {
                if (price >= 1000) return 0;
                if (price >= 10) return 1;
                if (price >= 1) return 2;
                if (price >= 0.01) return 4;
                return 6;
            };
            const hoverDecimals = getHoverDecimals(data.current_price);

            // Create x indices for proper alignment
            const xIndices = Array.from({ length: data.ohlc_data.length }, (_, i) => i);

            // Create tick labels
            const nTicks = Math.min(10, data.ohlc_data.length);
            const tickStep = Math.max(1, Math.floor(data.ohlc_data.length / nTicks));
            const tickvals = xIndices.filter((_, i) => i % tickStep === 0);
            const ticktext = tickvals.map(i => data.ohlc_data[i]?.date?.slice(5, 10) || '');

            const traces = [
                // Heatmap (background layer) - crisp discrete cells like CoinGlass
                {
                    type: 'heatmap',
                    z: data.heatmap,
                    x: xIndices,
                    y: data.price_levels,
                    colorscale: colorscale,
                    showscale: true,
                    zsmooth: false,  // Discrete cells - high resolution makes it look smooth
                    opacity: 1.0,
                    colorbar: {
                        title: { text: '' },
                        thickness: 15,
                        len: 0.5,
                        y: 0.5,
                        tickfont: { color: '#94a3b8', size: 10 },
                        borderwidth: 0,
                        tickvals: [0, 50, 100],
                        ticktext: ['Low', 'Med', 'High'],
                        outlinewidth: 0,
                    },
                    hovertemplate: `<b>$%{y:,.${hoverDecimals}f}</b><br>Intensity: %{z:.1f}<extra></extra>`,
                },
                // Candlesticks (foreground layer)
                {
                    type: 'candlestick',
                    x: xIndices,
                    open: data.ohlc_data.map(d => d.open),
                    high: data.ohlc_data.map(d => d.high),
                    low: data.ohlc_data.map(d => d.low),
                    close: data.ohlc_data.map(d => d.close),
                    increasing: {
                        line: { color: '#10b981', width: 1 },
                        fillcolor: 'rgba(16, 185, 129, 0.6)'
                    },
                    decreasing: {
                        line: { color: '#ef4444', width: 1 },
                        fillcolor: 'rgba(239, 68, 68, 0.6)'
                    },
                    name: 'Price',
                    showlegend: false,
                    whiskerwidth: 0.5,
                },
            ];

            const layout = {
                autosize: true,
                paper_bgcolor: 'rgb(8, 8, 15)',
                plot_bgcolor: 'rgb(8, 8, 15)',
                margin: { l: 10, r: 85, t: 15, b: 40 },
                showlegend: false,
                xaxis: {
                    showgrid: false,
                    showline: false,
                    tickfont: { color: '#64748b', size: 10 },
                    tickvals: tickvals,
                    ticktext: ticktext,
                    rangeslider: { visible: false },
                },
                yaxis: {
                    showgrid: false,
                    showline: false,
                    tickfont: { color: '#e2e8f0', size: 10 },
                    tickformat: tickFormat,
                    side: 'right',
                },
                hovermode: 'x unified',
                annotations: [
                    {
                        text: 'AlphaNatt',
                        xref: 'paper',
                        yref: 'paper',
                        x: 0.5,
                        y: 0.5,
                        showarrow: false,
                        font: { size: 90, color: 'rgba(255, 255, 255, 0.06)' },
                    },
                ],
            };

            Plotly.newPlot(container, traces, layout, { displayModeBar: false, responsive: true });
        });

        return () => {
            if (plotContainerRef.current && Plotly) {
                Plotly.purge(plotContainerRef.current);
            }
        };
    }, [data]);

    return (
        <div className="p-4 lg:p-6">
            {/* Header */}
            <motion.div
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.3 }}
                className="mb-2"
            >
                <div className="flex items-center justify-end gap-3">
                    <div className="live-indicator text-xs px-3 py-1.5">
                        <div className="live-dot w-2 h-2" />
                        <span>Live</span>
                    </div>
                    <button
                        onClick={fetchData}
                        disabled={loading}
                        className="p-2 rounded-lg bg-white/5 border border-white/10 hover:bg-white/10 transition-all"
                    >
                        <RefreshCw className={`w-4 h-4 text-slate-400 ${loading ? "animate-spin" : ""}`} />
                    </button>
                </div>
            </motion.div>

            {/* Controls */}
            <motion.div
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.3, delay: 0.05 }}
                className="flex flex-wrap items-center gap-3 mb-4"
            >
                {/* Token Dropdown */}
                <div className="relative" ref={dropdownRef}>
                    <button
                        onClick={() => setIsDropdownOpen(!isDropdownOpen)}
                        className="flex items-center gap-2 px-3 py-1.5 text-sm font-medium rounded-lg bg-red-500/20 text-red-400 border border-red-500/30 hover:bg-red-500/30 transition-all min-w-[100px]"
                    >
                        <span>{symbol}</span>
                        <ChevronDown className={`w-4 h-4 transition-transform ${isDropdownOpen ? "rotate-180" : ""}`} />
                    </button>

                    {isDropdownOpen && (
                        <div className="absolute z-50 mt-1 w-64 bg-slate-900/95 border border-white/20 rounded-xl shadow-2xl backdrop-blur-sm overflow-hidden">
                            {/* Search Input */}
                            <div className="p-2 border-b border-white/10">
                                <div className="relative">
                                    <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-500" />
                                    <input
                                        type="text"
                                        placeholder="Search tokens..."
                                        value={searchQuery}
                                        onChange={(e) => setSearchQuery(e.target.value)}
                                        className="w-full pl-8 pr-8 py-2 text-sm bg-white/5 border border-white/10 rounded-lg text-white placeholder-slate-500 focus:outline-none focus:border-red-500/50"
                                        autoFocus
                                    />
                                    {searchQuery && (
                                        <button
                                            onClick={() => setSearchQuery("")}
                                            className="absolute right-2.5 top-1/2 -translate-y-1/2 text-slate-500 hover:text-white"
                                        >
                                            <X className="w-4 h-4" />
                                        </button>
                                    )}
                                </div>
                            </div>

                            {/* Popular Tokens */}
                            {!searchQuery && (
                                <div className="p-2 border-b border-white/10">
                                    <div className="text-[10px] uppercase tracking-wider text-slate-500 mb-1.5 px-1">Popular</div>
                                    <div className="flex flex-wrap gap-1">
                                        {popularTokens.map((t) => (
                                            <button
                                                key={t}
                                                onClick={() => handleSelectToken(t)}
                                                className={`px-2 py-1 text-xs rounded transition-all ${symbol === t
                                                    ? "bg-red-500/30 text-red-400"
                                                    : "bg-white/5 text-slate-300 hover:bg-white/10"
                                                }`}
                                            >
                                                {t}
                                            </button>
                                        ))}
                                    </div>
                                </div>
                            )}

                            {/* All Tokens List */}
                            <div className="max-h-[200px] overflow-y-auto">
                                <div className="text-[10px] uppercase tracking-wider text-slate-500 px-3 py-1.5 sticky top-0 bg-slate-900/95">
                                    {searchQuery ? `Results (${filteredTokens.length})` : `All Tokens (${tokens.length})`}
                                </div>
                                <div className="grid grid-cols-4 gap-0.5 p-1">
                                    {filteredTokens.map((t) => (
                                        <button
                                            key={t}
                                            onClick={() => handleSelectToken(t)}
                                            className={`px-2 py-1.5 text-xs text-center rounded transition-all ${symbol === t
                                                ? "bg-red-500/30 text-red-400"
                                                : "text-slate-300 hover:bg-white/10"
                                            }`}
                                        >
                                            {t}
                                        </button>
                                    ))}
                                </div>
                                {filteredTokens.length === 0 && (
                                    <div className="p-3 text-center text-sm text-slate-500">
                                        No tokens found
                                    </div>
                                )}
                            </div>
                        </div>
                    )}
                </div>

                <div className="w-px h-6 bg-white/10" />

                {/* Timeframe Buttons */}
                <div className="flex gap-1 flex-wrap">
                    {TIMEFRAMES.map((tf) => (
                        <button
                            key={tf.key}
                            onClick={() => setTimeframe(tf.key)}
                            className={`px-3 py-1.5 text-xs font-medium rounded-lg transition-all ${timeframe === tf.key
                                ? "bg-slate-700 text-white border border-slate-500"
                                : "bg-white/5 text-slate-400 border border-white/10 hover:bg-white/10"
                                }`}
                        >
                            {tf.label}
                        </button>
                    ))}
                </div>
            </motion.div>

            {/* Loading/Error */}
            {loading && !data && (
                <div className="glass-card p-12 text-center">
                    <div className="animate-pulse text-2xl mb-2">🔥</div>
                    <p className="text-slate-400 text-sm">Loading Liquidation data...</p>
                </div>
            )}

            {error && (
                <div className="glass-card p-4 border-red-500/30 mb-4 text-sm">
                    <p className="text-red-400">Error: {error}</p>
                </div>
            )}

            {/* Chart - Full Height */}
            {data && (
                <ChartGate accessLevel="free" chartName="Liquidation Heatmap">
                    <motion.div
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.3, delay: 0.1 }}
                        className="rounded-xl overflow-hidden border border-white/10 relative"
                        style={{ backgroundColor: 'rgb(8, 8, 15)', height: 'calc(100vh - 280px)', minHeight: '450px' }}
                    >
                        <div ref={plotContainerRef} style={{ width: '100%', height: '100%' }} />
                    </motion.div>
                </ChartGate>
            )}

            {/* Description Section */}
            {data && (
                <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.3, delay: 0.2 }}
                    className="mt-4 p-4 rounded-xl border border-white/10 bg-black/30"
                >
                    <h3 className="text-sm font-semibold text-white mb-2">Liquidation Heatmap Explained</h3>
                    <p className="text-xs text-slate-400 mb-3">
                        This heatmap visualizes estimated liquidation levels for leveraged positions. Brighter areas (cyan/white) indicate
                        higher concentrations of potential liquidations, while darker areas (deep blue/navy) show lower density.
                    </p>

                    <h4 className="text-xs font-semibold text-white/80 mb-1">How It Works:</h4>
                    <ul className="text-[11px] text-slate-400 space-y-1 mb-3">
                        <li><span className="text-white/70">Long Liquidations:</span> Triggered when price drops below entry - shown below current price</li>
                        <li><span className="text-white/70">Short Liquidations:</span> Triggered when price rises above entry - shown above current price</li>
                        <li><span className="text-white/70">Leverage Levels:</span> 2x, 3x, 5x, 10x, 25x, 50x, 100x positions modeled</li>
                    </ul>

                    <h4 className="text-xs font-semibold text-white/80 mb-1">Color Scale (Ice Blue Theme):</h4>
                    <ul className="text-[11px] space-y-1 mb-3">
                        <li><span className="text-[#05193d]" style={{textShadow: '0 0 3px #0a1e44'}}>Dark Blue:</span> <span className="text-slate-400">Low liquidation density</span></li>
                        <li><span className="text-blue-400">Blue:</span> <span className="text-slate-400">Moderate liquidation density</span></li>
                        <li><span className="text-cyan-400">Cyan:</span> <span className="text-slate-400">High liquidation density</span></li>
                        <li><span className="text-white">White:</span> <span className="text-slate-400">Extreme liquidation density - key levels</span></li>
                    </ul>

                    <h4 className="text-xs font-semibold text-white/80 mb-1">Current View:</h4>
                    <ul className="text-[11px] text-slate-400 space-y-0.5">
                        <li>Symbol: {data.symbol}</li>
                        <li>Timeframe: {data.interval}</li>
                        <li>Data Points: {data.n_bars} bars</li>
                        <li>Current Price: ${data.current_price.toLocaleString()}</li>
                    </ul>
                </motion.div>
            )}
        </div>
    );
}
