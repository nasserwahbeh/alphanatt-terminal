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
} from "lucide-react";

const navItems = [
    { name: "EMRS", href: "/emrs", icon: TrendingUp },
    { name: "DCA", href: "/dca", icon: Target },
    { name: "Fair Value", href: "/fair-value", icon: LineChart },
    { name: "Liquidation", href: "/liquidation", icon: Flame },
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
        <nav className={`navbar ${scrolled ? "navbar-scrolled" : ""}`}>
            <div className="max-w-7xl mx-auto flex items-center justify-between">
                {/* Logo */}
                <Link href="/" className="flex items-center gap-3 group">
                    <div className="relative">
                        <motion.div
                            className="w-10 h-10 rounded-xl bg-[rgba(78,205,196,0.1)] border border-[rgba(78,205,196,0.25)] flex items-center justify-center group-hover:border-[rgba(78,205,196,0.5)] transition-all duration-300"
                            whileHover={{ scale: 1.05 }}
                            whileTap={{ scale: 0.95 }}
                        >
                            <span className="text-xl font-bold gradient-text">α</span>
                        </motion.div>
                        <div className="absolute inset-0 rounded-xl bg-[#4ecdc4] blur-xl opacity-0 group-hover:opacity-20 transition-opacity duration-500" />
                    </div>
                    <div className="hidden sm:block">
                        <div className="text-sm font-semibold tracking-widest text-white">
                            ALPHANATT
                        </div>
                        <div className="text-[9px] font-medium tracking-[0.3em] text-[#475569]">
                            TERMINAL
                        </div>
                    </div>
                </Link>

                {/* Desktop Navigation */}
                <div className="hidden md:flex items-center gap-1">
                    {navItems.map((item) => {
                        const isActive = pathname === item.href;
                        const Icon = item.icon;
                        return (
                            <Link
                                key={item.name}
                                href={item.href}
                                className={`nav-link flex items-center gap-2 ${isActive ? "nav-link-active" : ""
                                    }`}
                            >
                                <Icon className="w-3.5 h-3.5" />
                                <span>{item.name}</span>
                            </Link>
                        );
                    })}
                </div>

                {/* Live Indicator */}
                <div className="hidden lg:flex items-center">
                    <div className="live-indicator">
                        <div className="live-dot" />
                        <span>Live</span>
                    </div>
                </div>

                {/* Mobile Menu Button */}
                <motion.button
                    className="md:hidden p-2 text-[#475569] hover:text-[#4ecdc4] transition-colors duration-200"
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
                        transition={{ duration: 0.3, ease: [0.25, 0.46, 0.45, 0.94] }}
                        className="md:hidden overflow-hidden"
                    >
                        <div className="pt-6 pb-4 space-y-1">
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
                                            className={`flex items-center gap-3 px-4 py-3 rounded-xl transition-all duration-200 ${isActive
                                                ? "bg-[rgba(78,205,196,0.1)] text-[#4ecdc4] border border-[rgba(78,205,196,0.2)]"
                                                : "text-[#475569] hover:text-[#4ecdc4] hover:bg-[rgba(78,205,196,0.05)]"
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
    );
}
