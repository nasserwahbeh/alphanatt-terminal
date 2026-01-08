"use client";

import { useEffect, useState, useRef } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { AlertTriangle, RefreshCw } from "lucide-react";
import { API_BASE_URL } from "@/config/api";

interface GEXHeatmapData {
    heatmap: number[][];
    price_levels: number[];
    iv_levels: number[];
    current_price: number;
    current_iv: number;
    gex_min: number;
    gex_max: number;
    total_gex: number;
    gamma_flip: number | null;
    asset: string;
    last_updated: string;
}

const ASSETS = [
    { key: "BTC", label: "BTC" },
    { key: "ETH", label: "ETH" },
];

export default function GEXHeatmapChart() {
    const [data, setData] = useState<GEXHeatmapData | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);
    const [asset, setAsset] = useState("BTC");
    const [chartKey, setChartKey] = useState(0);
    const [showWarning, setShowWarning] = useState(true);
    const plotContainerRef = useRef<HTMLDivElement>(null);

    const fetchData = async () => {
        setLoading(true);
        setData(null);
        try {
            const res = await fetch(`${API_BASE_URL}/api/gex-heatmap/data?asset=${asset}`);
            if (!res.ok) throw new Error(`HTTP ${res.status}: ${res.statusText}`);
            const json = await res.json();
            setData(json);
            setChartKey(prev => prev + 1);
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
    }, [asset]);

    // Render Plotly chart
    useEffect(() => {
        if (!data) return;

        const timeoutId = setTimeout(async () => {
            const container = plotContainerRef.current;
            if (!container) return;

            // eslint-disable-next-line @typescript-eslint/no-explicit-any
            const Plotly = await import('plotly.js-dist-min' as any);
            Plotly.purge(container);

            // Smooth 15-stop colorscale: coral red → magenta → purple → navy → teal → cyan
            const colorscale: [number, string][] = [
                [0.00, '#ff5252'],  // Bright coral red (strong negative)
                [0.08, '#ff7b7b'],  // Light coral
                [0.16, '#e84393'],  // Magenta
                [0.24, '#c44569'],  // Rose magenta
                [0.32, '#9b59b6'],  // Purple
                [0.40, '#6c5ce7'],  // Blue-purple
                [0.48, '#3d3d6b'],  // Dark purple-blue
                [0.50, '#1a1f36'],  // Deep navy (zero - matches background)
                [0.52, '#1e3a3a'],  // Dark teal
                [0.60, '#0d7377'],  // Deep teal
                [0.68, '#14b8a6'],  // Teal
                [0.76, '#00d4aa'],  // Bright teal
                [0.84, '#22d3ee'],  // Cyan
                [0.92, '#67e8f9'],  // Light cyan
                [1.00, '#a5f3fc'],  // Bright cyan (strong positive)
            ];

            // Find indices for current price and IV crosshairs
            const priceIdx = data.price_levels.findIndex(
                (p, i) => i === data.price_levels.length - 1 ||
                    (p <= data.current_price && data.price_levels[i + 1] > data.current_price)
            );
            const ivIdx = data.iv_levels.findIndex(
                (iv, i) => i === data.iv_levels.length - 1 ||
                    (iv <= data.current_iv && data.iv_levels[i + 1] > data.current_iv)
            );

            // eslint-disable-next-line @typescript-eslint/no-explicit-any
            const traces: any[] = [
                {
                    type: 'heatmap',
                    z: data.heatmap,
                    x: data.iv_levels,
                    y: data.price_levels,
                    colorscale: colorscale,
                    zmid: 0,
                    zmin: data.gex_min,
                    zmax: data.gex_max,
                    zsmooth: 'best',  // Enable interpolation for smooth gradient appearance
                    showscale: true,
                    colorbar: {
                        title: { text: 'GEX', font: { color: '#94a3b8', size: 11 } },
                        thickness: 15,
                        len: 0.9,
                        y: 0.5,
                        x: 1.02,
                        tickfont: { color: '#64748b', size: 9 },
                        borderwidth: 0,
                        tickformat: '.0f',
                    },
                    hovertemplate:
                        '<b>Price: $%{y:,.0f}</b><br>' +
                        'IV: %{x}%<br>' +
                        'GEX: %{z:,.0f}<extra></extra>',
                },
            ];

            // Current price horizontal line (green dashed)
            const shapes = [
                {
                    type: 'line',
                    x0: data.iv_levels[0],
                    x1: data.iv_levels[data.iv_levels.length - 1],
                    y0: data.current_price,
                    y1: data.current_price,
                    line: { color: '#22c55e', width: 2, dash: 'dash' },
                },
                // Current IV vertical line (green dashed)
                {
                    type: 'line',
                    x0: data.current_iv,
                    x1: data.current_iv,
                    y0: data.price_levels[0],
                    y1: data.price_levels[data.price_levels.length - 1],
                    line: { color: '#22c55e', width: 2, dash: 'dash' },
                },
            ];

            // Annotations for current values
            const annotations = [
                // AlphaNatt watermark
                {
                    text: 'AlphaNatt',
                    xref: 'paper',
                    yref: 'paper',
                    x: 0.5,
                    y: 0.5,
                    showarrow: false,
                    font: { size: 60, color: 'rgba(255, 255, 255, 0.08)' },
                },
                // Current IV annotation at top
                {
                    text: `IV: ${data.current_iv.toFixed(0)}`,
                    x: data.current_iv,
                    y: data.price_levels[data.price_levels.length - 1],
                    xanchor: 'center',
                    yanchor: 'bottom',
                    showarrow: true,
                    arrowhead: 2,
                    arrowsize: 1,
                    arrowwidth: 2,
                    arrowcolor: '#22c55e',
                    ax: 0,
                    ay: -30,
                    font: { color: '#22c55e', size: 11 },
                    bgcolor: 'rgba(0,0,0,0.7)',
                    borderpad: 4,
                },
                // Current price annotation on right
                {
                    text: `$${data.current_price.toLocaleString()}`,
                    x: data.iv_levels[data.iv_levels.length - 1],
                    y: data.current_price,
                    xanchor: 'left',
                    yanchor: 'middle',
                    showarrow: true,
                    arrowhead: 2,
                    arrowsize: 1,
                    arrowwidth: 2,
                    arrowcolor: '#22c55e',
                    ax: 30,
                    ay: 0,
                    font: { color: '#22c55e', size: 11 },
                    bgcolor: 'rgba(0,0,0,0.7)',
                    borderpad: 4,
                },
            ];

            const layout = {
                height: 550,
                paper_bgcolor: '#1a1f36',  // KingFisher dark navy
                plot_bgcolor: '#1a1f36',   // KingFisher dark navy
                margin: { l: 80, r: 80, t: 40, b: 60 },
                showlegend: false,
                xaxis: {
                    title: { text: 'IV', font: { color: '#8892b0', size: 12 } },
                    showgrid: false,
                    showline: true,
                    linecolor: '#2d3555',
                    tickfont: { color: '#8892b0', size: 10 },
                    ticksuffix: '',
                },
                yaxis: {
                    title: { text: `${data.asset} Price`, font: { color: '#ccd6f6', size: 12 } },
                    showgrid: false,
                    showline: true,
                    linecolor: '#2d3555',
                    tickfont: { color: '#ccd6f6', size: 10 },
                    tickformat: '$,.0f',
                    side: 'left',
                },
                shapes: shapes,
                annotations: annotations,
                hovermode: 'closest',
            };

            Plotly.newPlot(container, traces, layout, { displayModeBar: false });
        }, 50);

        return () => {
            clearTimeout(timeoutId);
            const container = plotContainerRef.current;
            if (container) {
                // eslint-disable-next-line @typescript-eslint/no-explicit-any
                import('plotly.js-dist-min' as any).then((Plotly) => {
                    Plotly.purge(container);
                });
            }
        };
    }, [data, chartKey]);

    const formatGEX = (value: number) => {
        if (Math.abs(value) >= 1e9) return `${(value / 1e9).toFixed(1)}B`;
        if (Math.abs(value) >= 1e6) return `${(value / 1e6).toFixed(1)}M`;
        if (Math.abs(value) >= 1e3) return `${(value / 1e3).toFixed(1)}K`;
        return value.toFixed(0);
    };

    const getGammaEnvironment = () => {
        if (!data) return { text: "Loading...", color: "#64748b" };
        if (data.total_gex > 0) {
            return { text: "Positive Gamma", color: "#a5f3fc", desc: "Dealers long gamma - volatility dampening" };
        } else {
            return { text: "Negative Gamma", color: "#ff5252", desc: "Dealers short gamma - volatility amplifying" };
        }
    };

    const gammaEnv = getGammaEnvironment();

    return (
        <div className="p-4 lg:p-6">
            {/* Development Warning Popup */}
            <AnimatePresence>
                {showWarning && (
                    <motion.div
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        exit={{ opacity: 0 }}
                        className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm"
                    >
                        <motion.div
                            initial={{ opacity: 0, scale: 0.9, y: 20 }}
                            animate={{ opacity: 1, scale: 1, y: 0 }}
                            exit={{ opacity: 0, scale: 0.9, y: 20 }}
                            transition={{ type: "spring", bounce: 0.3, duration: 0.6 }}
                            className="relative w-full max-w-md mx-4"
                        >
                            <div className="bg-[rgba(12,15,26,0.95)] border border-amber-500/30 rounded-2xl overflow-hidden shadow-2xl backdrop-blur-xl">
                                {/* Glow effect */}
                                <div className="absolute top-0 left-1/2 -translate-x-1/2 w-48 h-24 bg-amber-500 rounded-full blur-[80px] opacity-20 -translate-y-1/2" />

                                <div className="relative p-6 md:p-8">
                                    {/* Icon */}
                                    <div className="flex justify-center mb-5">
                                        <motion.div
                                            className="w-14 h-14 rounded-xl bg-gradient-to-br from-amber-500/20 to-orange-500/20 border border-amber-500/30 flex items-center justify-center"
                                            animate={{ scale: [1, 1.05, 1] }}
                                            transition={{ duration: 2, repeat: Infinity }}
                                        >
                                            <AlertTriangle className="w-7 h-7 text-amber-500" />
                                        </motion.div>
                                    </div>

                                    {/* Title */}
                                    <h2 className="text-xl md:text-2xl font-bold text-white text-center mb-3">
                                        Development Notice
                                    </h2>
                                    <p className="text-slate-300 text-center text-sm mb-6">
                                        GEX is still under development, expect glitches and inaccuracies
                                    </p>

                                    {/* Dismiss Button */}
                                    <motion.button
                                        onClick={() => setShowWarning(false)}
                                        className="w-full py-3 px-4 rounded-lg bg-amber-500 text-slate-900 font-semibold text-sm hover:bg-amber-400 hover:shadow-[0_0_24px_rgba(245,158,11,0.3)] transition-all duration-300"
                                        whileHover={{ scale: 1.02 }}
                                        whileTap={{ scale: 0.98 }}
                                    >
                                        I Understand
                                    </motion.button>
                                </div>
                            </div>
                        </motion.div>
                    </motion.div>
                )}
            </AnimatePresence>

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

            {/* Asset Selector */}
            <motion.div
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.3, delay: 0.05 }}
                className="flex flex-wrap gap-2 mb-4"
            >
                <div className="flex gap-1">
                    <span className="text-xs text-white/60 flex items-center px-2">Asset:</span>
                    {ASSETS.map((a) => (
                        <button
                            key={a.key}
                            onClick={() => setAsset(a.key)}
                            className={`px-4 py-1.5 text-xs font-medium rounded-lg transition-all ${asset === a.key
                                ? "bg-green-500/20 text-green-400 border border-green-500/30"
                                : "bg-white/5 text-slate-400 border border-white/10 hover:bg-white/10"
                                }`}
                        >
                            {a.label}
                        </button>
                    ))}
                </div>
            </motion.div>

            {/* Loading/Error */}
            {loading && !data && (
                <div className="glass-card p-12 text-center">
                    <RefreshCw className="w-8 h-8 text-green-400 animate-spin mx-auto mb-3" />
                    <p className="text-slate-400 text-sm">Loading GEX Heatmap data from Deribit...</p>
                </div>
            )}

            {error && (
                <div className="glass-card p-4 border-red-500/30 mb-4 text-sm">
                    <p className="text-red-400">Error: {error}</p>
                </div>
            )}

            {/* Chart + Metrics */}
            {data && (
                <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.3, delay: 0.1 }}
                    className="space-y-3"
                >
                    {/* Metrics Row */}
                    <div className="grid grid-cols-4 gap-3">
                        <div className="glass-card p-4 border-l-2" style={{ borderLeftColor: gammaEnv.color }}>
                            <div className="text-[10px] uppercase tracking-wider text-white/60 mb-1">
                                Gamma Environment
                            </div>
                            <div className="text-lg font-bold" style={{ color: gammaEnv.color }}>
                                {gammaEnv.text}
                            </div>
                            <div className="text-[10px] text-white/60 mt-0.5">
                                {gammaEnv.desc}
                            </div>
                        </div>

                        <div className="glass-card p-4 text-center border-green-500/30" style={{ boxShadow: "0 0 20px rgba(34,197,94,0.1)" }}>
                            <div className="text-[10px] uppercase tracking-wider text-white/60 mb-1">
                                {data.asset} Price
                            </div>
                            <div className="text-2xl font-bold text-green-400">
                                ${data.current_price.toLocaleString()}
                            </div>
                            <div className="text-[10px] text-white/60 mt-0.5">
                                Index Price
                            </div>
                        </div>

                        <div className="glass-card p-4">
                            <div className="text-[10px] uppercase tracking-wider text-white/60 mb-1">
                                Current IV
                            </div>
                            <div className="text-lg font-bold text-cyan-400">
                                {data.current_iv.toFixed(1)}%
                            </div>
                            <div className="text-[10px] text-white/60 mt-0.5">
                                ATM Implied Vol
                            </div>
                        </div>

                        <div className="glass-card p-4">
                            <div className="text-[10px] uppercase tracking-wider text-white/60 mb-1">
                                {data.gamma_flip ? "Gamma Flip" : "Total GEX"}
                            </div>
                            <div className="text-lg font-bold text-white">
                                {data.gamma_flip
                                    ? `$${data.gamma_flip.toLocaleString(undefined, { maximumFractionDigits: 0 })}`
                                    : formatGEX(data.total_gex)}
                            </div>
                            <div className="text-[10px] text-white/60 mt-0.5">
                                {data.gamma_flip ? "GEX Zero-Cross" : "Net Exposure"}
                            </div>
                        </div>
                    </div>

                    {/* Plotly Chart */}
                    <div className="glass-card p-4 relative overflow-hidden">
                        <div key={chartKey} ref={plotContainerRef} style={{ width: '100%', height: 550 }} />

                        {/* GEX Scale Legend - KingFisher style */}
                        <div className="absolute bottom-6 left-1/2 -translate-x-1/2 flex items-center gap-2 px-3 py-1.5 bg-[#1a1f36]/90 rounded-lg border border-white/10">
                            <span className="text-[10px] text-[#ff5252]">{formatGEX(data.gex_min)}</span>
                            <div className="w-32 h-2 rounded-full" style={{
                                background: 'linear-gradient(to right, #ff5252, #e84393, #9b59b6, #1a1f36, #14b8a6, #22d3ee, #a5f3fc)'
                            }} />
                            <span className="text-[10px] text-[#a5f3fc]">{formatGEX(data.gex_max)}</span>
                        </div>
                    </div>
                </motion.div>
            )}

            {/* Description */}
            {data && (
                <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.3, delay: 0.2 }}
                    className="mt-4 p-4 rounded-xl border border-white/10 bg-black/30"
                >
                    <h3 className="text-sm font-semibold text-white mb-2">GEX Heatmap Explained</h3>
                    <p className="text-xs text-slate-400 mb-3">
                        Gamma Exposure (GEX) measures how much options dealers need to buy or sell the underlying
                        asset to stay delta-neutral. This creates predictable market dynamics based on dealer positioning.
                    </p>

                    <h4 className="text-xs font-semibold text-white/80 mb-1">Gamma Environments:</h4>
                    <ul className="text-[11px] text-slate-400 space-y-1 mb-3">
                        <li><span className="text-[#a5f3fc]">Positive Gamma:</span> Dealers are long gamma. They sell into strength and buy weakness, dampening volatility and creating mean reversion.</li>
                        <li><span className="text-[#ff5252]">Negative Gamma:</span> Dealers are short gamma. They buy into strength and sell weakness, amplifying moves and increasing volatility.</li>
                    </ul>

                    <h4 className="text-xs font-semibold text-white/80 mb-1">Reading the Heatmap:</h4>
                    <ul className="text-[11px] space-y-1">
                        <li><span className="text-[#a5f3fc]">Cyan zones:</span> <span className="text-slate-400">Positive GEX - price tends to stabilize in these areas</span></li>
                        <li><span className="text-[#ff5252]">Red/coral zones:</span> <span className="text-slate-400">Negative GEX - price moves can accelerate through these levels</span></li>
                        <li><span className="text-green-400">Green crosshairs:</span> <span className="text-slate-400">Current price (horizontal) and IV (vertical)</span></li>
                        <li><span className="text-white">Gamma Flip:</span> <span className="text-slate-400">Price level where GEX crosses zero - key inflection point</span></li>
                    </ul>
                </motion.div>
            )}
        </div>
    );
}
