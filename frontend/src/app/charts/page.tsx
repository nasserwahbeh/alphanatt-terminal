"use client";

import { useState } from "react";
import ChartsSidebar from "@/components/ChartsSidebar";
import { motion } from "framer-motion";
import Link from "next/link";
import { BarChart3, ArrowRight, Flame, Activity, Calendar } from "lucide-react";

const chartInfo: Record<string, { name: string; description: string; color: string; icon: React.ComponentType<{ className?: string }> }> = {
    "liquidation": {
        name: "Liquidation Heatmap",
        description: "Price levels where leveraged positions are likely to be liquidated",
        color: "text-red-400",
        icon: Flame,
    },
    "iv-heatmap": {
        name: "Implied Volatility Heatmap",
        description: "BTC Options IV by Moneyness with price overlay",
        color: "text-cyan-400",
        icon: Activity,
    },
    "seasonality": {
        name: "Seasonality Analysis",
        description: "Historical performance patterns and monthly returns",
        color: "text-emerald-400",
        icon: Calendar,
    },
    "metrics": {
        name: "BTC Metrics",
        description: "On-chain proxy indicators and market analysis",
        color: "text-purple-400",
        icon: BarChart3,
    },
    "vwap-momentum": {
        name: "VWAP Momentum",
        description: "Combined MVRV Z-Score across top cryptocurrencies",
        color: "text-green-400",
        icon: Activity,
    },
};

export default function ChartsPage() {
    const [sidebarOpen, setSidebarOpen] = useState(false);

    return (
        <div className="charts-layout">
            {/* Sidebar */}
            <ChartsSidebar isOpen={sidebarOpen} onToggle={() => setSidebarOpen(!sidebarOpen)} />

            {/* Main Content - Landing View */}
            <main className="charts-content">
                {/* Maintenance Banner */}
                <div className="mx-4 mt-4 px-4 py-3 rounded-lg bg-amber-500/10 border border-amber-500/30 flex items-center gap-3">
                    <span className="text-amber-400 text-lg">⚠️</span>
                    <p className="text-amber-300 text-sm">
                        This page is in active maintenance and development. You may experience errors or inaccuracies.
                    </p>
                </div>

                <div className="flex flex-col items-center justify-center min-h-[calc(100vh-120px)] px-6">
                    <motion.div
                        initial={{ opacity: 0, y: 20 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.5 }}
                        className="text-center max-w-2xl"
                    >
                        {/* Icon */}
                        <div className="w-20 h-20 mx-auto mb-8 rounded-2xl bg-[rgba(78,205,196,0.08)] border border-[rgba(78,205,196,0.2)] flex items-center justify-center">
                            <BarChart3 className="w-10 h-10 text-[#4ecdc4]" />
                        </div>

                        {/* Title */}
                        <h1 className="text-4xl font-bold mb-4">
                            <span className="text-white">Chart</span>{" "}
                            <span className="gradient-text">Library</span>
                        </h1>

                        {/* Description */}
                        <p className="text-[#a1a1aa] text-sm mb-12 leading-relaxed">
                            Select a chart from the sidebar to explore heatmaps, analysis tools, and market metrics.
                            Each visualization provides unique insights into market dynamics.
                        </p>

                        {/* Quick Links */}
                        <div className="grid grid-cols-2 gap-4 max-w-lg mx-auto">
                            {Object.entries(chartInfo).map(([id, chart]) => {
                                const Icon = chart.icon;
                                return (
                                    <Link
                                        key={id}
                                        href={`/charts/${id}`}
                                        className="group p-4 rounded-xl bg-[rgba(255,255,255,0.02)] border border-[rgba(255,255,255,0.06)] hover:border-[rgba(78,205,196,0.3)] hover:bg-[rgba(78,205,196,0.04)] transition-all duration-300 text-left"
                                    >
                                        <div className="flex items-center gap-2 mb-2">
                                            <Icon className={`w-4 h-4 ${chart.color}`} />
                                            <span className={`text-sm font-semibold ${chart.color} group-hover:text-white transition-colors`}>
                                                {chart.name}
                                            </span>
                                        </div>
                                        <div className="text-[10px] text-[#52525b] line-clamp-2">
                                            {chart.description}
                                        </div>
                                        <div className="mt-3 flex items-center gap-1 text-[10px] text-[#4ecdc4] opacity-0 group-hover:opacity-100 transition-opacity">
                                            <span>View Chart</span>
                                            <ArrowRight className="w-3 h-3" />
                                        </div>
                                    </Link>
                                );
                            })}
                        </div>
                    </motion.div>
                </div>
            </main>
        </div>
    );
}
