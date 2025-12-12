"use client";

import { useEffect, useState, useRef } from "react";
import { motion } from "framer-motion";
import { Activity, ArrowLeft, RefreshCw } from "lucide-react";
import Link from "next/link";

interface PricePoint {
    date: string;
    close: number;
    high: number;
    low: number;
}

interface IVHeatmapData {
    heatmap: number[][];
    moneyness_levels: number[];
    timestamps: string[];
    price_data: PricePoint[];
    current_price: number;
    current_atm_iv: number | null;
    maturity: string;
    maturity_label: string;
    last_updated: string;
}

const MATURITIES = [
    { key: "1m", label: "1M" },
    { key: "3m", label: "3M" },
    { key: "6m", label: "6M" },
];

export default function IVHeatmapPage() {
    const [data, setData] = useState<IVHeatmapData | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);
    const [maturity, setMaturity] = useState("3m");
    const [gamma, setGamma] = useState(1.5); // Contrast boost factor
    const [chartKey, setChartKey] = useState(0);
    const plotContainerRef = useRef<HTMLDivElement>(null);

    const API_URL = typeof window !== 'undefined' && window.location.hostname === 'localhost'
        ? "http://localhost:8001"
        : "https://alphanatt-terminal-production.up.railway.app";

    const fetchData = async () => {
        setLoading(true);
        setData(null); // Clear old data first
        try {
            const res = await fetch(`${API_URL}/api/iv-heatmap/data?maturity=${maturity}`);
            if (!res.ok) throw new Error(`HTTP ${res.status}: ${res.statusText}`);
            const json = await res.json();
            setData(json);
            setChartKey(prev => prev + 1); // Force chart re-render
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
    }, [maturity]);

    // Render Plotly chart when data changes
    useEffect(() => {
        if (!data) return;

        // Small delay to ensure DOM is ready after key change
        const timeoutId = setTimeout(async () => {
            const container = plotContainerRef.current;
            if (!container) return;

            // eslint-disable-next-line @typescript-eslint/no-explicit-any
            const Plotly = await import('plotly.js-dist-min' as any);

            // Clear any existing chart first
            Plotly.purge(container);

            // Color scheme matching liquidation heatmap (deep blue to white)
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

            // Apply gamma transformation for contrast boost
            const gammaHeatmap = data.heatmap.map(row =>
                row.map(val => Math.pow(val, gamma))
            );

            // Create x indices for proper alignment
            const xIndices = Array.from({ length: data.timestamps.length }, (_, i) => i);

            // Create tick labels (show every ~30 days)
            const nTicks = Math.min(12, data.timestamps.length);
            const tickStep = Math.max(1, Math.floor(data.timestamps.length / nTicks));
            const tickvals = xIndices.filter((_, i) => i % tickStep === 0);
            const ticktext = tickvals.map(i => {
                const ts = data.timestamps[i];
                // Format as MM-DD
                return ts ? ts.slice(5, 10) : '';
            });

            // Map price data to heatmap x-axis indices using closest timestamp match
            const priceXIndices: number[] = [];
            const priceYValues: number[] = [];
            const priceTexts: string[] = [];

            // Find min/max price for Y2 axis range
            let priceMin = Infinity;
            let priceMax = -Infinity;

            // Create timestamp lookup for efficient matching
            const tsLookup = new Map(data.timestamps.map((ts, idx) => [ts, idx]));

            if (data.price_data && data.price_data.length > 0) {
                console.log(`Price data: ${data.price_data.length} points, Timestamps: ${data.timestamps.length}`);
                data.price_data.forEach((pricePoint) => {
                    priceMin = Math.min(priceMin, pricePoint.close);
                    priceMax = Math.max(priceMax, pricePoint.close);

                    // Try exact match first
                    let tsIndex = tsLookup.get(pricePoint.date);

                    // If no exact match, find closest timestamp
                    if (tsIndex === undefined) {
                        const priceDate = new Date(pricePoint.date).getTime();
                        let minDiff = Infinity;
                        data.timestamps.forEach((ts, idx) => {
                            const diff = Math.abs(new Date(ts).getTime() - priceDate);
                            if (diff < minDiff) {
                                minDiff = diff;
                                tsIndex = idx;
                            }
                        });
                    }

                    if (tsIndex !== undefined) {
                        priceXIndices.push(tsIndex);
                        priceYValues.push(pricePoint.close);
                        priceTexts.push(pricePoint.close.toLocaleString());
                    }
                });
                console.log(`Matched ${priceXIndices.length} price points to timestamps`);
            }

            // Default range if no price data
            if (priceMin === Infinity) priceMin = 15000;
            if (priceMax === -Infinity) priceMax = 100000;

            // eslint-disable-next-line @typescript-eslint/no-explicit-any
            const traces: any[] = [
                // Heatmap
                {
                    type: 'heatmap',
                    z: gammaHeatmap,
                    x: xIndices,
                    y: data.moneyness_levels,
                    colorscale: colorscale,
                    showscale: true,
                    zsmooth: 'best',
                    colorbar: {
                        title: { text: 'IV %', font: { color: '#94a3b8', size: 11 } },
                        thickness: 15,
                        len: 0.8,
                        y: 0.5,
                        x: 1.08,
                        tickfont: { color: '#64748b', size: 9 },
                        borderwidth: 0,
                        tickvals: [0, 0.25, 0.5, 0.75, 1],
                        ticktext: ['Low', '', 'Med', '', 'High'],
                    },
                    hovertemplate: '<b>Moneyness: %{y:.1f}%</b><br>IV: %{z:.1f}%<extra></extra>',
                },
            ];

            // Only add price overlay if we have price data
            if (priceXIndices.length > 0) {
                traces.push({
                    type: 'scatter',
                    mode: 'lines',
                    x: priceXIndices,
                    y: priceYValues,
                    line: {
                        color: 'rgba(255, 255, 255, 0.9)',
                        width: 2.5,
                    },
                    name: 'BTC Price',
                    yaxis: 'y2',
                    hovertemplate: '<b>BTC: $%{text}</b><extra></extra>',
                    text: priceTexts,
                });
            }

            const layout = {
                height: 550,
                paper_bgcolor: 'rgb(13, 8, 35)',
                plot_bgcolor: 'rgb(13, 8, 35)',
                margin: { l: 60, r: 100, t: 30, b: 50 },
                showlegend: false,
                xaxis: {
                    showgrid: false,
                    showline: false,
                    tickfont: { color: '#64748b', size: 10 },
                    tickvals: tickvals,
                    ticktext: ticktext,
                    title: { text: 'Date', font: { color: '#64748b', size: 11 } },
                },
                yaxis: {
                    showgrid: true,
                    gridcolor: 'rgba(100, 116, 139, 0.1)',
                    showline: false,
                    tickfont: { color: '#94a3b8', size: 10 },
                    ticksuffix: '%',
                    title: { text: 'Moneyness (%)', font: { color: '#94a3b8', size: 11 } },
                    zeroline: true,
                    zerolinecolor: 'rgba(255, 255, 255, 0.3)',
                    zerolinewidth: 1,
                },
                yaxis2: {
                    overlaying: 'y',
                    side: 'right',
                    showgrid: false,
                    showticklabels: true,
                    tickfont: { color: '#ffffff', size: 10 },
                    tickformat: '$,.0f',
                    title: { text: 'BTC Price', font: { color: '#ffffff', size: 11 } },
                    range: [priceMin * 0.9, priceMax * 1.1],
                },
                hovermode: 'closest',
                annotations: [
                    {
                        text: 'AlphaNatt',
                        xref: 'paper',
                        yref: 'paper',
                        x: 0.5,
                        y: 0.5,
                        showarrow: false,
                        font: { size: 90, color: 'rgba(255, 255, 255, 0.04)' },
                    },
                    // ATM line annotation
                    {
                        text: 'ATM',
                        xref: 'paper',
                        yref: 'y',
                        x: 0.02,
                        y: 0,
                        showarrow: false,
                        font: { size: 10, color: 'rgba(255, 255, 255, 0.5)' },
                    },
                ],
                shapes: [
                    // ATM horizontal line
                    {
                        type: 'line',
                        xref: 'paper',
                        yref: 'y',
                        x0: 0,
                        x1: 1,
                        y0: 0,
                        y1: 0,
                        line: {
                            color: 'rgba(255, 255, 255, 0.3)',
                            width: 1,
                            dash: 'dot',
                        },
                    },
                ],
            };

            Plotly.newPlot(container, traces, layout, { displayModeBar: false });
        }, 50); // Small delay to ensure DOM is ready

        return () => {
            clearTimeout(timeoutId);
            // Cleanup on unmount or data change
            const container = plotContainerRef.current;
            if (container) {
                import('plotly.js-dist-min' as any).then((Plotly) => {
                    Plotly.purge(container);
                });
            }
        };
    }, [data, chartKey, gamma]);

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
                                <Activity className="w-5 h-5 text-cyan-400" />
                            </div>
                            <div>
                                <h1 className="text-2xl font-bold">
                                    <span className="text-cyan-400">Implied Volatility</span>{" "}
                                    <span className="text-white">Heatmap</span>
                                </h1>
                                <p className="text-xs text-slate-500">
                                    BTC Options IV by Moneyness • Powered by Deribit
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
                    Visualizes the <span className="text-cyan-400">implied volatility surface</span> of BTC options across different moneyness levels.
                    Bright areas indicate <span className="text-cyan-400">high volatility regimes</span> where options are expensive,
                    while dark areas show <span className="text-cyan-400">low volatility</span> environments. The white line overlays BTC price history.
                </motion.div>

                {/* Controls */}
                <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.4, delay: 0.08 }}
                    className="flex flex-wrap gap-2 mb-4"
                >
                    <div className="flex gap-1">
                        <span className="text-xs text-slate-500 flex items-center px-2">Maturity:</span>
                        {MATURITIES.map((m) => (
                            <button
                                key={m.key}
                                onClick={() => setMaturity(m.key)}
                                className={`px-3 py-1.5 text-xs font-medium rounded-lg transition-all ${maturity === m.key
                                    ? "bg-cyan-500/20 text-cyan-400 border border-cyan-500/30"
                                    : "bg-white/5 text-slate-400 border border-white/10 hover:bg-white/10"
                                    }`}
                            >
                                {m.label}
                            </button>
                        ))}
                    </div>

                    {/* Gamma Contrast Slider */}
                    <div className="flex items-center gap-3 ml-6 px-3 py-1.5 bg-white/5 border border-white/10 rounded-lg">
                        <span className="text-xs text-slate-500">Contrast:</span>
                        <input
                            type="range"
                            min="0.5"
                            max="3"
                            step="0.1"
                            value={gamma}
                            onChange={(e) => setGamma(parseFloat(e.target.value))}
                            className="w-24 h-1 bg-slate-700 rounded-lg appearance-none cursor-pointer accent-cyan-500"
                        />
                        <span className="text-xs text-cyan-400 w-8">{gamma.toFixed(1)}</span>
                    </div>
                </motion.div>

                {/* Loading/Error */}
                {loading && !data && (
                    <div className="glass-card p-12 text-center">
                        <div className="animate-pulse text-2xl mb-2">📊</div>
                        <p className="text-slate-400 text-sm">Loading IV Heatmap data from Deribit...</p>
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
                        <div className="grid grid-cols-4 gap-3">
                            <div className="glass-card p-4 border-l-2 border-l-cyan-500">
                                <div className="text-[10px] uppercase tracking-wider text-slate-500 mb-1">
                                    Current ATM IV
                                </div>
                                <div className="text-xl font-bold text-cyan-400">
                                    {data.current_atm_iv ? `${data.current_atm_iv.toFixed(1)}%` : "—"}
                                </div>
                                <div className="text-[10px] text-slate-500 mt-0.5">
                                    {data.maturity_label} Maturity
                                </div>
                            </div>

                            <div className="glass-card p-4 text-center border-cyan-500/30" style={{ boxShadow: "0 0 20px rgba(34,211,238,0.1)" }}>
                                <div className="text-[10px] uppercase tracking-wider text-slate-500 mb-1">
                                    BTC Price
                                </div>
                                <div className="text-2xl font-bold text-cyan-400">
                                    ${data.current_price.toLocaleString()}
                                </div>
                                <div className="text-[10px] text-slate-500 mt-0.5">
                                    Index Price
                                </div>
                            </div>

                            <div className="glass-card p-4">
                                <div className="text-[10px] uppercase tracking-wider text-slate-500 mb-1">
                                    🔻 ITM Puts
                                </div>
                                <div className="text-lg font-bold text-rose-400">
                                    Higher IV
                                </div>
                                <div className="text-[10px] text-slate-500 mt-0.5">
                                    Below ATM
                                </div>
                            </div>

                            <div className="glass-card p-4">
                                <div className="text-[10px] uppercase tracking-wider text-slate-500 mb-1">
                                    🔺 ITM Calls
                                </div>
                                <div className="text-lg font-bold text-emerald-400">
                                    Lower IV
                                </div>
                                <div className="text-[10px] text-slate-500 mt-0.5">
                                    Above ATM
                                </div>
                            </div>
                        </div>

                        {/* Plotly Chart */}
                        <div className="glass-card p-4 relative overflow-hidden">
                            <div key={chartKey} ref={plotContainerRef} style={{ width: '100%', height: 550 }} />
                        </div>

                        {/* Legend */}
                        <div className="glass-card p-3 flex items-center justify-between text-xs text-slate-500">
                            <div className="flex items-center gap-4">
                                <span>Y-Axis: <span className="text-slate-300">Moneyness</span> (Strike/Spot - 1)</span>
                                <span>|</span>
                                <span>Negative: <span className="text-rose-400">OTM Puts</span></span>
                                <span>|</span>
                                <span>Positive: <span className="text-emerald-400">OTM Calls</span></span>
                            </div>
                            <div>
                                Last updated: {new Date(data.last_updated).toLocaleTimeString()}
                            </div>
                        </div>
                    </motion.div>
                )}
            </div>
        </div>
    );
}
