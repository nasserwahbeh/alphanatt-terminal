"use client";

import Link from "next/link";
import { motion } from "framer-motion";
import {
    TrendingUp,
    Target,
    Layers,
    BarChart3,
    Sparkles,
} from "lucide-react";

// X (Twitter) Icon
const XIcon = () => (
    <svg viewBox="0 0 24 24" className="w-4 h-4 fill-current">
        <path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z" />
    </svg>
);

// TradingView Icon
const TradingViewIcon = () => (
    <svg viewBox="0 0 36 28" className="w-4 h-4 fill-current">
        <path d="M14 22H7V11H0V4h14v18zM28 22h-7V11h7v11zM28 4v4h-7V4h7zm-14 0v7h-7V4h7zm14 0h8v18h-8V4z" />
    </svg>
);

const navLinks = [
    { name: "EMRS", href: "/emrs", icon: TrendingUp },
    { name: "DCA Engine", href: "/dca", icon: Target },
    { name: "Fair Value", href: "/composite-fair-value", icon: Layers },
    { name: "Charts", href: "/charts", icon: BarChart3 },
    { name: "Indicators", href: "/indicators", icon: Sparkles },
];

const legalLinks = [
    { name: "Privacy Policy", href: "/privacy-policy" },
    { name: "Terms of Service", href: "/terms-of-service" },
];

export default function Footer() {
    return (
        <footer className="footer relative z-10">
            {/* Main Footer Content */}
            <div className="max-w-7xl mx-auto px-6 py-16 md:px-12 lg:px-20">
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-12 lg:gap-8">
                    {/* Brand Section */}
                    <div className="lg:col-span-2">
                        <Link href="/" className="inline-flex items-center gap-3 group mb-6">
                            <motion.div
                                className="relative"
                                whileHover={{ scale: 1.02 }}
                                whileTap={{ scale: 0.98 }}
                            >
                                <div className="w-10 h-10 rounded-xl bg-white/5 border border-white/10 flex items-center justify-center group-hover:border-white/20 transition-all duration-200">
                                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" className="text-white">
                                        <path d="M12 2L22 12L12 22L2 12L12 2Z" fill="currentColor" fillOpacity="0.9"/>
                                        <path d="M12 6L18 12L12 18L6 12L12 6Z" fill="currentColor" fillOpacity="0.3"/>
                                    </svg>
                                </div>
                            </motion.div>
                            <div>
                                <div className="text-sm font-semibold tracking-wide text-white group-hover:text-[#95d5b2] transition-colors duration-200">
                                    ALPHANATT
                                </div>
                                <div className="text-[9px] font-medium tracking-[0.2em] text-white">
                                    TERMINAL
                                </div>
                            </div>
                        </Link>

                        <p className="text-sm text-white max-w-sm mb-8 leading-relaxed">
                            Institutional-grade quantitative trading analytics and signals powered by machine learning. Monitor markets, execute strategies, and maximize returns with precision.
                        </p>

                        {/* Social Links */}
                        <div className="flex items-center gap-3">
                            <a
                                href="https://x.com/AlphaNatt"
                                target="_blank"
                                rel="noopener noreferrer"
                                className="w-9 h-9 rounded-lg bg-white/5 border border-white/10 flex items-center justify-center text-white hover:text-[#95d5b2] hover:border-white/20 hover:bg-white/10 transition-all duration-200"
                                aria-label="Follow us on X (Twitter)"
                            >
                                <XIcon />
                            </a>
                            <a
                                href="https://www.tradingview.com/u/AlphaNatt/#published-scripts"
                                target="_blank"
                                rel="noopener noreferrer"
                                className="w-9 h-9 rounded-lg bg-white/5 border border-white/10 flex items-center justify-center text-white hover:text-[#95d5b2] hover:border-white/20 hover:bg-white/10 transition-all duration-200"
                                aria-label="View our TradingView scripts"
                            >
                                <TradingViewIcon />
                            </a>
                        </div>
                    </div>

                    {/* Navigation Section */}
                    <div>
                        <h4 className="text-xs font-semibold tracking-[0.15em] text-white uppercase mb-6">
                            Navigation
                        </h4>
                        <ul className="space-y-3">
                            {navLinks.map((link) => {
                                const Icon = link.icon;
                                return (
                                    <li key={link.name}>
                                        <Link
                                            href={link.href}
                                            className="footer-link flex items-center gap-2"
                                        >
                                            <Icon className="w-3.5 h-3.5" />
                                            <span>{link.name}</span>
                                        </Link>
                                    </li>
                                );
                            })}
                        </ul>
                    </div>

                    {/* Legal & Contact Section */}
                    <div>
                        <h4 className="text-xs font-semibold tracking-[0.15em] text-white uppercase mb-6">
                            Legal & Contact
                        </h4>
                        <ul className="space-y-3">
                            {legalLinks.map((link) => (
                                <li key={link.name}>
                                    <Link
                                        href={link.href}
                                        className="footer-link"
                                    >
                                        {link.name}
                                    </Link>
                                </li>
                            ))}
                            <li>
                                <a
                                    href="https://x.com/AlphaNatt"
                                    target="_blank"
                                    rel="noopener noreferrer"
                                    className="footer-link flex items-center gap-2"
                                >
                                    <XIcon />
                                    <span>Contact via X DMs</span>
                                </a>
                            </li>
                        </ul>
                    </div>
                </div>
            </div>

            {/* Bottom Bar */}
            <div className="border-t border-white/10 py-6 px-6 md:px-12 lg:px-20">
                <div className="max-w-7xl mx-auto flex flex-col md:flex-row items-center justify-between gap-4">
                    <p className="text-xs text-white">
                        © {new Date().getFullYear()} AlphaNatt. All rights reserved.
                    </p>
                    <p className="text-xs text-white text-center md:text-right">
                        Data provided for informational purposes only. Not financial advice.
                    </p>
                </div>
            </div>
        </footer>
    );
}
