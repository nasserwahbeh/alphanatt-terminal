"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
    TrendingUp,
    LineChart,
    Target,
    Flame,
    Calendar,
    BarChart3,
    Menu,
    X,
    Layers,
    Activity,
} from "lucide-react";

const navItems = [
    { name: "EMRS", href: "/emrs", icon: TrendingUp },
    { name: "DCA Engine", href: "/dca", icon: Target },
    { name: "Fair Value Model", href: "/composite-fair-value", icon: Layers },
    { name: "Liquidation Heatmaps", href: "/liquidation", icon: Flame },
    { name: "IV Heatmap", href: "/iv-heatmap", icon: Activity },
    { name: "Seasonality", href: "/seasonality", icon: Calendar },
    { name: "Metrics", href: "/metrics", icon: BarChart3 },
];

export default function Navbar() {
    const pathname = usePathname();
    const [scrolled, setScrolled] = useState(false);
    const [mobileOpen, setMobileOpen] = useState(false);

    useEffect(() => {
        const handleScroll = () => {
            setScrolled(window.scrollY > 20);
        };
        window.addEventListener("scroll", handleScroll);
        return () => window.removeEventListener("scroll", handleScroll);
    }, []);

    return (
        <div className={`navbar-wrapper ${scrolled ? "navbar-wrapper-scrolled" : ""}`}>
            <nav className={`navbar ${scrolled ? "navbar-scrolled" : ""}`}>
                <div className="flex items-center justify-between">
                    {/* Logo */}
                    <Link href="/" className="flex items-center gap-3 group">
                        <motion.div
                            className="relative"
                            whileHover={{ scale: 1.05 }}
                            whileTap={{ scale: 0.95 }}
                        >
                            <div className="w-9 h-9 rounded-xl bg-[rgba(78,205,196,0.08)] border border-[rgba(78,205,196,0.25)] flex items-center justify-center group-hover:border-[rgba(78,205,196,0.5)] group-hover:shadow-[0_0_25px_rgba(78,205,196,0.3)] transition-all duration-400">
                                <span className="text-lg font-bold gradient-text">α</span>
                            </div>
                            <div className="absolute inset-0 rounded-xl bg-[#4ecdc4] blur-2xl opacity-0 group-hover:opacity-15 transition-opacity duration-500" />
                        </motion.div>
                        <div className="hidden sm:block">
                            <div className="text-sm font-bold tracking-widest text-white group-hover:text-[#4ecdc4] transition-colors duration-300">
                                ALPHANATT
                            </div>
                            <div className="text-[9px] font-medium tracking-[0.3em] text-[#52525b]">
                                TERMINAL
                            </div>
                        </div>
                    </Link>

                    {/* Desktop Navigation */}
                    <div className="hidden md:flex items-center gap-0.5">
                        {navItems.map((item) => {
                            const isActive = pathname === item.href;
                            const Icon = item.icon;
                            return (
                                <Link
                                    key={item.name}
                                    href={item.href}
                                    className={`nav-link flex items-center gap-1.5 ${isActive ? "nav-link-active" : ""}`}
                                >
                                    <Icon className="w-3 h-3" />
                                    <span className="text-xs">{item.name}</span>
                                </Link>
                            );
                        })}
                    </div>

                    {/* Live Indicator */}
                    <div className="hidden lg:flex items-center">
                        <motion.div
                            className="live-indicator"
                            initial={{ opacity: 0, scale: 0.9 }}
                            animate={{ opacity: 1, scale: 1 }}
                            transition={{ delay: 0.5, duration: 0.4 }}
                        >
                            <div className="live-dot" />
                            <span>Live</span>
                        </motion.div>
                    </div>

                    {/* Mobile Menu Button */}
                    <motion.button
                        className="md:hidden p-2 text-[#52525b] hover:text-[#4ecdc4] transition-colors duration-200"
                        onClick={() => setMobileOpen(!mobileOpen)}
                        whileTap={{ scale: 0.9 }}
                    >
                        {mobileOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
                    </motion.button>
                </div>

                {/* Mobile Navigation */}
                <AnimatePresence>
                    {mobileOpen && (
                        <motion.div
                            initial={{ opacity: 0, height: 0 }}
                            animate={{ opacity: 1, height: "auto" }}
                            exit={{ opacity: 0, height: 0 }}
                            transition={{ duration: 0.3, ease: [0.23, 1, 0.32, 1] }}
                            className="md:hidden overflow-hidden"
                        >
                            <div className="pt-4 pb-2 space-y-1">
                                {navItems.map((item, index) => {
                                    const isActive = pathname === item.href;
                                    const Icon = item.icon;
                                    return (
                                        <motion.div
                                            key={item.name}
                                            initial={{ opacity: 0, x: -20 }}
                                            animate={{ opacity: 1, x: 0 }}
                                            transition={{ delay: index * 0.05, duration: 0.3 }}
                                        >
                                            <Link
                                                href={item.href}
                                                onClick={() => setMobileOpen(false)}
                                                className={`flex items-center gap-3 px-4 py-2.5 rounded-xl transition-all duration-300 ${isActive
                                                    ? "bg-[rgba(78,205,196,0.08)] text-[#4ecdc4] border border-[rgba(78,205,196,0.2)] shadow-[0_0_20px_rgba(78,205,196,0.1)]"
                                                    : "text-[#52525b] hover:text-[#4ecdc4] hover:bg-[rgba(78,205,196,0.04)]"
                                                    }`}
                                            >
                                                <Icon className="w-4 h-4" />
                                                <span className="font-medium text-sm">{item.name}</span>
                                            </Link>
                                        </motion.div>
                                    );
                                })}
                            </div>
                        </motion.div>
                    )}
                </AnimatePresence>
            </nav>
        </div>
    );
}
