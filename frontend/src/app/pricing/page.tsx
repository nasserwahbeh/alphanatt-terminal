"use client";

import { Suspense } from "react";
import { useSession } from "next-auth/react";
import { useRouter, useSearchParams } from "next/navigation";
import { motion } from "framer-motion";
import { Check, Sparkles, Zap, Crown, Loader2, ExternalLink, X, Minus } from "lucide-react";
import Link from "next/link";

const WHOP_CHECKOUT_URL = process.env.NEXT_PUBLIC_WHOP_CHECKOUT_URL || "https://whop.com/checkout/plan_zREqzUE0FGuSf";

const freeTier = {
    name: "Free",
    price: "$0",
    description: "Access all charts and indicators",
    features: [
        "All charts & heatmaps",
        "All on-chain indicators",
        "Daily data updates",
    ],
};

const premiumTier = {
    name: "Premium",
    price: "$19.99",
    period: "/month",
    description: "Unlock quantitative trading systems",
    features: [
        "Everything in Free",
        "EMRS Quantitative System",
        "DCA Engine",
        "Fair Value Model",
        "AlphaNatt Suite Tools",
        "Priority support",
    ],
};

// Comparison table data
const comparisonFeatures = [
    { name: "All Charts & Heatmaps", free: true, premium: true },
    { name: "On-Chain Indicators", free: true, premium: true },
    { name: "Daily Data Updates", free: true, premium: true },
    { name: "EMRS Quantitative System", free: false, premium: true },
    { name: "DCA Engine", free: false, premium: true },
    { name: "Fair Value Model", free: false, premium: true },
    { name: "AlphaNatt Suite Tools", free: false, premium: true },
    { name: "Priority Support", free: false, premium: true },
];

function PricingContent() {
    const { data: session, status } = useSession();
    const router = useRouter();
    const searchParams = useSearchParams();

    const success = searchParams.get("success");
    const canceled = searchParams.get("canceled");

    const handleSubscribe = () => {
        if (!session) {
            router.push("/auth/signin?callbackUrl=/pricing");
            return;
        }

        // Open Whop checkout in new tab
        // User should use the same email as their account
        window.open(WHOP_CHECKOUT_URL, "_blank");
    };

    return (
        <div className="min-h-[calc(100vh-5rem)] px-4 py-12">
            <div className="max-w-5xl mx-auto">
                {/* Header */}
                <motion.div
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.5 }}
                    className="text-center mb-12"
                >
                    <h1 className="text-4xl font-bold text-white mb-4">
                        Choose Your Plan
                    </h1>
                    <p className="text-[#71717a] text-lg max-w-2xl mx-auto">
                        Unlock the full potential of AlphaNatt with premium analytics and trading tools.
                    </p>
                </motion.div>

                {/* Success/Cancel Messages */}
                {success && (
                    <motion.div
                        initial={{ opacity: 0, y: -10 }}
                        animate={{ opacity: 1, y: 0 }}
                        className="mb-8 p-4 rounded-xl bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 text-center"
                    >
                        <Check className="w-5 h-5 inline-block mr-2" />
                        Welcome to Premium! Your subscription is now active.
                    </motion.div>
                )}
                {canceled && (
                    <motion.div
                        initial={{ opacity: 0, y: -10 }}
                        animate={{ opacity: 1, y: 0 }}
                        className="mb-8 p-4 rounded-xl bg-amber-500/10 border border-amber-500/20 text-amber-400 text-center"
                    >
                        Checkout was canceled. No charges were made.
                    </motion.div>
                )}

                {/* Pricing Cards */}
                <div className="grid md:grid-cols-2 gap-8 max-w-4xl mx-auto">
                    {/* Free Tier */}
                    <motion.div
                        initial={{ opacity: 0, x: -20 }}
                        animate={{ opacity: 1, x: 0 }}
                        transition={{ duration: 0.5, delay: 0.1 }}
                        className="relative"
                    >
                        <div className="h-full bg-[rgba(10,10,10,0.9)] border border-[rgba(255,255,255,0.1)] rounded-2xl p-8">
                            <div className="flex items-center gap-3 mb-4">
                                <div className="w-10 h-10 rounded-xl bg-[rgba(255,255,255,0.05)] flex items-center justify-center">
                                    <Zap className="w-5 h-5 text-slate-400" />
                                </div>
                                <h2 className="text-2xl font-bold text-white">{freeTier.name}</h2>
                            </div>

                            <div className="mb-4">
                                <span className="text-4xl font-bold text-white">{freeTier.price}</span>
                                <span className="text-[#71717a]">/month</span>
                            </div>

                            <p className="text-[#71717a] mb-6">{freeTier.description}</p>

                            <ul className="space-y-3 mb-8">
                                {freeTier.features.map((feature, index) => (
                                    <li key={index} className="flex items-start gap-3">
                                        <Check className="w-5 h-5 text-slate-500 mt-0.5 shrink-0" />
                                        <span className="text-slate-300">{feature}</span>
                                    </li>
                                ))}
                            </ul>

                            <div className="mt-auto">
                                {session?.user?.isPremium ? (
                                    <div className="w-full py-3 rounded-xl font-medium bg-[rgba(255,255,255,0.05)] text-slate-500 text-center">
                                        Previous Plan
                                    </div>
                                ) : (
                                    <div className="w-full py-3 rounded-xl font-medium bg-[rgba(255,255,255,0.05)] text-slate-400 text-center">
                                        Current Plan
                                    </div>
                                )}
                            </div>
                        </div>
                    </motion.div>

                    {/* Premium Tier */}
                    <motion.div
                        initial={{ opacity: 0, x: 20 }}
                        animate={{ opacity: 1, x: 0 }}
                        transition={{ duration: 0.5, delay: 0.2 }}
                        className="relative"
                    >
                        {/* Glow effect */}
                        <div className="absolute -inset-1 bg-gradient-to-r from-[#4ecdc4] via-[#a855f7] to-[#4ecdc4] rounded-2xl blur-xl opacity-20" />

                        <div className="relative h-full bg-[rgba(10,10,10,0.9)] border border-[rgba(78,205,196,0.25)] rounded-2xl p-8">
                            {/* Popular badge */}
                            <div className="absolute -top-3 left-1/2 -translate-x-1/2">
                                <span className="px-4 py-1 rounded-full text-xs font-medium bg-gradient-to-r from-[#4ecdc4] to-[#a855f7] text-white">
                                    Most Popular
                                </span>
                            </div>

                            <div className="flex items-center gap-3 mb-4 mt-2">
                                <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-[rgba(78,205,196,0.2)] to-[rgba(168,85,247,0.2)] flex items-center justify-center">
                                    <Crown className="w-5 h-5 text-[#4ecdc4]" />
                                </div>
                                <h2 className="text-2xl font-bold text-white">{premiumTier.name}</h2>
                            </div>

                            <div className="mb-4">
                                <span className="text-4xl font-bold text-white">{premiumTier.price}</span>
                                <span className="text-[#71717a]">{premiumTier.period}</span>
                            </div>

                            <p className="text-[#71717a] mb-6">{premiumTier.description}</p>

                            <ul className="space-y-3 mb-8">
                                {premiumTier.features.map((feature, index) => (
                                    <li key={index} className="flex items-start gap-3">
                                        <Check className="w-5 h-5 text-[#4ecdc4] mt-0.5 shrink-0" />
                                        <span className="text-slate-300">{feature}</span>
                                    </li>
                                ))}
                            </ul>

                            <div className="mt-auto">
                                {session?.user?.isPremium ? (
                                    <div className="w-full py-3 rounded-xl font-medium bg-gradient-to-r from-[#4ecdc4] to-[#a855f7] text-white text-center">
                                        <Sparkles className="w-4 h-4 inline-block mr-2" />
                                        Current Plan
                                    </div>
                                ) : status === "loading" ? (
                                    <div className="w-full py-3 rounded-xl font-medium bg-[rgba(255,255,255,0.1)] text-slate-400 text-center">
                                        Loading...
                                    </div>
                                ) : (
                                    <motion.button
                                        onClick={handleSubscribe}
                                        className="w-full py-3 rounded-xl font-medium bg-gradient-to-r from-[#4ecdc4] to-[#a855f7] text-white hover:opacity-90 transition-all duration-300 flex items-center justify-center gap-2"
                                        whileHover={{ scale: 1.02 }}
                                        whileTap={{ scale: 0.98 }}
                                    >
                                        Get Premium
                                        <ExternalLink className="w-4 h-4" />
                                    </motion.button>
                                )}
                            </div>
                        </div>
                    </motion.div>
                </div>

                {/* Comparison Table */}
                <motion.div
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.5, delay: 0.3 }}
                    className="mt-16 max-w-3xl mx-auto"
                >
                    <h2 className="text-2xl font-bold text-white text-center mb-8">
                        Compare Plans
                    </h2>
                    <div className="bg-[rgba(10,10,10,0.9)] border border-[rgba(255,255,255,0.1)] rounded-2xl overflow-hidden">
                        {/* Table Header */}
                        <div className="grid grid-cols-3 bg-[rgba(255,255,255,0.03)] border-b border-[rgba(255,255,255,0.1)]">
                            <div className="p-4 text-sm font-medium text-slate-400">Feature</div>
                            <div className="p-4 text-sm font-medium text-slate-400 text-center">Free</div>
                            <div className="p-4 text-sm font-medium text-center">
                                <span className="bg-gradient-to-r from-[#4ecdc4] to-[#a855f7] bg-clip-text text-transparent">Premium</span>
                            </div>
                        </div>
                        {/* Table Rows */}
                        {comparisonFeatures.map((feature, index) => (
                            <div
                                key={index}
                                className={`grid grid-cols-3 ${index !== comparisonFeatures.length - 1 ? "border-b border-[rgba(255,255,255,0.05)]" : ""}`}
                            >
                                <div className="p-4 text-sm text-slate-300">{feature.name}</div>
                                <div className="p-4 flex justify-center">
                                    {feature.free ? (
                                        <Check className="w-5 h-5 text-slate-500" />
                                    ) : (
                                        <Minus className="w-5 h-5 text-slate-700" />
                                    )}
                                </div>
                                <div className="p-4 flex justify-center">
                                    <Check className="w-5 h-5 text-[#4ecdc4]" />
                                </div>
                            </div>
                        ))}
                    </div>

                    {/* CTA Button below table */}
                    {!session?.user?.isPremium && (
                        <motion.div
                            initial={{ opacity: 0, y: 10 }}
                            animate={{ opacity: 1, y: 0 }}
                            transition={{ duration: 0.5, delay: 0.4 }}
                            className="mt-8 text-center"
                        >
                            <motion.button
                                onClick={handleSubscribe}
                                className="px-8 py-4 rounded-xl font-semibold bg-gradient-to-r from-[#4ecdc4] to-[#a855f7] text-white hover:opacity-90 transition-all duration-300 inline-flex items-center gap-2"
                                whileHover={{ scale: 1.02 }}
                                whileTap={{ scale: 0.98 }}
                            >
                                <Crown className="w-5 h-5" />
                                Upgrade to Premium
                                <ExternalLink className="w-4 h-4" />
                            </motion.button>
                        </motion.div>
                    )}
                </motion.div>

                {/* FAQ or Additional Info */}
                <motion.div
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.5, delay: 0.5 }}
                    className="mt-12 text-center space-y-3"
                >
                    {!session?.user?.isPremium && (
                        <p className="text-[#71717a] text-sm">
                            Use the same email as your AlphaNatt account when purchasing on Whop.
                        </p>
                    )}
                    <p className="text-[#52525b] text-sm">
                        Cancel anytime. Manage your subscription on Whop.
                    </p>
                    {session?.user?.isPremium && (
                        <p className="text-[#71717a] text-sm">
                            View your subscription status in{" "}
                            <Link href="/account" className="text-[#4ecdc4] hover:underline">
                                My Account
                            </Link>
                        </p>
                    )}
                </motion.div>
            </div>
        </div>
    );
}

export default function PricingPage() {
    return (
        <Suspense fallback={
            <div className="min-h-[calc(100vh-5rem)] flex items-center justify-center">
                <Loader2 className="w-8 h-8 text-[#4ecdc4] animate-spin" />
            </div>
        }>
            <PricingContent />
        </Suspense>
    );
}
