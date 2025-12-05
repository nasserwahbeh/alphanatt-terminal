"use client";

import { useEffect, useState, useRef } from "react";
import { motion } from "framer-motion";
import { Flame, ArrowLeft, RefreshCw } from "lucide-react";
import Link from "next/link";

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
    { key: "1d", label: "1D" },
    { key: "2d", label: "2D" },
    { key: "3d", label: "3D" },
    { key: "7d", label: "1W" },
    { key: "1m", label: "1M" },
    { key: "3m", label: "3M" },
    { key: "6m", label: "6M" },
    { key: "1y", label: "1Y" },
    { key: "2y", label: "2Y" },
];

export default function LiquidationPage() {
    const [data, setData] = useState<LiquidationData | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);
    const [symbol, setSymbol] = useState("BTC");
    const [timeframe, setTimeframe] = useState("7d");
    const plotContainerRef = useRef<HTMLDivElement>(null);

    const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

    const fetchData = async () => {
        setLoading(true);
        try {
            const res = await fetch(`${API_URL}/api/liquidation/data?symbol=${symbol}&timeframe=${timeframe}`);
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

            // CoinGlass-style colorscale
            const colorscale = [
                [0.00, 'rgb(2, 5, 15)'],
                [0.10, 'rgb(5, 15, 40)'],
                [0.20, 'rgb(10, 30, 70)'],
                [0.30, 'rgb(20, 50, 100)'],
                [0.40, 'rgb(30, 80, 140)'],
                [0.50, 'rgb(40, 110, 180)'],
                [0.60, 'rgb(50, 150, 210)'],
                [0.70, 'rgb(70, 190, 230)'],
                [0.80, 'rgb(120, 220, 240)'],
                [0.90, 'rgb(200, 240, 250)'],
                [1.00, 'rgb(255, 255, 255)'],
            ];

            // Create x indices for proper alignment
            const xIndices = Array.from({ length: data.ohlc_data.length }, (_, i) => i);

            // Create tick labels
            const nTicks = Math.min(10, data.ohlc_data.length);
            const tickStep = Math.max(1, Math.floor(data.ohlc_data.length / nTicks));
            const tickvals = xIndices.filter((_, i) => i % tickStep === 0);
            const ticktext = tickvals.map(i => data.ohlc_data[i]?.date?.slice(5, 10) || '');

            const traces = [
                // Heatmap
                {
                    type: 'heatmap',
                    z: data.heatmap,
                    x: xIndices,
                    y: data.price_levels,
                    colorscale: colorscale,
                    showscale: true,
                    zsmooth: false,
                    colorbar: {
                        title: { text: '' },
                        thickness: 15,
                        len: 0.8,
                        y: 0.5,
                        tickfont: { color: '#64748b', size: 9 },
                        borderwidth: 0,
                        tickvals: [0, 0.5, 1],
                        ticktext: ['Low', 'Med', 'High'],
                    },
                    hovertemplate: '<b>$%{y:,.0f}</b><br>Intensity: %{z:.2f}<extra></extra>',
                },
                // Candlesticks
                {
                    type: 'candlestick',
                    x: xIndices,
                    open: data.ohlc_data.map(d => d.open),
                    high: data.ohlc_data.map(d => d.high),
                    low: data.ohlc_data.map(d => d.low),
                    close: data.ohlc_data.map(d => d.close),
                    increasing: { line: { color: '#22d3ee', width: 1 } },
                    decreasing: { line: { color: '#ec4899', width: 1 } },
                    name: 'Price',
                    showlegend: false,
                },
            ];

            const layout = {
                height: 550,
                paper_bgcolor: 'rgb(13, 8, 35)',
                plot_bgcolor: 'rgb(13, 8, 35)',
                margin: { l: 10, r: 80, t: 10, b: 40 },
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
                    tickfont: { color: '#94a3b8', size: 10 },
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
                        font: { size: 90, color: 'rgba(255, 255, 255, 0.06)' },
                    },
                ],
            };

            Plotly.newPlot(container, traces, layout, { displayModeBar: false });
        });

        return () => {
            if (plotContainerRef.current && Plotly) {
                Plotly.purge(plotContainerRef.current);
            }
        };
    }, [data]);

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
                            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-red-500/20 to-orange-500/20 border border-red-500/30 flex items-center justify-center">
                                <Flame className="w-5 h-5 text-red-400" />
                            </div>
                            <div>
                                <h1 className="text-2xl font-bold">
                                    <span className="text-red-400">Liquidation</span>{" "}
                                    <span className="text-white">Heatmap</span>
                                </h1>
                                <p className="text-xs text-slate-500">
                                    Price levels where leveraged positions are likely to be liquidated
                                </p>
                            </div>
                        </div>
                        <div className="flex items-center gap-3">
                            <div className="live-indicator text-xs px-3 py-1.5">
                                <div className="live-dot w-2 h-2" />
                                <span>Live Data</span>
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

                {/* Description */}
                <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.4, delay: 0.05 }}
                    className="glass-card p-3 mb-4 text-xs text-slate-400 leading-relaxed"
                >
                    A powerful tool that displays the specific price levels where large volumes of leveraged trading positions are likely to be forced closed, or &quot;liquidated&quot;. These{" "}
                    <span className="text-cyan-400">zones of concentrated liquidity</span> often act as &quot;magnetic&quot; areas that attract the price.
                </motion.div>

                {/* Controls */}
                <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.4, delay: 0.08 }}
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
                    <div className="flex gap-1">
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

                {/* Main Content */}
                {data && (
                    <motion.div
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.4, delay: 0.1 }}
                        className="space-y-3"
                    >
                        {/* Metrics Row */}
                        <div className="grid grid-cols-3 gap-3">
                            <div className="glass-card p-4 border-l-2 border-l-rose-500">
                                <div className="text-[10px] uppercase tracking-wider text-slate-500 mb-1">
                                    🔻 Long Liquidation Zone
                                </div>
                                <div className="text-xl font-bold text-rose-400">
                                    ${data.long_zone?.price.toLocaleString() || "—"}
                                </div>
                                {data.long_zone && (
                                    <div className="text-[10px] text-rose-400/70 mt-0.5">
                                        -{(((data.current_price - data.long_zone.price) / data.current_price) * 100).toFixed(1)}% below
                                    </div>
                                )}
                            </div>

                            <div className="glass-card p-4 text-center border-cyan-500/30" style={{ boxShadow: "0 0 20px rgba(34,211,238,0.1)" }}>
                                <div className="text-[10px] uppercase tracking-wider text-slate-500 mb-1">
                                    {data.symbol} Price
                                </div>
                                <div className="text-2xl font-bold text-cyan-400">
                                    ${data.current_price.toLocaleString()}
                                </div>
                                <div className="text-[10px] text-slate-500 mt-0.5">
                                    {data.n_bars} bars @ {data.interval}
                                </div>
                            </div>

                            <div className="glass-card p-4 border-r-2 border-r-cyan-500">
                                <div className="text-[10px] uppercase tracking-wider text-slate-500 mb-1 text-right">
                                    🔺 Short Liquidation Zone
                                </div>
                                <div className="text-xl font-bold text-cyan-400 text-right">
                                    ${data.short_zone?.price.toLocaleString() || "—"}
                                </div>
                                {data.short_zone && (
                                    <div className="text-[10px] text-cyan-400/70 mt-0.5 text-right">
                                        +{(((data.short_zone.price - data.current_price) / data.current_price) * 100).toFixed(1)}% above
                                    </div>
                                )}
                            </div>
                        </div>

                        {/* Plotly Chart */}
                        <div className="glass-card p-4 relative overflow-hidden">
                            <div ref={plotContainerRef} style={{ width: '100%', height: 550 }} />
                        </div>
                    </motion.div>
                )}
            </div>
        </div>
    );
}
