"use client";

import { useEffect, useState, useRef } from "react";
import { motion } from "framer-motion";
import { Activity, RefreshCw } from "lucide-react";
import ChartGate from "@/components/ChartGate";
import { API_BASE_URL } from "@/config/api";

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

export default function IVHeatmapChart() {
    const [data, setData] = useState<IVHeatmapData | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);
    const [maturity, setMaturity] = useState("3m");
    const [gamma, setGamma] = useState(1.5);
    const [chartKey, setChartKey] = useState(0);
    const plotContainerRef = useRef<HTMLDivElement>(null);


    const fetchData = async () => {
        setLoading(true);
        setData(null);
        try {
            const res = await fetch(`${API_BASE_URL}/api/iv-heatmap/data?maturity=${maturity}`);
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
    }, [maturity]);

    // Render Plotly chart
    useEffect(() => {
        if (!data) return;

        const timeoutId = setTimeout(async () => {
            const container = plotContainerRef.current;
            if (!container) return;

            // eslint-disable-next-line @typescript-eslint/no-explicit-any
            const Plotly = await import('plotly.js-dist-min' as any);
            Plotly.purge(container);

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

            const gammaHeatmap = data.heatmap.map(row =>
                row.map(val => Math.pow(val, gamma))
            );

            const xIndices = Array.from({ length: data.timestamps.length }, (_, i) => i);
            const nTicks = Math.min(12, data.timestamps.length);
            const tickStep = Math.max(1, Math.floor(data.timestamps.length / nTicks));
            const tickvals = xIndices.filter((_, i) => i % tickStep === 0);
            const ticktext = tickvals.map(i => data.timestamps[i]?.slice(5, 10) || '');

            const priceXIndices: number[] = [];
            const priceYValues: number[] = [];
            const priceTexts: string[] = [];
            let priceMin = Infinity;
            let priceMax = -Infinity;

            const tsLookup = new Map(data.timestamps.map((ts, idx) => [ts, idx]));

            if (data.price_data && data.price_data.length > 0) {
                data.price_data.forEach((pricePoint) => {
                    priceMin = Math.min(priceMin, pricePoint.close);
                    priceMax = Math.max(priceMax, pricePoint.close);

                    let tsIndex = tsLookup.get(pricePoint.date);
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
            }

            if (priceMin === Infinity) priceMin = 15000;
            if (priceMax === -Infinity) priceMax = 100000;

            // eslint-disable-next-line @typescript-eslint/no-explicit-any
            const traces: any[] = [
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

            if (priceXIndices.length > 0) {
                traces.push({
                    type: 'scatter',
                    mode: 'lines',
                    x: priceXIndices,
                    y: priceYValues,
                    line: { color: 'rgba(255, 255, 255, 0.9)', width: 2.5 },
                    name: 'BTC Price',
                    yaxis: 'y2',
                    hovertemplate: '<b>BTC: $%{text}</b><extra></extra>',
                    text: priceTexts,
                });
            }

            const layout = {
                height: 500,
                paper_bgcolor: 'rgb(0, 0, 0)',
                plot_bgcolor: 'rgb(0, 0, 0)',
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
                ],
            };

            Plotly.newPlot(container, traces, layout, { displayModeBar: false });
        }, 50);

        return () => {
            clearTimeout(timeoutId);
            const container = plotContainerRef.current;
            if (container) {
                import('plotly.js-dist-min' as any).then((Plotly) => {
                    Plotly.purge(container);
                });
            }
        };
    }, [data, chartKey, gamma]);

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
                        <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-cyan-500/20 to-blue-500/20 border border-cyan-500/30 flex items-center justify-center">
                            <Activity className="w-5 h-5 text-cyan-400" />
                        </div>
                        <div>
                            <h1 className="text-xl font-bold">
                                <span className="text-cyan-400">Implied Volatility</span>{" "}
                                <span className="text-white">Heatmap</span>
                            </h1>
                            <p className="text-[10px] text-white/60">
                                BTC Options IV by Moneyness • Powered by Deribit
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
                    <span className="text-xs text-white/60 flex items-center px-2">Maturity:</span>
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

                <div className="flex items-center gap-3 ml-4 px-3 py-1.5 bg-white/5 border border-white/10 rounded-lg">
                    <span className="text-xs text-white/60">Contrast:</span>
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
                    <RefreshCw className="w-8 h-8 text-cyan-400 animate-spin mx-auto mb-3" />
                    <p className="text-slate-400 text-sm">Loading IV Heatmap data from Deribit...</p>
                </div>
            )}

            {error && (
                <div className="glass-card p-4 border-red-500/30 mb-4 text-sm">
                    <p className="text-red-400">Error: {error}</p>
                </div>
            )}

            {/* Chart + Metrics - Wrapped in ChartGate */}
            {data && (
                <ChartGate accessLevel="free" chartName="IV Heatmap">
                    <motion.div
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.3, delay: 0.1 }}
                        className="space-y-3"
                    >
                        {/* Metrics Row */}
                        <div className="grid grid-cols-4 gap-3">
                            <div className="glass-card p-4 border-l-2 border-l-cyan-500">
                                <div className="text-[10px] uppercase tracking-wider text-white/60 mb-1">
                                    Current ATM IV
                                </div>
                                <div className="text-xl font-bold text-cyan-400">
                                    {data.current_atm_iv ? `${data.current_atm_iv.toFixed(1)}%` : "—"}
                                </div>
                                <div className="text-[10px] text-white/60 mt-0.5">
                                    {data.maturity_label} Maturity
                                </div>
                            </div>

                            <div className="glass-card p-4 text-center border-cyan-500/30" style={{ boxShadow: "0 0 20px rgba(34,211,238,0.1)" }}>
                                <div className="text-[10px] uppercase tracking-wider text-white/60 mb-1">
                                    BTC Price
                                </div>
                                <div className="text-2xl font-bold text-cyan-400">
                                    ${data.current_price.toLocaleString()}
                                </div>
                                <div className="text-[10px] text-white/60 mt-0.5">
                                    Index Price
                                </div>
                            </div>

                            <div className="glass-card p-4">
                                <div className="text-[10px] uppercase tracking-wider text-white/60 mb-1">
                                    ITM Puts
                                </div>
                                <div className="text-lg font-bold text-rose-400">
                                    Higher IV
                                </div>
                                <div className="text-[10px] text-white/60 mt-0.5">
                                    Below ATM
                                </div>
                            </div>

                            <div className="glass-card p-4">
                                <div className="text-[10px] uppercase tracking-wider text-white/60 mb-1">
                                    ITM Calls
                                </div>
                                <div className="text-lg font-bold text-emerald-400">
                                    Lower IV
                                </div>
                                <div className="text-[10px] text-white/60 mt-0.5">
                                    Above ATM
                                </div>
                            </div>
                        </div>

                        {/* Plotly Chart */}
                        <div className="glass-card p-4 relative overflow-hidden">
                            <div key={chartKey} ref={plotContainerRef} style={{ width: '100%', height: 500 }} />
                        </div>
                    </motion.div>

                    {/* Description */}
                    <motion.div
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.3, delay: 0.2 }}
                        className="mt-4 p-4 rounded-xl border border-white/10 bg-black/30"
                    >
                        <h3 className="text-sm font-semibold text-white mb-2">Implied Volatility Heatmap Explained</h3>
                        <p className="text-xs text-slate-400 mb-3">
                            Implied Volatility (IV) represents the market&apos;s expectation of future price movement, derived from option prices.
                            Higher IV means the market expects larger price swings. This heatmap visualizes IV across different strike prices
                            (moneyness levels) over time.
                        </p>

                        <h4 className="text-xs font-semibold text-white/80 mb-1">Key Concepts:</h4>
                        <ul className="text-[11px] text-slate-400 space-y-1 mb-3">
                            <li><span className="text-cyan-400">Moneyness:</span> Measures how far a strike price is from the current BTC price. 0% = At-The-Money (ATM), negative = In-The-Money puts, positive = Out-Of-Money calls.</li>
                            <li><span className="text-cyan-400">ATM IV:</span> Implied volatility at the current price level - the baseline market expectation.</li>
                            <li><span className="text-cyan-400">Volatility Smile:</span> IV typically increases for strikes further from ATM, creating a &quot;smile&quot; pattern.</li>
                            <li><span className="text-cyan-400">Volatility Skew:</span> In crypto, put options (downside protection) often have higher IV than calls, creating asymmetry.</li>
                        </ul>

                        <h4 className="text-xs font-semibold text-white/80 mb-1">Reading the Heatmap:</h4>
                        <ul className="text-[11px] space-y-1">
                            <li><span className="text-white">Brighter colors:</span> <span className="text-slate-400">Higher implied volatility - market expects more movement</span></li>
                            <li><span className="text-white">Darker colors:</span> <span className="text-slate-400">Lower implied volatility - market expects less movement</span></li>
                            <li><span className="text-white">White price line:</span> <span className="text-slate-400">Actual BTC price movement overlaid on the IV surface</span></li>
                            <li><span className="text-white">High IV at low moneyness:</span> <span className="text-slate-400">Elevated fear/demand for downside protection</span></li>
                        </ul>
                    </motion.div>
                </ChartGate>
            )}
        </div>
    );
}
