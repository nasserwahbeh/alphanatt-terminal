"use client";

import { useEffect, useState, useRef } from "react";
import { motion } from "framer-motion";
import { Activity, RefreshCw, TrendingUp, TrendingDown, Minus } from "lucide-react";
import { API_BASE_URL } from "@/config/api";

interface ComponentData {
    name: string;
    value: number;
    interpretation: string;
}

interface HistoricalPoint {
    date: string;
    signal: number;
    regime: string;
    price: number;
}

interface MarketRegimeData {
    components: ComponentData[];
    aggregate_signal: number;
    regime: string;
    historical_data: HistoricalPoint[];
    btc_price: number;
    last_updated: string;
}

// Colors matching TradingView indicator
const COLORS = {
    trending: "#00FFD1",
    mean_reverting: "#FF006E",
    neutral: "#666666",
};

export default function MarketRegimeChart() {
    const [data, setData] = useState<MarketRegimeData | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);
    const plotContainerRef = useRef<HTMLDivElement>(null);
    const [chartKey, setChartKey] = useState(0);

    const fetchData = async () => {
        setLoading(true);
        try {
            const res = await fetch(`${API_BASE_URL}/api/market-regime/data`);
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
    }, []);

    // Render Plotly chart
    useEffect(() => {
        if (!data || !data.historical_data.length) return;

        const timeoutId = setTimeout(async () => {
            const container = plotContainerRef.current;
            if (!container) return;

            // eslint-disable-next-line @typescript-eslint/no-explicit-any
            const Plotly = await import('plotly.js-dist-min' as any);
            Plotly.purge(container);

            const dates = data.historical_data.map(d => d.date);
            const signals = data.historical_data.map(d => d.signal);
            const colors = data.historical_data.map(d => {
                if (d.regime === "trending") return COLORS.trending;
                if (d.regime === "mean_reverting") return COLORS.mean_reverting;
                return COLORS.neutral;
            });

            // eslint-disable-next-line @typescript-eslint/no-explicit-any
            const traces: any[] = [
                {
                    type: 'bar',
                    x: dates,
                    y: signals,
                    marker: {
                        color: colors,
                    },
                    hovertemplate: '<b>%{x}</b><br>Signal: %{y:.3f}<extra></extra>',
                },
            ];

            const layout = {
                height: 300,
                paper_bgcolor: 'rgb(0, 0, 0)',
                plot_bgcolor: 'rgb(0, 0, 0)',
                margin: { l: 50, r: 20, t: 20, b: 40 },
                showlegend: false,
                xaxis: {
                    showgrid: false,
                    showline: true,
                    linecolor: 'rgba(255,255,255,0.1)',
                    tickfont: { color: '#64748b', size: 10 },
                    tickangle: -45,
                },
                yaxis: {
                    showgrid: true,
                    gridcolor: 'rgba(100, 116, 139, 0.1)',
                    showline: false,
                    tickfont: { color: '#94a3b8', size: 10 },
                    range: [-1.1, 1.1],
                    zeroline: true,
                    zerolinecolor: 'rgba(255, 255, 255, 0.3)',
                    zerolinewidth: 1,
                },
                shapes: [
                    // Trend threshold line
                    {
                        type: 'line',
                        x0: dates[0],
                        x1: dates[dates.length - 1],
                        y0: 0.19,
                        y1: 0.19,
                        line: { color: COLORS.trending, width: 1, dash: 'dot' },
                    },
                    // Revert threshold line
                    {
                        type: 'line',
                        x0: dates[0],
                        x1: dates[dates.length - 1],
                        y0: -0.19,
                        y1: -0.19,
                        line: { color: COLORS.mean_reverting, width: 1, dash: 'dot' },
                    },
                ],
                annotations: [
                    {
                        text: 'AlphaNatt',
                        xref: 'paper',
                        yref: 'paper',
                        x: 0.5,
                        y: 0.5,
                        showarrow: false,
                        font: { size: 60, color: 'rgba(255, 255, 255, 0.03)' },
                    },
                ],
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

    const getRegimeIcon = (regime: string) => {
        if (regime === "trending") return <TrendingUp className="w-5 h-5" />;
        if (regime === "mean_reverting") return <TrendingDown className="w-5 h-5" />;
        return <Minus className="w-5 h-5" />;
    };

    const getRegimeColor = (regime: string) => {
        if (regime === "trending") return COLORS.trending;
        if (regime === "mean_reverting") return COLORS.mean_reverting;
        return COLORS.neutral;
    };

    const getRegimeLabel = (regime: string) => {
        if (regime === "trending") return "Trending";
        if (regime === "mean_reverting") return "Mean Reverting";
        return "Neutral";
    };

    const getInterpretationColor = (interpretation: string) => {
        if (interpretation === "Trending") return COLORS.trending;
        if (interpretation === "Reverting") return COLORS.mean_reverting;
        return COLORS.neutral;
    };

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
                        <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-purple-500/20 to-pink-500/20 border border-purple-500/30 flex items-center justify-center">
                            <Activity className="w-4 h-4 text-purple-400" />
                        </div>
                        <div>
                            <h1 className="text-lg font-bold">
                                <span className="text-purple-400">Market</span>{" "}
                                <span className="text-white">Regime</span>
                            </h1>
                            <p className="text-[9px] text-white/60">
                                Trending vs Mean-Reverting Detection (MRDM)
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
                    <div className="animate-pulse text-2xl mb-2">📊</div>
                    <p className="text-slate-400 text-sm">Calculating Market Regime...</p>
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
                    {/* Signal Card */}
                    <motion.div
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.3, delay: 0.1 }}
                        className="mb-4 p-4 rounded-xl border border-white/10"
                        style={{
                            backgroundColor: `${getRegimeColor(data.regime)}10`,
                            borderColor: `${getRegimeColor(data.regime)}40`,
                        }}
                    >
                        <div className="flex items-center justify-between">
                            <div className="flex items-center gap-4">
                                <div
                                    className="w-12 h-12 rounded-xl flex items-center justify-center"
                                    style={{ backgroundColor: `${getRegimeColor(data.regime)}20` }}
                                >
                                    <span style={{ color: getRegimeColor(data.regime) }}>
                                        {getRegimeIcon(data.regime)}
                                    </span>
                                </div>
                                <div>
                                    <div className="text-[10px] uppercase tracking-wider text-slate-500">
                                        Current Regime
                                    </div>
                                    <div
                                        className="text-2xl font-bold"
                                        style={{ color: getRegimeColor(data.regime) }}
                                    >
                                        {getRegimeLabel(data.regime)}
                                    </div>
                                </div>
                            </div>
                            <div className="text-right">
                                <div className="text-[10px] uppercase tracking-wider text-slate-500">
                                    Aggregate Z-Score
                                </div>
                                <div
                                    className="text-3xl font-bold"
                                    style={{ color: getRegimeColor(data.regime) }}
                                >
                                    {data.aggregate_signal.toFixed(2)}
                                </div>
                            </div>
                        </div>
                    </motion.div>

                    {/* Stats Row */}
                    <motion.div
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.3, delay: 0.15 }}
                        className="grid grid-cols-3 gap-3 mb-4"
                    >
                        <div className="p-3 rounded-lg bg-black/30 border border-white/10">
                            <div className="text-[9px] text-slate-500 uppercase">BTC Price</div>
                            <div className="text-lg font-bold text-white">${data.btc_price.toLocaleString()}</div>
                        </div>
                        <div className="p-3 rounded-lg bg-black/30 border border-white/10">
                            <div className="text-[9px] text-slate-500 uppercase">Trend Threshold</div>
                            <div className="text-lg font-bold" style={{ color: COLORS.trending }}>&gt; 0.19</div>
                        </div>
                        <div className="p-3 rounded-lg bg-black/30 border border-white/10">
                            <div className="text-[9px] text-slate-500 uppercase">Revert Threshold</div>
                            <div className="text-lg font-bold" style={{ color: COLORS.mean_reverting }}>&lt; -0.19</div>
                        </div>
                    </motion.div>

                    {/* Component Table */}
                    <motion.div
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.3, delay: 0.2 }}
                        className="mb-4 rounded-xl border border-white/10 overflow-hidden"
                    >
                        <div className="p-3 border-b border-white/10 bg-black/30">
                            <h3 className="text-sm font-semibold text-white">Input Breakdown</h3>
                        </div>
                        <div className="divide-y divide-white/5">
                            {data.components.map((comp, idx) => (
                                <div
                                    key={idx}
                                    className="flex items-center justify-between p-3 hover:bg-white/5"
                                >
                                    <span className="text-sm text-white/80">{comp.name}</span>
                                    <div className="flex items-center gap-4">
                                        <span
                                            className="text-sm font-mono"
                                            style={{ color: getInterpretationColor(comp.interpretation) }}
                                        >
                                            {comp.value.toFixed(2)}
                                        </span>
                                        <span
                                            className="text-xs px-2 py-0.5 rounded"
                                            style={{
                                                backgroundColor: `${getInterpretationColor(comp.interpretation)}20`,
                                                color: getInterpretationColor(comp.interpretation),
                                            }}
                                        >
                                            {comp.interpretation}
                                        </span>
                                    </div>
                                </div>
                            ))}
                        </div>
                    </motion.div>

                    {/* Historical Chart */}
                    <motion.div
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.3, delay: 0.25 }}
                        className="rounded-xl border border-white/10 overflow-hidden"
                    >
                        <div className="p-3 border-b border-white/10 bg-black/30 flex items-center justify-between">
                            <h3 className="text-sm font-semibold text-white">Historical Regime</h3>
                            <div className="flex items-center gap-3 text-[10px]">
                                <div className="flex items-center gap-1">
                                    <div className="w-3 h-3 rounded" style={{ backgroundColor: COLORS.trending }} />
                                    <span className="text-slate-400">Trending</span>
                                </div>
                                <div className="flex items-center gap-1">
                                    <div className="w-3 h-3 rounded" style={{ backgroundColor: COLORS.mean_reverting }} />
                                    <span className="text-slate-400">Mean Reverting</span>
                                </div>
                                <div className="flex items-center gap-1">
                                    <div className="w-3 h-3 rounded" style={{ backgroundColor: COLORS.neutral }} />
                                    <span className="text-slate-400">Neutral</span>
                                </div>
                            </div>
                        </div>
                        <div className="bg-black p-2">
                            <div key={chartKey} ref={plotContainerRef} style={{ width: '100%', height: 300 }} />
                        </div>
                    </motion.div>

                    {/* Description */}
                    <motion.div
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.3, delay: 0.3 }}
                        className="mt-4 p-4 rounded-xl border border-white/10 bg-black/30"
                    >
                        <h3 className="text-sm font-semibold text-white mb-2">Market Regime Detection Model (MRDM)</h3>
                        <p className="text-xs text-slate-400 mb-3">
                            The MRDM integrates multiple advanced statistical and technical indicators to classify
                            market behavior into trending, mean-reverting, or neutral states. The model aggregates
                            10 indicators and normalizes them to z-scores for consistent comparison.
                        </p>

                        <h4 className="text-xs font-semibold text-white/80 mb-1">Indicators:</h4>
                        <ul className="text-[11px] text-slate-400 space-y-0.5 mb-3">
                            <li><span className="text-purple-400">ADX:</span> Trend strength measurement</li>
                            <li><span className="text-purple-400">KPSS/ADF/PP Tests:</span> Statistical stationarity tests</li>
                            <li><span className="text-purple-400">Hurst Exponent:</span> Long-term memory analysis (H &gt; 0.5 = trending)</li>
                            <li><span className="text-purple-400">Price/Momentum Correlation:</span> MACD alignment with price</li>
                            <li><span className="text-purple-400">GARCH:</span> Volatility clustering detection</li>
                            <li><span className="text-purple-400">Wavelet Transform:</span> Localized trend changes</li>
                            <li><span className="text-purple-400">Half-Life:</span> Mean reversion speed estimation</li>
                        </ul>

                        <h4 className="text-xs font-semibold text-white/80 mb-1">Interpretation:</h4>
                        <ul className="text-[11px] space-y-1">
                            <li><span style={{ color: COLORS.trending }}>Trending (&gt;0.19):</span> <span className="text-slate-400">Momentum strategies favored - follow the trend</span></li>
                            <li><span style={{ color: COLORS.mean_reverting }}>Mean Reverting (&lt;-0.19):</span> <span className="text-slate-400">Reversal strategies favored - fade extremes</span></li>
                            <li><span style={{ color: COLORS.neutral }}>Neutral:</span> <span className="text-slate-400">Mixed signals - use caution or reduce exposure</span></li>
                        </ul>
                    </motion.div>
                </>
            )}
        </div>
    );
}
