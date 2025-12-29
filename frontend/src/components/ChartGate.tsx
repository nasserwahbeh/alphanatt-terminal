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
        <div className="bg-[#0a0a0f]/95 border border-[rgba(255,255,255,0.1)] rounded-2xl overflow-hidden shadow-2xl backdrop-blur-xl">
            {/* Glow effect */}
            <div className="absolute top-0 left-1/2 -translate-x-1/2 w-48 h-24 bg-[#4ecdc4] rounded-full blur-[80px] opacity-20 -translate-y-1/2" />

            <div className="relative p-6 md:p-8">
                {/* Icon */}
                <div className="flex justify-center mb-5">
                    <motion.div
                        className="w-14 h-14 rounded-xl bg-gradient-to-br from-[#4ecdc4]/20 to-[#a855f7]/20 border border-[#4ecdc4]/30 flex items-center justify-center"
                        animate={{ rotate: [0, 5, -5, 0] }}
                        transition={{ duration: 4, repeat: Infinity }}
                    >
                        <LineChart className="w-7 h-7 text-[#4ecdc4]" />
                    </motion.div>
                </div>

                {/* Title */}
                <h2 className="text-xl md:text-2xl font-bold text-white text-center mb-2">
                    Sign Up to View
                </h2>
                <p className="text-[#71717a] text-center text-sm mb-6">
                    {chartName && <><span className="text-[#4ecdc4] font-medium">{chartName}</span> and </>}
                    {isPremiumPage ? (
                        <>200+ other <span className="text-[#a855f7] font-medium">premium</span> charts</>
                    ) : (
                        <>200+ other <span className="text-[#4ecdc4] font-medium">free</span> charts</>
                    )}
                </p>

                {/* Benefits */}
                <div className="bg-[rgba(78,205,196,0.04)] border border-[rgba(78,205,196,0.1)] rounded-xl p-4 mb-6">
                    <div className="flex items-center gap-2 mb-3">
                        <Sparkles className="w-3.5 h-3.5 text-[#4ecdc4]" />
                        <span className="text-xs font-semibold text-[#4ecdc4]">Free Account Benefits</span>
                    </div>
                    <div className="grid grid-cols-2 gap-2">
                        {[
                            "200+ free charts & indicators",
                            "Real-time crypto & economic data",
                            "Historical blockchain & market metrics",
                            "Save unlimited favorites",
                            "Export & share charts",
                            "No credit card required",
                        ].map((benefit, i) => (
                            <div key={i} className="flex items-start gap-1.5">
                                <Check className="w-3.5 h-3.5 text-[#4ecdc4] mt-0.5 flex-shrink-0" />
                                <span className="text-[10px] text-[#a1a1aa]">{benefit}</span>
                            </div>
                        ))}
                    </div>
                </div>

                {/* Buttons */}
                <div className="flex gap-3">
                    <motion.button
                        onClick={() => signIn(undefined, { callbackUrl: window.location.href })}
                        className="flex-1 py-3 px-4 rounded-lg bg-gradient-to-r from-[#4ecdc4] to-[#22d3ee] text-black font-semibold text-sm hover:shadow-[0_0_30px_rgba(78,205,196,0.4)] transition-all duration-300"
                        whileHover={{ scale: 1.02 }}
                        whileTap={{ scale: 0.98 }}
                    >
                        Create Free Account
                    </motion.button>
                    <motion.button
                        onClick={() => signIn(undefined, { callbackUrl: window.location.href })}
                        className="flex-1 py-3 px-4 rounded-lg bg-white/5 border border-white/10 text-white font-semibold text-sm hover:bg-white/10 transition-all duration-300"
                        whileHover={{ scale: 1.02 }}
                        whileTap={{ scale: 0.98 }}
                    >
                        Sign In
                    </motion.button>
                </div>

                {/* Footer text */}
                <p className="text-[10px] text-[#52525b] text-center mt-4">
                    Join 1,000+ analysts • 100% free • No spam
                </p>
            </div>
        </div>
    );
}

function PremiumModal({ chartName }: { chartName?: string }) {
    return (
        <div className="bg-[#0a0a0f]/95 border border-[rgba(168,85,247,0.2)] rounded-2xl overflow-hidden shadow-2xl backdrop-blur-xl">
            {/* Premium glow effect */}
            <div className="absolute top-0 left-1/2 -translate-x-1/2 w-48 h-24 bg-[#a855f7] rounded-full blur-[80px] opacity-25 -translate-y-1/2" />

            <div className="relative p-6 md:p-8">
                {/* Icon */}
                <div className="flex justify-center mb-5">
                    <motion.div
                        className="w-14 h-14 rounded-xl bg-gradient-to-br from-[#a855f7]/20 to-[#f472b6]/20 border border-[#a855f7]/30 flex items-center justify-center"
                        animate={{ scale: [1, 1.05, 1] }}
                        transition={{ duration: 3, repeat: Infinity }}
                    >
                        <Lock className="w-7 h-7 text-[#a855f7]" />
                    </motion.div>
                </div>

                {/* Title */}
                <h2 className="text-xl md:text-2xl font-bold text-white text-center mb-2">
                    Premium Access Required
                </h2>
                <p className="text-[#71717a] text-center text-sm mb-6">
                    {chartName && <><span className="text-[#a855f7] font-medium">{chartName}</span> requires </>}
                    <span className="text-[#a855f7] font-medium">premium</span> subscription
                </p>

                {/* Premium Benefits */}
                <div className="bg-[rgba(168,85,247,0.04)] border border-[rgba(168,85,247,0.15)] rounded-xl p-4 mb-6">
                    <div className="flex items-center gap-2 mb-3">
                        <Sparkles className="w-3.5 h-3.5 text-[#a855f7]" />
                        <span className="text-xs font-semibold text-[#a855f7]">Premium Benefits</span>
                    </div>
                    <div className="space-y-2">
                        {[
                            "EMRS Live Trading Signals",
                            "Machine Learning DCA Optimizer",
                            "Composite Fair Value Models",
                            "Priority support & updates",
                        ].map((benefit, i) => (
                            <div key={i} className="flex items-start gap-2">
                                <Check className="w-3.5 h-3.5 text-[#a855f7] mt-0.5 flex-shrink-0" />
                                <span className="text-xs text-[#a1a1aa]">{benefit}</span>
                            </div>
                        ))}
                    </div>
                </div>

                {/* CTA */}
                <motion.a
                    href="https://x.com/AlphaNatt"
                    target="_blank"
                    rel="noopener noreferrer"
                    className="flex items-center justify-center gap-2 w-full py-3 px-4 rounded-lg bg-gradient-to-r from-[#a855f7] to-[#f472b6] text-white font-semibold text-sm hover:shadow-[0_0_30px_rgba(168,85,247,0.4)] transition-all duration-300"
                    whileHover={{ scale: 1.02 }}
                    whileTap={{ scale: 0.98 }}
                >
                    <XIcon className="w-4 h-4" />
                    <span>DM @AlphaNatt for Premium</span>
                    <ExternalLink className="w-3.5 h-3.5" />
                </motion.a>

                {/* Back link */}
                <div className="text-center mt-4">
                    <Link href="/charts" className="text-xs text-[#71717a] hover:text-[#4ecdc4] transition-colors">
                        ← Back to free charts
                    </Link>
                </div>
            </div>
        </div>
    );
}
