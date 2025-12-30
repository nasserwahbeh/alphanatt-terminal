"use client";

import { useState } from "react";
import { usePathname } from "next/navigation";
import Link from "next/link";
import { motion, AnimatePresence } from "framer-motion";
import {
    Flame,
    Activity,
    Calendar,
    BarChart3,
    ChevronDown,
    ChevronRight,
    LayoutGrid,
    TrendingUp,
    Percent,
    Target,
    Zap,
    CircleDot,
    LineChart,
    PieChart,
    ArrowDownRight,
    Users,
} from "lucide-react";

// Chart category and item definitions
const chartCategories = [
    {
        id: "heatmaps",
        name: "HEATMAPS",
        icon: Flame,
        items: [
            { id: "liquidation", name: "Liquidation Heatmap", icon: Flame, color: "text-red-400" },
            { id: "iv-heatmap", name: "IV Heatmap", icon: Activity, color: "text-cyan-400" },
        ],
    },
    {
        id: "analysis",
        name: "ANALYSIS",
        icon: Calendar,
        items: [
            { id: "seasonality", name: "Seasonality Analysis", icon: Calendar, color: "text-emerald-400" },
            { id: "crypto-breadth", name: "Crypto Breadth", icon: Users, color: "text-green-400" },
            { id: "vwap-momentum", name: "VWAP Momentum", icon: Activity, color: "text-cyan-400" },
        ],
    },
    {
        id: "metrics",
        name: "ON-CHAIN & TECHNICAL",
        icon: BarChart3,
        items: [
            { id: "mvrv", name: "MVRV Z-Score", icon: TrendingUp, color: "text-cyan-400" },
            { id: "sth-sopr", name: "STH SOPR", icon: Percent, color: "text-purple-400" },
            { id: "lth-sopr", name: "LTH SOPR", icon: Percent, color: "text-orange-400" },
            { id: "taker-ratio", name: "Taker Buy/Sell", icon: Target, color: "text-yellow-400" },
            { id: "nupl", name: "NUPL", icon: BarChart3, color: "text-green-400" },
            { id: "rhodl", name: "RHODL Ratio", icon: LineChart, color: "text-pink-400" },
            { id: "pi-cycle", name: "Pi Cycle Top", icon: CircleDot, color: "text-violet-400" },
            { id: "sth-pl", name: "STH Profit/Loss", icon: TrendingUp, color: "text-cyan-400" },
            { id: "lth-pl", name: "LTH Profit/Loss", icon: TrendingUp, color: "text-lime-400" },
            { id: "aviv-nupl", name: "AVIV NUPL", icon: Zap, color: "text-amber-400" },
            { id: "btc-dominance", name: "BTC Dominance", icon: PieChart, color: "text-orange-400" },
            { id: "drawdown", name: "Price Drawdown", icon: ArrowDownRight, color: "text-red-400" },
        ],
    },
];

interface ChartsSidebarProps {
    isOpen: boolean;
    onToggle: () => void;
}

export default function ChartsSidebar({ isOpen, onToggle }: ChartsSidebarProps) {
    const pathname = usePathname();
    const [expandedCategories, setExpandedCategories] = useState<string[]>(["heatmaps", "analysis", "metrics"]);

    const toggleCategory = (categoryId: string) => {
        setExpandedCategories((prev) =>
            prev.includes(categoryId)
                ? prev.filter((id) => id !== categoryId)
                : [...prev, categoryId]
        );
    };

    const isActiveChart = (chartId: string) => {
        return pathname === `/charts/${chartId}` || pathname === `/charts?chart=${chartId}`;
    };

    // Count total charts
    const totalCharts = chartCategories.reduce((acc, cat) => acc + cat.items.length, 0);

    return (
        <>
            {/* Mobile toggle button */}
            <button
                onClick={onToggle}
                className="lg:hidden fixed top-24 left-4 z-50 p-2.5 rounded-xl bg-black/80 border border-[rgba(78,205,196,0.2)] backdrop-blur-xl hover:border-[rgba(78,205,196,0.4)] transition-all"
            >
                <LayoutGrid className="w-5 h-5 text-[#4ecdc4]" />
            </button>

            {/* Sidebar */}
            <AnimatePresence>
                {(isOpen || typeof window !== 'undefined' && window.innerWidth >= 1024) && (
                    <motion.aside
                        initial={{ x: -280, opacity: 0 }}
                        animate={{ x: 0, opacity: 1 }}
                        exit={{ x: -280, opacity: 0 }}
                        transition={{ duration: 0.3, ease: [0.23, 1, 0.32, 1] }}
                        className="charts-sidebar"
                    >
                        {/* Sidebar Header */}
                        <div className="p-4 border-b border-[rgba(255,255,255,0.04)]">
                            <div className="flex items-center gap-2">
                                <div className="w-8 h-8 rounded-lg bg-[rgba(78,205,196,0.1)] border border-[rgba(78,205,196,0.2)] flex items-center justify-center">
                                    <BarChart3 className="w-4 h-4 text-[#4ecdc4]" />
                                </div>
                                <div>
                                    <h2 className="text-sm font-bold text-white">Charts</h2>
                                    <p className="text-[10px] text-[#52525b]">Analytics & Visualizations</p>
                                </div>
                            </div>
                        </div>

                        {/* Categories */}
                        <nav className="p-3 space-y-2 overflow-y-auto flex-1">
                            {chartCategories.map((category) => {
                                const CategoryIcon = category.icon;
                                const isExpanded = expandedCategories.includes(category.id);

                                return (
                                    <div key={category.id} className="space-y-1">
                                        {/* Category Header */}
                                        <button
                                            onClick={() => toggleCategory(category.id)}
                                            className="w-full flex items-center justify-between px-3 py-2 rounded-lg hover:bg-[rgba(78,205,196,0.04)] transition-colors group"
                                        >
                                            <div className="flex items-center gap-2">
                                                <CategoryIcon className="w-3.5 h-3.5 text-[#52525b] group-hover:text-[#4ecdc4] transition-colors" />
                                                <span className="text-[10px] font-semibold tracking-[0.15em] text-[#52525b] group-hover:text-[#4ecdc4] transition-colors">
                                                    {category.name}
                                                </span>
                                                <span className="text-[9px] text-[#3f3f46] ml-1">
                                                    ({category.items.length})
                                                </span>
                                            </div>
                                            {isExpanded ? (
                                                <ChevronDown className="w-3 h-3 text-[#52525b]" />
                                            ) : (
                                                <ChevronRight className="w-3 h-3 text-[#52525b]" />
                                            )}
                                        </button>

                                        {/* Category Items */}
                                        <AnimatePresence>
                                            {isExpanded && (
                                                <motion.div
                                                    initial={{ height: 0, opacity: 0 }}
                                                    animate={{ height: "auto", opacity: 1 }}
                                                    exit={{ height: 0, opacity: 0 }}
                                                    transition={{ duration: 0.2 }}
                                                    className="overflow-hidden"
                                                >
                                                    <div className="pl-2 space-y-0.5">
                                                        {category.items.map((item) => {
                                                            const ItemIcon = item.icon;
                                                            const isActive = isActiveChart(item.id);

                                                            return (
                                                                <Link
                                                                    key={item.id}
                                                                    href={`/charts/${item.id}`}
                                                                    className={`chart-sidebar-item ${isActive ? "chart-sidebar-item-active" : ""}`}
                                                                >
                                                                    <ItemIcon className={`w-3.5 h-3.5 ${isActive ? item.color : "text-[#52525b]"}`} />
                                                                    <span className={`text-[11px] font-medium ${isActive ? "text-white" : "text-[#a1a1aa]"}`}>
                                                                        {item.name}
                                                                    </span>
                                                                </Link>
                                                            );
                                                        })}
                                                    </div>
                                                </motion.div>
                                            )}
                                        </AnimatePresence>
                                    </div>
                                );
                            })}
                        </nav>

                        {/* Sidebar Footer */}
                        <div className="p-3 border-t border-[rgba(255,255,255,0.04)]">
                            <div className="px-3 py-2 rounded-lg bg-[rgba(78,205,196,0.04)] border border-[rgba(78,205,196,0.1)]">
                                <div className="text-[10px] text-[#52525b] mb-1">Total Charts</div>
                                <div className="text-lg font-bold text-[#4ecdc4]">{totalCharts}</div>
                            </div>
                        </div>
                    </motion.aside>
                )}
            </AnimatePresence>

            {/* Mobile backdrop */}
            <AnimatePresence>
                {isOpen && (
                    <motion.div
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        exit={{ opacity: 0 }}
                        onClick={onToggle}
                        className="lg:hidden fixed inset-0 bg-black/60 backdrop-blur-sm z-30"
                    />
                )}
            </AnimatePresence>
        </>
    );
}

// Export chart categories for use in other components
export { chartCategories };
