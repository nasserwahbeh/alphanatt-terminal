"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState, useEffect, useRef } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { useSession, signOut } from "next-auth/react";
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
    Sparkles,
    LogIn,
    LogOut,
    User,
    ChevronDown,
} from "lucide-react";

const navItems = [
    { name: "EMRS", href: "/emrs", icon: TrendingUp },
    { name: "DCA Engine", href: "/dca", icon: Target },
    { name: "Fair Value", href: "/composite-fair-value", icon: Layers },
    { name: "Charts", href: "/charts", icon: BarChart3 },
    { name: "Indicators", href: "/indicators", icon: Sparkles },
];


export default function Navbar() {
    const pathname = usePathname();
    const [scrolled, setScrolled] = useState(false);
    const [mobileOpen, setMobileOpen] = useState(false);
    const [userMenuOpen, setUserMenuOpen] = useState(false);
    const userMenuRef = useRef<HTMLDivElement>(null);
    const { data: session, status } = useSession();

    useEffect(() => {
        const handleScroll = () => {
            setScrolled(window.scrollY > 20);
        };
        window.addEventListener("scroll", handleScroll);
        return () => window.removeEventListener("scroll", handleScroll);
    }, []);

    // Close user menu when clicking outside
    useEffect(() => {
        const handleClickOutside = (event: MouseEvent) => {
            if (userMenuRef.current && !userMenuRef.current.contains(event.target as Node)) {
                setUserMenuOpen(false);
            }
        };
        document.addEventListener("mousedown", handleClickOutside);
        return () => document.removeEventListener("mousedown", handleClickOutside);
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

                    {/* Right Side: Auth + Live Indicator */}
                    <div className="hidden lg:flex items-center gap-3">
                        {/* Live Indicator */}
                        <motion.div
                            className="live-indicator"
                            initial={{ opacity: 0, scale: 0.9 }}
                            animate={{ opacity: 1, scale: 1 }}
                            transition={{ delay: 0.5, duration: 0.4 }}
                        >
                            <div className="live-dot" />
                            <span>Live</span>
                        </motion.div>

                        {/* Auth Section */}
                        {status === "loading" ? (
                            <div className="w-8 h-8 rounded-full bg-[rgba(78,205,196,0.1)] animate-pulse" />
                        ) : session?.user ? (
                            // Logged in - User Menu
                            <div className="relative" ref={userMenuRef}>
                                <motion.button
                                    onClick={() => setUserMenuOpen(!userMenuOpen)}
                                    className="flex items-center gap-2 px-2 py-1.5 rounded-xl bg-[rgba(78,205,196,0.05)] border border-[rgba(78,205,196,0.15)] hover:border-[rgba(78,205,196,0.3)] transition-all duration-300"
                                    whileHover={{ scale: 1.02 }}
                                    whileTap={{ scale: 0.98 }}
                                >
                                    {session.user.image ? (
                                        <img
                                            src={session.user.image}
                                            alt={session.user.name || "User"}
                                            className="w-7 h-7 rounded-lg object-cover"
                                        />
                                    ) : (
                                        <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-[#4ecdc4] to-[#a855f7] flex items-center justify-center">
                                            <User className="w-4 h-4 text-white" />
                                        </div>
                                    )}
                                    <ChevronDown className={`w-3 h-3 text-[#71717a] transition-transform duration-200 ${userMenuOpen ? "rotate-180" : ""}`} />
                                </motion.button>

                                {/* Dropdown Menu */}
                                <AnimatePresence>
                                    {userMenuOpen && (
                                        <motion.div
                                            initial={{ opacity: 0, y: 8, scale: 0.95 }}
                                            animate={{ opacity: 1, y: 0, scale: 1 }}
                                            exit={{ opacity: 0, y: 8, scale: 0.95 }}
                                            transition={{ duration: 0.15 }}
                                            className="absolute right-0 mt-2 w-56 py-2 bg-[rgba(10,10,10,0.95)] border border-[rgba(78,205,196,0.15)] rounded-xl shadow-xl backdrop-blur-xl z-50"
                                        >
                                            <div className="px-4 py-2 border-b border-[rgba(255,255,255,0.05)]">
                                                <p className="text-sm font-medium text-white truncate">
                                                    {session.user.name}
                                                </p>
                                                <p className="text-xs text-[#71717a] truncate">
                                                    {session.user.email}
                                                </p>
                                            </div>
                                            <button
                                                onClick={() => {
                                                    setUserMenuOpen(false);
                                                    signOut({ callbackUrl: "/" });
                                                }}
                                                className="w-full flex items-center gap-3 px-4 py-2.5 text-sm text-[#ef4444] hover:bg-[rgba(239,68,68,0.1)] transition-colors duration-200"
                                            >
                                                <LogOut className="w-4 h-4" />
                                                <span>Sign Out</span>
                                            </button>
                                        </motion.div>
                                    )}
                                </AnimatePresence>
                            </div>
                        ) : (
                            // Not logged in - Sign In Button
                            <Link href="/auth/signin">
                                <motion.button
                                    className="flex items-center gap-2 px-3 py-1.5 text-xs font-medium text-[#4ecdc4] bg-[rgba(78,205,196,0.08)] border border-[rgba(78,205,196,0.25)] rounded-xl hover:bg-[rgba(78,205,196,0.15)] hover:border-[rgba(78,205,196,0.4)] transition-all duration-300"
                                    whileHover={{ scale: 1.02 }}
                                    whileTap={{ scale: 0.98 }}
                                >
                                    <LogIn className="w-3.5 h-3.5" />
                                    <span>Sign In</span>
                                </motion.button>
                            </Link>
                        )}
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

                                {/* Mobile Auth */}
                                <motion.div
                                    initial={{ opacity: 0, x: -20 }}
                                    animate={{ opacity: 1, x: 0 }}
                                    transition={{ delay: navItems.length * 0.05, duration: 0.3 }}
                                    className="pt-2 border-t border-[rgba(255,255,255,0.05)]"
                                >
                                    {session?.user ? (
                                        <div className="space-y-2">
                                            <div className="flex items-center gap-3 px-4 py-2">
                                                {session.user.image ? (
                                                    <img
                                                        src={session.user.image}
                                                        alt={session.user.name || "User"}
                                                        className="w-8 h-8 rounded-lg object-cover"
                                                    />
                                                ) : (
                                                    <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-[#4ecdc4] to-[#a855f7] flex items-center justify-center">
                                                        <User className="w-4 h-4 text-white" />
                                                    </div>
                                                )}
                                                <div>
                                                    <p className="text-sm font-medium text-white">{session.user.name}</p>
                                                    <p className="text-xs text-[#71717a]">{session.user.email}</p>
                                                </div>
                                            </div>
                                            <button
                                                onClick={() => {
                                                    setMobileOpen(false);
                                                    signOut({ callbackUrl: "/" });
                                                }}
                                                className="flex items-center gap-3 px-4 py-2.5 w-full text-[#ef4444] hover:bg-[rgba(239,68,68,0.1)] rounded-xl transition-colors duration-200"
                                            >
                                                <LogOut className="w-4 h-4" />
                                                <span className="font-medium text-sm">Sign Out</span>
                                            </button>
                                        </div>
                                    ) : (
                                        <Link
                                            href="/auth/signin"
                                            onClick={() => setMobileOpen(false)}
                                            className="flex items-center gap-3 px-4 py-2.5 text-[#4ecdc4] hover:bg-[rgba(78,205,196,0.04)] rounded-xl transition-colors duration-200"
                                        >
                                            <LogIn className="w-4 h-4" />
                                            <span className="font-medium text-sm">Sign In</span>
                                        </Link>
                                    )}
                                </motion.div>
                            </div>
                        </motion.div>
                    )}
                </AnimatePresence>
            </nav>
        </div>
    );
}
