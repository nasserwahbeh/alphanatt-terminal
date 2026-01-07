"use client";

import Link from "next/link";
import Image from "next/image";
import { usePathname } from "next/navigation";
import { useState, useEffect, useRef } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { useSession, signOut } from "next-auth/react";
import {
    Menu,
    X,
    LogIn,
    LogOut,
    User,
    ChevronDown,
    Settings,
    Crown,
} from "lucide-react";

// Regular nav items (no dropdowns)
const navItems = [
    { name: "Home", href: "/", premium: false },
    { name: "Indicators", href: "/indicators", premium: false },
    { name: "DCA", href: "/dca", premium: true },
    { name: "EMRS", href: "/emrs", premium: true },
    { name: "Fair Value", href: "/composite-fair-value", premium: true },
    { name: "Pricing", href: "/pricing", premium: false },
];

// Charts dropdown sub-items
const chartsSubItems = [
    { name: "Price Charts", href: "/charts", premium: false },
    { name: "Whale Tracker", href: "/whale-tracker", premium: false },
    { name: "Smart Money", href: "/smart-money", premium: false },
    { name: "NFT Analytics", href: "/nft-analytics", premium: false },
];


export default function Navbar() {
    const pathname = usePathname();
    const [scrolled, setScrolled] = useState(false);
    const [mobileOpen, setMobileOpen] = useState(false);
    const [userMenuOpen, setUserMenuOpen] = useState(false);
    const [chartsMenuOpen, setChartsMenuOpen] = useState(false);
    const userMenuRef = useRef<HTMLDivElement>(null);
    const chartsMenuRef = useRef<HTMLDivElement>(null);
    const { data: session, status } = useSession();

    // Check if any charts sub-item is active
    const isChartsActive = chartsSubItems.some(item => pathname === item.href);

    useEffect(() => {
        const handleScroll = () => {
            setScrolled(window.scrollY > 20);
        };
        window.addEventListener("scroll", handleScroll);
        return () => window.removeEventListener("scroll", handleScroll);
    }, []);

    // Close menus when clicking outside
    useEffect(() => {
        const handleClickOutside = (event: MouseEvent) => {
            if (userMenuRef.current && !userMenuRef.current.contains(event.target as Node)) {
                setUserMenuOpen(false);
            }
            if (chartsMenuRef.current && !chartsMenuRef.current.contains(event.target as Node)) {
                setChartsMenuOpen(false);
            }
        };
        document.addEventListener("mousedown", handleClickOutside);
        return () => document.removeEventListener("mousedown", handleClickOutside);
    }, []);

    return (
        <div className={`navbar-wrapper ${scrolled ? "navbar-wrapper-scrolled" : ""}`}>
            <nav className={`navbar ${scrolled ? "navbar-scrolled" : ""}`}>
                <div className="flex items-center justify-between">
                    {/* Logo - Kiyotaka style simple white */}
                    <Link href="/" className="flex items-center gap-2.5 group">
                        <motion.div
                            className="relative"
                            whileHover={{ scale: 1.05 }}
                            whileTap={{ scale: 0.95 }}
                        >
                            {/* Simple white diamond/crystal symbol */}
                            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" className="text-white">
                                <path d="M12 2L22 12L12 22L2 12L12 2Z" fill="currentColor" fillOpacity="0.9"/>
                                <path d="M12 6L18 12L12 18L6 12L12 6Z" fill="currentColor" fillOpacity="0.3"/>
                            </svg>
                        </motion.div>
                        <span className="text-[15px] font-medium tracking-wide text-white">
                            AlphaNatt
                        </span>
                    </Link>

                    {/* Desktop Navigation - No icons, bigger text, more spacing */}
                    <div className="hidden md:flex items-center gap-2">
                        {/* Home link */}
                        <Link
                            href="/"
                            className={`nav-link ${pathname === "/" ? "nav-link-active" : ""}`}
                        >
                            Home
                        </Link>

                        {/* Charts dropdown */}
                        <div className="relative" ref={chartsMenuRef}>
                            <button
                                onClick={() => setChartsMenuOpen(!chartsMenuOpen)}
                                className={`nav-link flex items-center gap-1 ${isChartsActive ? "nav-link-active" : ""}`}
                            >
                                Charts
                                <ChevronDown className={`w-3 h-3 transition-transform duration-200 ${chartsMenuOpen ? "rotate-180" : ""}`} />
                            </button>

                            <AnimatePresence>
                                {chartsMenuOpen && (
                                    <motion.div
                                        initial={{ opacity: 0, y: 8, scale: 0.95 }}
                                        animate={{ opacity: 1, y: 0, scale: 1 }}
                                        exit={{ opacity: 0, y: 8, scale: 0.95 }}
                                        transition={{ duration: 0.15 }}
                                        className="absolute left-0 mt-2 w-48 py-2 bg-slate-900 border border-slate-700 rounded-lg shadow-xl z-50"
                                    >
                                        {chartsSubItems.map((item) => (
                                            <Link
                                                key={item.name}
                                                href={item.href}
                                                onClick={() => setChartsMenuOpen(false)}
                                                className={`block px-4 py-2.5 text-sm transition-colors duration-200 ${
                                                    pathname === item.href
                                                        ? "text-[#95d5b2] bg-[rgba(149,213,178,0.1)]"
                                                        : "text-slate-300 hover:bg-slate-800 hover:text-white"
                                                }`}
                                            >
                                                <span className="flex items-center gap-2">
                                                    {item.name}
                                                    {item.premium && <Crown className="w-3 h-3 text-[#4ecdc4]" />}
                                                </span>
                                            </Link>
                                        ))}
                                    </motion.div>
                                )}
                            </AnimatePresence>
                        </div>

                        {/* Rest of nav items (excluding Home which is already rendered) */}
                        {navItems.filter(item => item.name !== "Home").map((item) => {
                            const isActive = pathname === item.href;
                            return (
                                <Link
                                    key={item.name}
                                    href={item.href}
                                    className={`nav-link ${isActive ? "nav-link-active" : ""}`}
                                >
                                    <span className="flex items-center gap-1">
                                        {item.name}
                                        {item.premium && <Crown className="w-3 h-3 text-[#4ecdc4] drop-shadow-[0_0_4px_rgba(78,205,196,0.6)]" />}
                                    </span>
                                </Link>
                            );
                        })}
                    </div>

                    {/* Right Side: Auth */}
                    <div className="hidden lg:flex items-center gap-3">
                        {/* Auth Section */}
                        {status === "loading" ? (
                            <div className="w-8 h-8 rounded-lg bg-slate-800 animate-pulse" />
                        ) : session?.user ? (
                            // Logged in - Upgrade button + User Menu
                            <>
                            {/* Upgrade Button - show for free users */}
                            {!((session.user as any)?.isPremium) && (
                                <Link href="https://whop.com/checkout/plan_zREqzUE0FGuSf" target="_blank">
                                    <motion.button
                                        className="flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium text-white bg-gradient-to-r from-[#4ecdc4] to-[#a855f7] rounded-lg hover:opacity-90 transition-all duration-200"
                                        whileHover={{ scale: 1.02 }}
                                        whileTap={{ scale: 0.98 }}
                                    >
                                        <Crown className="w-3.5 h-3.5" />
                                        <span>Upgrade to Premium</span>
                                    </motion.button>
                                </Link>
                            )}
                            <div className="relative" ref={userMenuRef}>
                                <motion.button
                                    onClick={() => setUserMenuOpen(!userMenuOpen)}
                                    className="flex items-center gap-2 px-2 py-1.5 rounded-lg bg-slate-800/50 border border-slate-700 hover:border-slate-600 transition-all duration-200"
                                    whileHover={{ scale: 1.01 }}
                                    whileTap={{ scale: 0.99 }}
                                >
                                    {session.user.image ? (
                                        <Image
                                            src={session.user.image}
                                            alt={session.user.name || "User"}
                                            width={28}
                                            height={28}
                                            className="w-7 h-7 rounded-md object-cover"
                                        />
                                    ) : (
                                        <div className="w-7 h-7 rounded-md bg-gradient-to-br from-violet-500 to-cyan-500 flex items-center justify-center">
                                            <User className="w-4 h-4 text-white" />
                                        </div>
                                    )}
                                    <ChevronDown className={`w-3 h-3 text-slate-400 transition-transform duration-200 ${userMenuOpen ? "rotate-180" : ""}`} />
                                </motion.button>

                                {/* Dropdown Menu */}
                                <AnimatePresence>
                                    {userMenuOpen && (
                                        <motion.div
                                            initial={{ opacity: 0, y: 8, scale: 0.95 }}
                                            animate={{ opacity: 1, y: 0, scale: 1 }}
                                            exit={{ opacity: 0, y: 8, scale: 0.95 }}
                                            transition={{ duration: 0.15 }}
                                            className="absolute right-0 mt-2 w-56 py-2 bg-slate-900 border border-slate-700 rounded-lg shadow-xl z-50"
                                        >
                                            <div className="px-4 py-2 border-b border-slate-800">
                                                <p className="text-sm font-medium text-slate-100 truncate">
                                                    {session.user.name}
                                                </p>
                                                <p className="text-xs text-slate-500 truncate">
                                                    {session.user.email}
                                                </p>
                                            </div>
                                            <Link
                                                href="/account"
                                                onClick={() => setUserMenuOpen(false)}
                                                className="w-full flex items-center gap-3 px-4 py-2.5 text-sm text-slate-300 hover:bg-slate-800 transition-colors duration-200"
                                            >
                                                <Settings className="w-4 h-4" />
                                                <span>My Account</span>
                                            </Link>
                                            <button
                                                onClick={() => {
                                                    setUserMenuOpen(false);
                                                    signOut({ callbackUrl: "/" });
                                                }}
                                                className="w-full flex items-center gap-3 px-4 py-2.5 text-sm text-red-400 hover:bg-red-500/10 transition-colors duration-200"
                                            >
                                                <LogOut className="w-4 h-4" />
                                                <span>Sign Out</span>
                                            </button>
                                        </motion.div>
                                    )}
                                </AnimatePresence>
                            </div>
                            </>
                        ) : (
                            // Not logged in - Sign In + Sign Up Buttons
                            <div className="flex items-center gap-2">
                                <Link href="/auth/signin">
                                    <motion.button
                                        className="flex items-center gap-2 px-4 py-2 text-sm font-medium text-slate-300 bg-slate-800/50 border border-slate-700 rounded-lg hover:text-white hover:border-slate-600 transition-all duration-200"
                                        whileHover={{ scale: 1.02 }}
                                        whileTap={{ scale: 0.98 }}
                                    >
                                        <LogIn className="w-3.5 h-3.5" />
                                        <span>Sign In</span>
                                    </motion.button>
                                </Link>
                                <Link href="/auth/signup">
                                    <motion.button
                                        className="flex items-center gap-2 px-4 py-2 text-sm font-medium text-white bg-gradient-to-r from-violet-600 to-cyan-600 rounded-lg hover:from-violet-500 hover:to-cyan-500 transition-all duration-200"
                                        whileHover={{ scale: 1.02 }}
                                        whileTap={{ scale: 0.98 }}
                                    >
                                        <span>Sign Up</span>
                                    </motion.button>
                                </Link>
                            </div>
                        )}
                    </div>

                    {/* Mobile Menu Button */}
                    <motion.button
                        className="md:hidden p-2 text-slate-400 hover:text-slate-200 transition-colors duration-200"
                        onClick={() => setMobileOpen(!mobileOpen)}
                        whileTap={{ scale: 0.95 }}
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
                            transition={{ duration: 0.2 }}
                            className="md:hidden overflow-hidden mt-4 -mx-6 px-6 py-4 bg-[rgba(10,10,15,0.95)] backdrop-blur-xl rounded-lg border border-slate-800/50"
                        >
                            <div className="space-y-1">
                                {/* Home */}
                                <motion.div
                                    initial={{ opacity: 0, x: -20 }}
                                    animate={{ opacity: 1, x: 0 }}
                                    transition={{ delay: 0, duration: 0.2 }}
                                >
                                    <Link
                                        href="/"
                                        onClick={() => setMobileOpen(false)}
                                        className={`block px-4 py-3 rounded-lg transition-all duration-200 font-medium ${pathname === "/"
                                            ? "bg-[rgba(149,213,178,0.1)] text-[#95d5b2] border border-[rgba(149,213,178,0.2)]"
                                            : "text-white/70 hover:text-white hover:bg-white/5"
                                        }`}
                                    >
                                        Home
                                    </Link>
                                </motion.div>

                                {/* Charts Section */}
                                <motion.div
                                    initial={{ opacity: 0, x: -20 }}
                                    animate={{ opacity: 1, x: 0 }}
                                    transition={{ delay: 0.05, duration: 0.2 }}
                                >
                                    <div className={`px-4 py-3 rounded-lg font-medium ${isChartsActive ? "text-[#95d5b2]" : "text-white/70"}`}>
                                        Charts
                                    </div>
                                    <div className="ml-4 space-y-1">
                                        {chartsSubItems.map((item, idx) => {
                                            const isActive = pathname === item.href;
                                            return (
                                                <Link
                                                    key={item.name}
                                                    href={item.href}
                                                    onClick={() => setMobileOpen(false)}
                                                    className={`block px-4 py-2.5 rounded-lg transition-all duration-200 text-sm ${isActive
                                                        ? "bg-[rgba(149,213,178,0.1)] text-[#95d5b2] border border-[rgba(149,213,178,0.2)]"
                                                        : "text-white/60 hover:text-white hover:bg-white/5"
                                                    }`}
                                                >
                                                    <span className="flex items-center gap-1.5">
                                                        {item.name}
                                                        {item.premium && <Crown className="w-3 h-3 text-[#4ecdc4]" />}
                                                    </span>
                                                </Link>
                                            );
                                        })}
                                    </div>
                                </motion.div>

                                {/* Rest of nav items */}
                                {navItems.filter(item => item.name !== "Home").map((item, index) => {
                                    const isActive = pathname === item.href;
                                    return (
                                        <motion.div
                                            key={item.name}
                                            initial={{ opacity: 0, x: -20 }}
                                            animate={{ opacity: 1, x: 0 }}
                                            transition={{ delay: (index + 2) * 0.05, duration: 0.2 }}
                                        >
                                            <Link
                                                href={item.href}
                                                onClick={() => setMobileOpen(false)}
                                                className={`block px-4 py-3 rounded-lg transition-all duration-200 font-medium ${isActive
                                                    ? "bg-[rgba(149,213,178,0.1)] text-[#95d5b2] border border-[rgba(149,213,178,0.2)]"
                                                    : "text-white/70 hover:text-white hover:bg-white/5"
                                                    }`}
                                            >
                                                <span className="flex items-center gap-1.5">
                                                    {item.name}
                                                    {item.premium && <Crown className="w-3.5 h-3.5 text-[#4ecdc4] drop-shadow-[0_0_4px_rgba(78,205,196,0.6)]" />}
                                                </span>
                                            </Link>
                                        </motion.div>
                                    );
                                })}

                                {/* Mobile Auth */}
                                <motion.div
                                    initial={{ opacity: 0, x: -20 }}
                                    animate={{ opacity: 1, x: 0 }}
                                    transition={{ delay: navItems.length * 0.05, duration: 0.2 }}
                                    className="pt-2 border-t border-slate-800"
                                >
                                    {session?.user ? (
                                        <div className="space-y-2">
                                            <div className="flex items-center gap-3 px-4 py-2">
                                                {session.user.image ? (
                                                    <Image
                                                        src={session.user.image}
                                                        alt={session.user.name || "User"}
                                                        width={32}
                                                        height={32}
                                                        className="w-8 h-8 rounded-lg object-cover"
                                                    />
                                                ) : (
                                                    <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-violet-500 to-cyan-500 flex items-center justify-center">
                                                        <User className="w-4 h-4 text-white" />
                                                    </div>
                                                )}
                                                <div>
                                                    <p className="text-sm font-medium text-slate-100">{session.user.name}</p>
                                                    <p className="text-xs text-slate-500">{session.user.email}</p>
                                                </div>
                                            </div>
                                            {/* Upgrade Button - show for free users */}
                                            {!((session.user as any)?.isPremium) && (
                                                <Link
                                                    href="https://whop.com/checkout/plan_zREqzUE0FGuSf"
                                                    target="_blank"
                                                    onClick={() => setMobileOpen(false)}
                                                    className="flex items-center gap-3 px-4 py-2.5 text-white bg-gradient-to-r from-[#4ecdc4] to-[#a855f7] rounded-lg transition-colors duration-200 mx-2"
                                                >
                                                    <Crown className="w-4 h-4" />
                                                    <span className="font-medium text-sm">Upgrade to Premium</span>
                                                </Link>
                                            )}
                                            <Link
                                                href="/account"
                                                onClick={() => setMobileOpen(false)}
                                                className="flex items-center gap-3 px-4 py-2.5 text-slate-300 hover:bg-white/5 rounded-lg transition-colors duration-200"
                                            >
                                                <Settings className="w-4 h-4" />
                                                <span className="font-medium text-sm">My Account</span>
                                            </Link>
                                            <button
                                                onClick={() => {
                                                    setMobileOpen(false);
                                                    signOut({ callbackUrl: "/" });
                                                }}
                                                className="flex items-center gap-3 px-4 py-2.5 w-full text-red-400 hover:bg-red-500/10 rounded-lg transition-colors duration-200"
                                            >
                                                <LogOut className="w-4 h-4" />
                                                <span className="font-medium text-sm">Sign Out</span>
                                            </button>
                                        </div>
                                    ) : (
                                        <div className="space-y-2">
                                            <Link
                                                href="/auth/signin"
                                                onClick={() => setMobileOpen(false)}
                                                className="flex items-center gap-3 px-4 py-2.5 text-slate-300 hover:bg-white/5 rounded-lg transition-colors duration-200"
                                            >
                                                <LogIn className="w-4 h-4" />
                                                <span className="font-medium text-sm">Sign In</span>
                                            </Link>
                                            <Link
                                                href="/auth/signup"
                                                onClick={() => setMobileOpen(false)}
                                                className="flex items-center gap-3 px-4 py-2.5 text-violet-400 hover:bg-violet-500/10 rounded-lg transition-colors duration-200"
                                            >
                                                <User className="w-4 h-4" />
                                                <span className="font-medium text-sm">Sign Up</span>
                                            </Link>
                                        </div>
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
