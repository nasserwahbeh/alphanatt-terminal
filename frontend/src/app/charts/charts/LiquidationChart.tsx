"use client";

import { useEffect, useState, useRef } from "react";
import { motion } from "framer-motion";
import { Flame, RefreshCw } from "lucide-react";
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

const SYMBOLS = ["BTC", "ETH", "SOL", "XRP"];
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

            // CoinGlass Model 2 colorscale: purple → cyan → green → yellow
            const colorscale = [
                [0.00, 'rgb(20, 5, 40)'],      // Deep purple (background)
                [0.08, 'rgb(35, 10, 70)'],     // Dark purple
                [0.16, 'rgb(50, 15, 100)'],    // Purple
                [0.24, 'rgb(45, 40, 130)'],    // Purple-blue
                [0.32, 'rgb(30, 70, 145)'],    // Blue
                [0.40, 'rgb(20, 110, 155)'],   // Cyan-blue
                [0.48, 'rgb(25, 150, 160)'],   // Cyan
                [0.56, 'rgb(40, 175, 145)'],   // Cyan-green
                [0.64, 'rgb(70, 195, 120)'],   // Green
                [0.72, 'rgb(120, 210, 90)'],   // Light green
                [0.80, 'rgb(180, 225, 60)'],   // Yellow-green
                [0.88, 'rgb(230, 240, 50)'],   // Yellow
                [0.94, 'rgb(255, 250, 80)'],   // Bright yellow
                [1.00, 'rgb(255, 255, 180)'],  // Yellow-white (hottest)
            ];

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
                    hovertemplate: '<b>$%{y:,.0f}</b><br>Intensity: %{z:.1f}<extra></extra>',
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
                    tickformat: '$,.0f',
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
                        font: { size: 90, color: 'rgba(255, 255, 255, 0.03)' },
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
                className="mb-4"
            >
                <div className="flex items-center justify-between">
                    <div className="flex items-center gap-3">
                        <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-red-500/20 to-orange-500/20 border border-red-500/30 flex items-center justify-center">
                            <Flame className="w-5 h-5 text-red-400" />
                        </div>
                        <div>
                            <h1 className="text-xl font-bold">
                                <span className="text-red-400">Liquidation</span>{" "}
                                <span className="text-white">Heatmap</span>
                            </h1>
                            <p className="text-[10px] text-white/60">
                                Price levels where leveraged positions are likely liquidated
                            </p>
                        </div>
                    </div>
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
                            <RefreshCw className={`w-4 h-4 text-slate-400 ${loading ? "animate-spin" : ""}`} />
                        </button>
                    </div>
                </div>
            </motion.div>

            {/* Controls */}
            <motion.div
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.3, delay: 0.05 }}
                className="flex flex-wrap gap-2 mb-4"
            >
                <div className="flex gap-1">
                    {SYMBOLS.map((s) => (
                        <button
                            key={s}
                            onClick={() => setSymbol(s)}
                            className={`px-3 py-1.5 text-xs font-medium rounded-lg transition-all ${symbol === s
                                ? "bg-red-500/20 text-red-400 border border-red-500/30"
                                : "bg-white/5 text-slate-400 border border-white/10 hover:bg-white/10"
                                }`}
                        >
                            {s}
                        </button>
                    ))}
                </div>
                <div className="w-px bg-white/10 mx-1" />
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
                        This heatmap visualizes estimated liquidation levels for leveraged positions. Brighter areas (yellow/green) indicate
                        higher concentrations of potential liquidations, while darker areas (purple/blue) show lower density.
                    </p>

                    <h4 className="text-xs font-semibold text-white/80 mb-1">How It Works:</h4>
                    <ul className="text-[11px] text-slate-400 space-y-1 mb-3">
                        <li><span className="text-white/70">Long Liquidations:</span> Triggered when price drops below entry - shown below current price</li>
                        <li><span className="text-white/70">Short Liquidations:</span> Triggered when price rises above entry - shown above current price</li>
                        <li><span className="text-white/70">Leverage Levels:</span> 2x, 3x, 5x, 10x, 25x, 50x, 100x positions modeled</li>
                    </ul>

                    <h4 className="text-xs font-semibold text-white/80 mb-1">Color Scale:</h4>
                    <ul className="text-[11px] space-y-1 mb-3">
                        <li><span className="text-purple-400">Purple:</span> <span className="text-slate-400">Low liquidation density</span></li>
                        <li><span className="text-cyan-400">Cyan/Teal:</span> <span className="text-slate-400">Moderate liquidation density</span></li>
                        <li><span className="text-green-400">Green:</span> <span className="text-slate-400">High liquidation density</span></li>
                        <li><span className="text-yellow-400">Yellow:</span> <span className="text-slate-400">Extreme liquidation density - key levels</span></li>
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
