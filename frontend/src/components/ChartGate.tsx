"use client";

import { useSession, signIn } from "next-auth/react";
import { motion, AnimatePresence } from "framer-motion";
import { LineChart, Lock, Sparkles, Check, ExternalLink } from "lucide-react";
import Link from "next/link";

interface ChartGateProps {
    children: React.ReactNode;
    accessLevel: "free" | "premium";
    chartName?: string;
}

// X (Twitter) Icon
const XIcon = ({ className }: { className?: string }) => (
    <svg viewBox="0 0 24 24" className={className} fill="currentColor">
        <path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z" />
    </svg>
);

export default function ChartGate({ children, accessLevel, chartName }: ChartGateProps) {
    const { data: session, status } = useSession();
    const isLoading = status === "loading";

    // Check actual premium status from session (set by auth.ts callback)
    const isPremium = (session?.user as any)?.isPremium ?? false;

    // Determine if access should be granted
    const hasAccess = (() => {
        if (isLoading) return true; // Don't show gate while loading
        if (!session) return false; // Not logged in
        if (accessLevel === "free") return true; // Free tier just needs login
        if (accessLevel === "premium") return isPremium; // Premium needs premium status
        return false;
    })();

    // If user has access, just render children
    if (hasAccess && !isLoading) {
        return <>{children}</>;
    }

    // Show loading state briefly
    if (isLoading) {
        return <>{children}</>;
    }

    // Determine which modal to show
    const showLoginModal = !session;
    const showPremiumModal = session && accessLevel === "premium" && !isPremium;

    return (
        <div className="relative w-full h-full">
            {/* Blurred Chart Content - only the chart is blurred */}
            <div className="filter blur-md pointer-events-none select-none">
                {children}
            </div>

            {/* Overlay - positioned over the chart area */}
            <AnimatePresence>
                <motion.div
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    exit={{ opacity: 0 }}
                    className="absolute inset-0 z-40 flex items-center justify-center bg-black/40 backdrop-blur-sm rounded-xl"
                >
                    {/* Modal */}
                    <motion.div
                        initial={{ opacity: 0, scale: 0.9, y: 20 }}
                        animate={{ opacity: 1, scale: 1, y: 0 }}
                        transition={{ type: "spring", bounce: 0.3, duration: 0.6 }}
                        className="relative w-full max-w-md mx-4"
                    >
                        {showLoginModal && <LoginModal accessLevel={accessLevel} chartName={chartName} />}
                        {showPremiumModal && <PremiumModal chartName={chartName} />}
                    </motion.div>
                </motion.div>
            </AnimatePresence>
        </div>
    );
}

function LoginModal({ accessLevel, chartName }: { accessLevel: "free" | "premium"; chartName?: string }) {
    const isPremiumPage = accessLevel === "premium";

    return (
        <div className="bg-[rgba(12,15,26,0.95)] border border-slate-700/50 rounded-2xl overflow-hidden shadow-2xl backdrop-blur-xl">
            {/* Glow effect */}
            <div className="absolute top-0 left-1/2 -translate-x-1/2 w-48 h-24 bg-amber-500 rounded-full blur-[80px] opacity-15 -translate-y-1/2" />

            <div className="relative p-6 md:p-8">
                {/* Icon */}
                <div className="flex justify-center mb-5">
                    <motion.div
                        className="w-14 h-14 rounded-xl bg-gradient-to-br from-amber-500/20 to-violet-500/20 border border-amber-500/30 flex items-center justify-center"
                        animate={{ rotate: [0, 5, -5, 0] }}
                        transition={{ duration: 4, repeat: Infinity }}
                    >
                        <LineChart className="w-7 h-7 text-amber-500" />
                    </motion.div>
                </div>

                {/* Title */}
                <h2 className="text-xl md:text-2xl font-bold text-white text-center mb-2">
                    Sign Up to View
                </h2>
                <p className="text-slate-400 text-center text-sm mb-6">
                    {chartName && <><span className="text-amber-500 font-medium">{chartName}</span> and </>}
                    {isPremiumPage ? (
                        <>many other <span className="text-violet-400 font-medium">premium</span> charts</>
                    ) : (
                        <>many other <span className="text-amber-500 font-medium">free</span> charts</>
                    )}
                </p>

                {/* Benefits */}
                <div className="bg-amber-500/5 border border-amber-500/15 rounded-xl p-4 mb-6">
                    <div className="flex items-center gap-2 mb-3">
                        <Sparkles className="w-3.5 h-3.5 text-amber-500" />
                        <span className="text-xs font-semibold text-amber-500">Free Account Benefits</span>
                    </div>
                    <div className="grid grid-cols-2 gap-2">
                        {[
                            "Free charts & indicators",
                            "Real-time crypto & economic data",
                            "Historical blockchain & market metrics",
                            "No credit card required",
                        ].map((benefit, i) => (
                            <div key={i} className="flex items-start gap-1.5">
                                <Check className="w-3.5 h-3.5 text-amber-500 mt-0.5 flex-shrink-0" />
                                <span className="text-[10px] text-slate-400">{benefit}</span>
                            </div>
                        ))}
                    </div>
                </div>

                {/* Buttons */}
                <div className="flex gap-3">
                    <motion.button
                        onClick={() => signIn(undefined, { callbackUrl: window.location.href })}
                        className="flex-1 py-3 px-4 rounded-lg bg-amber-500 text-slate-900 font-semibold text-sm hover:bg-amber-400 hover:shadow-[0_0_24px_rgba(245,158,11,0.3)] transition-all duration-300"
                        whileHover={{ scale: 1.02 }}
                        whileTap={{ scale: 0.98 }}
                    >
                        Create Free Account
                    </motion.button>
                    <motion.button
                        onClick={() => signIn(undefined, { callbackUrl: window.location.href })}
                        className="flex-1 py-3 px-4 rounded-lg bg-slate-800/50 border border-slate-700 text-white font-semibold text-sm hover:bg-slate-800 hover:border-slate-600 transition-all duration-300"
                        whileHover={{ scale: 1.02 }}
                        whileTap={{ scale: 0.98 }}
                    >
                        Sign In
                    </motion.button>
                </div>

                {/* Footer text */}
                <p className="text-[10px] text-slate-500 text-center mt-4">
                    Join our community of analysts • 100% free • No spam
                </p>
            </div>
        </div>
    );
}

function PremiumModal({ chartName }: { chartName?: string }) {
    return (
        <div className="bg-[rgba(12,15,26,0.95)] border border-violet-500/20 rounded-2xl overflow-hidden shadow-2xl backdrop-blur-xl">
            {/* Premium glow effect */}
            <div className="absolute top-0 left-1/2 -translate-x-1/2 w-48 h-24 bg-violet-500 rounded-full blur-[80px] opacity-20 -translate-y-1/2" />

            <div className="relative p-6 md:p-8">
                {/* Icon */}
                <div className="flex justify-center mb-5">
                    <motion.div
                        className="w-14 h-14 rounded-xl bg-gradient-to-br from-violet-500/20 to-cyan-500/20 border border-violet-500/30 flex items-center justify-center"
                        animate={{ scale: [1, 1.05, 1] }}
                        transition={{ duration: 3, repeat: Infinity }}
                    >
                        <Lock className="w-7 h-7 text-violet-400" />
                    </motion.div>
                </div>

                {/* Title */}
                <h2 className="text-xl md:text-2xl font-bold text-white text-center mb-2">
                    Premium Access Required
                </h2>
                <p className="text-slate-400 text-center text-sm mb-6">
                    {chartName && <><span className="text-violet-400 font-medium">{chartName}</span> requires </>}
                    <span className="text-violet-400 font-medium">premium</span> subscription
                </p>

                {/* Premium Benefits */}
                <div className="bg-violet-500/5 border border-violet-500/15 rounded-xl p-4 mb-6">
                    <div className="flex items-center gap-2 mb-3">
                        <Sparkles className="w-3.5 h-3.5 text-violet-400" />
                        <span className="text-xs font-semibold text-violet-400">Premium Benefits</span>
                    </div>
                    <div className="space-y-2">
                        {[
                            "EMRS Live Trading Signals",
                            "Machine Learning DCA Optimizer",
                            "Composite Fair Value Models",
                            "Priority support & updates",
                        ].map((benefit, i) => (
                            <div key={i} className="flex items-start gap-2">
                                <Check className="w-3.5 h-3.5 text-violet-400 mt-0.5 flex-shrink-0" />
                                <span className="text-xs text-slate-400">{benefit}</span>
                            </div>
                        ))}
                    </div>
                </div>

                {/* CTA */}
                <motion.a
                    href="https://x.com/AlphaNatt"
                    target="_blank"
                    rel="noopener noreferrer"
                    className="flex items-center justify-center gap-2 w-full py-3 px-4 rounded-lg bg-gradient-to-r from-violet-500 to-cyan-500 text-white font-semibold text-sm hover:shadow-[0_0_24px_rgba(139,92,246,0.3)] transition-all duration-300"
                    whileHover={{ scale: 1.02 }}
                    whileTap={{ scale: 0.98 }}
                >
                    <XIcon className="w-4 h-4" />
                    <span>DM @AlphaNatt for Premium</span>
                    <ExternalLink className="w-3.5 h-3.5" />
                </motion.a>

                {/* Back link */}
                <div className="text-center mt-4">
                    <Link href="/charts" className="text-xs text-slate-400 hover:text-amber-500 transition-colors">
                        ← Back to free charts
                    </Link>
                </div>
            </div>
        </div>
    );
}
