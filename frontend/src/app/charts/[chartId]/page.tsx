"use client";

import { use } from "react";
import { notFound } from "next/navigation";
import ChartsSidebar from "@/components/ChartsSidebar";
import ChartGate from "@/components/ChartGate";
import { useState } from "react";
import { motion } from "framer-motion";

// Import chart components
import LiquidationChart from "../charts/LiquidationChart";
import IVHeatmapChart from "../charts/IVHeatmapChart";
import SeasonalityChart from "../charts/SeasonalityChart";
import MetricChart from "../charts/MetricChart";
import VWAPMomentumChart from "../charts/VWAPMomentumChart";
import CryptoBreadthChart from "../charts/CryptoBreadthChart";
import MarketRegimeChart from "../charts/MarketRegimeChart";
import GEXHeatmapChart from "../charts/GEXHeatmapChart";
import TreasuryChart from "../charts/TreasuryChart";
import PowerLawChart from "../charts/PowerLawChart";
import VAMSChart from "../charts/VAMSChart";

// Static chart components (heatmaps and analysis)
const staticCharts: Record<string, React.ComponentType> = {
    "liquidation": LiquidationChart,
    "iv-heatmap": IVHeatmapChart,
    "gex-heatmap": GEXHeatmapChart,
    "seasonality": SeasonalityChart,
    "vwap-momentum": VWAPMomentumChart,
    "crypto-breadth": CryptoBreadthChart,
    "market-regime": MarketRegimeChart,
    "treasury": TreasuryChart,
    "power-law": PowerLawChart,
    "vams": VAMSChart,
};

// Charts that require premium access (none - premium is for DCA, EMRS, Fair Value pages)
const premiumCharts = new Set<string>([]);

// Metric definitions with colors and ref lines
const metricConfigs: Record<string, { color: string; refLines: number[] }> = {
    "mvrv": { color: "#22d3ee", refLines: [0, 4] },
    "sth-sopr": { color: "#a855f7", refLines: [1] },
    "lth-sopr": { color: "#f97316", refLines: [1] },
    "taker-ratio": { color: "#eab308", refLines: [1] },
    "nupl": { color: "#10b981", refLines: [0, 0.25, 0.5, 0.75] },
    "rhodl": { color: "#ec4899", refLines: [] },
    "pi-cycle": { color: "#8b5cf6", refLines: [] },
    "btc-dominance": { color: "#f97316", refLines: [40, 50, 60] },
    "drawdown": { color: "#ef4444", refLines: [20, 50, 80] },
};

// Combined valid chart IDs
const validChartIds = new Set([
    ...Object.keys(staticCharts),
    ...Object.keys(metricConfigs),
]);

interface PageProps {
    params: Promise<{ chartId: string }>;
}

export default function ChartPage({ params }: PageProps) {
    const { chartId } = use(params);
    const [sidebarOpen, setSidebarOpen] = useState(false);

    // Validate chart ID
    if (!validChartIds.has(chartId)) {
        notFound();
    }

    // Check if it's a static chart or a metric
    const StaticChart = staticCharts[chartId];
    const metricConfig = metricConfigs[chartId];
    const isPremium = premiumCharts.has(chartId);

    // Get chart name for display
    const chartNames: Record<string, string> = {
        "iv-heatmap": "IV Heatmap",
        "gex-heatmap": "GEX Heatmap",
        "liquidation": "Liquidation Heatmap",
        "seasonality": "Seasonality Analysis",
        "vwap-momentum": "VWAP Momentum",
        "crypto-breadth": "Crypto Breadth",
        "market-regime": "Market Regime",
        "treasury": "Bitcoin Treasury",
        "power-law": "Bitcoin Power Law",
        "vams": "VAMS Signal",
    };

    return (
        <div className="charts-layout">
            {/* Sidebar */}
            <ChartsSidebar isOpen={sidebarOpen} onToggle={() => setSidebarOpen(!sidebarOpen)} />

            {/* Main Content */}
            <main className="charts-content">
                <motion.div
                    key={chartId}
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.3 }}
                    className="h-full"
                >
                    <ChartGate
                        accessLevel={isPremium ? "premium" : "free"}
                        chartName={chartNames[chartId]}
                    >
                        {StaticChart ? (
                            <StaticChart />
                        ) : metricConfig ? (
                            <MetricChart
                                metricId={chartId}
                                color={metricConfig.color}
                                refLines={metricConfig.refLines}
                            />
                        ) : null}
                    </ChartGate>
                </motion.div>
            </main>
        </div>
    );
}

