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
                // Heatmap (background layer) - smooth interpolated clouds
                {
                    type: 'heatmap',
                    z: data.heatmap,
                    x: xIndices,
                    y: data.price_levels,
                    colorscale: colorscale,
                    showscale: true,
                    zsmooth: 'best',  // Smooth interpolation for cloud-like appearance
                    opacity: 1.0,
                    colorbar: {
                        title: { text: '' },
                        thickness: 15,
                        len: 0.7,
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
                height: 550,
                paper_bgcolor: 'rgb(8, 8, 15)',
                plot_bgcolor: 'rgb(8, 8, 15)',
                margin: { l: 10, r: 85, t: 10, b: 45 },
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

            Plotly.newPlot(container, traces, layout, { displayModeBar: false });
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
                            <p className="text-[10px] text-slate-500">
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

            {/* Chart + Metrics - Wrapped in ChartGate */}
            {data && (
                <ChartGate accessLevel="free" chartName="Liquidation Heatmap">
                    <motion.div
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.3, delay: 0.1 }}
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
                        <div className="glass-card p-4 relative overflow-hidden" style={{ backgroundColor: 'rgb(8, 8, 15)' }}>
                            <div ref={plotContainerRef} style={{ width: '100%', height: 550 }} />
                        </div>
                    </motion.div>
                </ChartGate>
            )}
        </div>
    );
}
