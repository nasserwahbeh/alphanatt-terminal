"use client";

import { useSession, signIn } from "next-auth/react";
import { motion, AnimatePresence } from "framer-motion";
import { LineChart, Lock, Sparkles, Check, ExternalLink } from "lucide-react";
import Link from "next/link";

interface AuthGateProps {
    children: React.ReactNode;
    accessLevel: "free" | "premium";
}

// X (Twitter) Icon
const XIcon = ({ className }: { className?: string }) => (
    <svg viewBox="0 0 24 24" className={className} fill="currentColor">
        <path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z" />
    </svg>
);

export default function AuthGate({ children, accessLevel }: AuthGateProps) {
    const { data: session, status } = useSession();
    const isLoading = status === "loading";

    // Check for premium status from the user's database record
    // Premium users have isPremium flag set in their user record via the auth adapter
    const isPremium = (session?.user as { isPremium?: boolean } | undefined)?.isPremium ?? false;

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
        <div className="relative min-h-screen">
            {/* Blurred Content Behind */}
            <div className="filter blur-md pointer-events-none select-none opacity-50">
                {children}
            </div>

            {/* Overlay */}
            <AnimatePresence>
                <motion.div
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    exit={{ opacity: 0 }}
                    className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm"
                >
                    {/* Modal */}
                    <motion.div
                        initial={{ opacity: 0, scale: 0.9, y: 20 }}
                        animate={{ opacity: 1, scale: 1, y: 0 }}
                        transition={{ type: "spring", bounce: 0.3, duration: 0.6 }}
                        className="relative w-full max-w-lg mx-4"
                    >
                        {showLoginModal && <LoginModal accessLevel={accessLevel} />}
                        {showPremiumModal && <PremiumModal />}
                    </motion.div>
                </motion.div>
            </AnimatePresence>
        </div>
    );
}

function LoginModal({ accessLevel }: { accessLevel: "free" | "premium" }) {
    const isPremiumPage = accessLevel === "premium";

    return (
        <div className="bg-[rgba(10,10,10,0.95)] border border-[rgba(255,255,255,0.08)] rounded-3xl overflow-hidden shadow-2xl backdrop-blur-xl">
            {/* Glow effect */}
            <div className="absolute top-0 left-1/2 -translate-x-1/2 w-64 h-32 bg-[#ff6a00] rounded-full blur-[100px] opacity-20 -translate-y-1/2" />

            <div className="relative p-8 md:p-10">
                {/* Icon */}
                <div className="flex justify-center mb-6">
                    <motion.div
                        className="w-16 h-16 rounded-2xl bg-gradient-to-br from-[#ff6a00]/20 to-[#ff2df7]/20 border border-[#ff6a00]/30 flex items-center justify-center"
                        animate={{ rotate: [0, 5, -5, 0] }}
                        transition={{ duration: 4, repeat: Infinity }}
                    >
                        <LineChart className="w-8 h-8 text-[#ff6a00]" />
                    </motion.div>
                </div>

                {/* Title */}
                <h2 className="text-2xl md:text-3xl font-bold text-white text-center mb-2">
                    Sign Up to View
                </h2>
                <p className="text-[#888888] text-center mb-8">
                    {isPremiumPage ? (
                        <>Access <span className="text-[#ff2df7] font-medium">premium analytics</span> and institutional-grade signals</>
                    ) : (
                        <>Access <span className="text-[#ff6a00] font-medium">free charts</span> and market analytics</>
                    )}
                </p>

                {/* Benefits */}
                <div className="bg-[rgba(255,106,0,0.04)] border border-[rgba(255,106,0,0.1)] rounded-2xl p-5 mb-8">
                    <div className="flex items-center gap-2 mb-4">
                        <Sparkles className="w-4 h-4 text-[#ff6a00]" />
                        <span className="text-sm font-semibold text-[#ff6a00]">Free Account Benefits</span>
                    </div>
                    <div className="grid grid-cols-2 gap-3">
                        {[
                            "Professional charts & analytics",
                            "On-chain metrics",
                            "Seasonality analysis",
                            "Liquidation data",
                            "IV Heatmaps",
                            "No credit card required",
                        ].map((benefit, i) => (
                            <div key={i} className="flex items-start gap-2">
                                <Check className="w-4 h-4 text-[#ff6a00] mt-0.5 flex-shrink-0" />
                                <span className="text-xs text-[#888888]">{benefit}</span>
                            </div>
                        ))}
                    </div>
                </div>

                {/* Buttons */}
                <div className="flex flex-col sm:flex-row gap-3">
                    <motion.button
                        onClick={() => signIn(undefined, { callbackUrl: window.location.href })}
                        className="flex-1 py-3.5 px-6 rounded-xl bg-gradient-to-r from-[#ff6a00] to-[#ff8534] text-black font-semibold text-sm hover:shadow-[0_0_30px_rgba(255,106,0,0.4)] transition-all duration-300"
                        whileHover={{ scale: 1.02 }}
                        whileTap={{ scale: 0.98 }}
                    >
                        Create Free Account
                    </motion.button>
                    <motion.button
                        onClick={() => signIn(undefined, { callbackUrl: window.location.href })}
                        className="flex-1 py-3.5 px-6 rounded-xl bg-white/5 border border-white/10 text-white font-semibold text-sm hover:bg-white/10 transition-all duration-300"
                        whileHover={{ scale: 1.02 }}
                        whileTap={{ scale: 0.98 }}
                    >
                        Sign In
                    </motion.button>
                </div>

                {/* Footer text */}
                <p className="text-xs text-[#666666] text-center mt-6">
                    Join 1,000+ analysts • 100% free • No spam
                </p>
            </div>
        </div>
    );
}

function PremiumModal() {
    return (
        <div className="bg-[rgba(10,10,10,0.95)] border border-[rgba(255,45,247,0.15)] rounded-3xl overflow-hidden shadow-2xl backdrop-blur-xl">
            {/* Premium glow effect */}
            <div className="absolute top-0 left-1/2 -translate-x-1/2 w-64 h-32 bg-[#ff2df7] rounded-full blur-[100px] opacity-25 -translate-y-1/2" />

            <div className="relative p-8 md:p-10">
                {/* Icon */}
                <div className="flex justify-center mb-6">
                    <motion.div
                        className="w-16 h-16 rounded-2xl bg-gradient-to-br from-[#ff2df7]/20 to-[#00f0ff]/20 border border-[#ff2df7]/30 flex items-center justify-center"
                        animate={{ scale: [1, 1.05, 1] }}
                        transition={{ duration: 3, repeat: Infinity }}
                    >
                        <Lock className="w-8 h-8 text-[#ff2df7]" />
                    </motion.div>
                </div>

                {/* Title */}
                <h2 className="text-2xl md:text-3xl font-bold text-white text-center mb-2">
                    Premium Access Required
                </h2>
                <p className="text-[#888888] text-center mb-8">
                    Unlock <span className="text-[#ff2df7] font-medium">institutional-grade signals</span> and advanced analytics
                </p>

                {/* Premium Benefits */}
                <div className="bg-[rgba(255,45,247,0.04)] border border-[rgba(255,45,247,0.15)] rounded-2xl p-5 mb-8">
                    <div className="flex items-center gap-2 mb-4">
                        <Sparkles className="w-4 h-4 text-[#ff2df7]" />
                        <span className="text-sm font-semibold text-[#ff2df7]">Premium Benefits</span>
                    </div>
                    <div className="grid grid-cols-1 gap-3">
                        {[
                            "EMRS Live Trading Signals",
                            "Machine Learning DCA Optimizer",
                            "Composite Fair Value Models",
                            "Priority support & updates",
                        ].map((benefit, i) => (
                            <div key={i} className="flex items-start gap-2">
                                <Check className="w-4 h-4 text-[#ff2df7] mt-0.5 flex-shrink-0" />
                                <span className="text-sm text-[#888888]">{benefit}</span>
                            </div>
                        ))}
                    </div>
                </div>

                {/* CTA */}
                <motion.a
                    href="https://x.com/AlphaNatt"
                    target="_blank"
                    rel="noopener noreferrer"
                    className="flex items-center justify-center gap-3 w-full py-4 px-6 rounded-xl bg-gradient-to-r from-[#ff2df7] to-[#00f0ff] text-white font-semibold text-sm hover:shadow-[0_0_30px_rgba(255,45,247,0.4)] transition-all duration-300"
                    whileHover={{ scale: 1.02 }}
                    whileTap={{ scale: 0.98 }}
                >
                    <XIcon className="w-5 h-5" />
                    <span>DM @AlphaNatt for Premium Access</span>
                    <ExternalLink className="w-4 h-4" />
                </motion.a>

                {/* Back link */}
                <div className="text-center mt-6">
                    <Link href="/charts" className="text-sm text-[#888888] hover:text-[#ff6a00] transition-colors">
                        ← Back to free charts
                    </Link>
                </div>
            </div>
        </div>
    );
}
