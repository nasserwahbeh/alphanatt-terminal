"use client";

import Image from "next/image";
import { motion, Variants } from "framer-motion";
import { ExternalLink, Sparkles } from "lucide-react";
import Navbar from "@/components/Navbar";

interface Indicator {
    id: string;
    title: string;
    description: string;
    image: string;
    tradingViewUrl: string;
    imagePosition?: string;
}

const indicators: Indicator[] = [
    {
        id: "holographic-market-microstructure",
        title: "Holographic Market Microstructure",
        description: "A multidimensional, holographically-rendered framework designed to expose the invisible forces shaping every candle — liquidity voids, smart money footprints, order flow imbalances, and structural evolution — in real time.",
        image: "/indicators/holographic-market-microstructure.png",
        tradingViewUrl: "https://www.tradingview.com/script/0Nz4M9e7-Holographic-Market-Microstructure-AlphaNatt/",
    },
    {
        id: "seasonal-performance-analyzer",
        title: "Seasonal Performance Analyzer",
        description: "Unlock the power of seasonality with this advanced visualization tool that reveals hidden patterns in market behavior. Overlays multiple years of historical data for any selected month, allowing traders to identify recurring seasonal trends and anomalies.",
        image: "/indicators/seasonal-performance-analyzer.png",
        tradingViewUrl: "https://www.tradingview.com/script/fYsEZUjT-Seasonal-Performance-Analyzer-AlphaNatt/",
    },
    {
        id: "adaptive-volatility-bands",
        title: "Adaptive Volatility Bands",
        description: "Professional-grade dynamic bands that adapt to market volatility and trend strength, featuring smooth gradient visualization for enhanced chart clarity.",
        image: "/indicators/adaptive-volatility-bands.png",
        tradingViewUrl: "https://www.tradingview.com/script/AddrGn5u-Adaptive-Volatility-Bands-AlphaNatt/",
    },
    {
        id: "velocity-pressure-index",
        title: "Velocity Pressure Index",
        description: "A sophisticated momentum oscillator that combines price velocity analysis with volume pressure dynamics to identify high-probability trading opportunities.",
        image: "/indicators/velocity-pressure-index.png",
        tradingViewUrl: "https://www.tradingview.com/script/1jOINpEP-Velocity-Pressure-Index-AlphaNatt/",
    },
    {
        id: "mesa-adaptive-ehlers-flow",
        title: "MESA Adaptive Ehlers Flow",
        description: "An advanced adaptive indicator based on John Ehlers' MESA algorithm that automatically adjusts to market cycles in real-time, providing superior trend identification with minimal lag across all market conditions.",
        image: "/indicators/mesa-adaptive-ehlers-flow.png",
        tradingViewUrl: "https://www.tradingview.com/script/9SZSadPm-MESA-Adaptive-Ehlers-Flow-AlphaNatt/",
    },
    {
        id: "arnaud-legoux-gaussian-flow",
        title: "Arnaud Legoux Gaussian Flow",
        description: "A sophisticated trend-following and mean-reversion indicator that combines the power of the Arnaud Legoux Moving Average (ALMA) with advanced Gaussian distribution analysis to identify high-probability trading opportunities.",
        image: "/indicators/arnaud-legoux-gaussian-flow.png",
        tradingViewUrl: "https://www.tradingview.com/script/3s7QUtLB-Arnaud-Legoux-Gaussian-Flow-AlphaNatt/",
    },
    {
        id: "ml-gaussian-mixture-model",
        title: "Machine Learning Gaussian Mixture Model",
        description: "A revolutionary oscillator that uses Gaussian Mixture Models (GMM) with unsupervised machine learning to identify market regimes and automatically adapt momentum calculations - bringing statistical pattern recognition to trading.",
        image: "/indicators/ml-gaussian-mixture-model.png",
        tradingViewUrl: "https://www.tradingview.com/script/Ak2YzGrb-Machine-Learning-Gaussian-Mixture-Model-AlphaNatt/",
    },
    {
        id: "hurst-momentum-oscillator",
        title: "Hurst Momentum Oscillator",
        description: "An adaptive oscillator that combines the Hurst Exponent - which identifies whether markets are trending or mean-reverting - with momentum analysis to create signals that automatically adjust to market regime.",
        image: "/indicators/hurst-momentum-oscillator.png",
        tradingViewUrl: "https://www.tradingview.com/script/Sc9Ls8Kx-Hurst-Momentum-Oscillator-AlphaNatt/",
    },
    {
        id: "fisher-volume-transform",
        title: "Fisher Volume Transform",
        description: "A powerful oscillator that applies the Fisher Transform - converting price into a Gaussian normal distribution - while incorporating volume weighting to identify high-probability reversal points with institutional participation.",
        image: "/indicators/fisher-volume-transform.png",
        tradingViewUrl: "https://www.tradingview.com/script/fpDEoqVB-Fisher-Volume-Transform-AlphaNatt/",
    },
    {
        id: "savitzky-golay-hampel-filter",
        title: "Savitzky-Golay Hampel Filter",
        description: "A revolutionary indicator combining NASA's satellite data processing algorithms with robust statistical outlier detection to create the most scientifically advanced trend filter available on TradingView.",
        image: "/indicators/savitzky-golay-hampel-filter.png",
        tradingViewUrl: "https://www.tradingview.com/script/JqSLVPrd-Savitzky-Golay-Hampel-Filter-AlphaNatt/",
    },
    {
        id: "laguerre-kalman-adaptive-filter",
        title: "Laguerre-Kalman Adaptive Filter",
        description: "A sophisticated trend-following indicator that combines Laguerre polynomial filtering with Kalman optimal estimation to create an ultra-smooth, low-lag trend line with exceptional noise reduction capabilities.",
        image: "/indicators/laguerre-kalman-adaptive-filter.png",
        tradingViewUrl: "https://www.tradingview.com/script/0MuGoMLA-Laguerre-Kalman-Adaptive-Filter-AlphaNatt/",
    },
    {
        id: "quantum-dip-hunter",
        title: "Quantum Dip Hunter",
        description: "An advanced indicator designed to identify high-probability buying opportunities when price temporarily dips below dynamic support levels. Uses a sophisticated quality scoring algorithm to filter out low-quality dips and highlight only the best entry points.",
        image: "/indicators/quantum-dip-hunter.png",
        tradingViewUrl: "https://www.tradingview.com/script/BT8Kfrrh-Quantum-Dip-Hunter-AlphaNatt/",
    },
    {
        id: "momentum-volatility-ratio",
        title: "Momentum Volatility Ratio",
        description: "A sophisticated indicator that measures price impulses relative to an asset's inherent volatility. Normalizes momentum against historical volatility patterns, helping traders identify truly significant price movements.",
        image: "/indicators/momentum-volatility-ratio.png",
        tradingViewUrl: "https://www.tradingview.com/script/3bATitIX-Momentum-Volatility-Ratio-AlphaNatt/",
    },
    {
        id: "dynamic-momentum-bands",
        title: "Dynamic Momentum Bands",
        description: "An advanced technical analysis tool that combines RSI, volatility analysis, and adaptive moving averages to provide a comprehensive view of market momentum and trend dynamics.",
        image: "/indicators/dynamic-momentum-bands.png",
        tradingViewUrl: "https://www.tradingview.com/script/zTfqs2OM-Dynamic-Momentum-Bands-AlphaAlgos/",
    },
    {
        id: "dynamic-volume-profile-oscillator",
        title: "Dynamic Volume Profile Oscillator",
        description: "An advanced tool that transforms traditional volume analysis into a responsive oscillator. Creates a dynamic volume profile and measures price deviation from volume-weighted equilibrium levels for powerful momentum insights.",
        image: "/indicators/dynamic-volume-profile-oscillator.png",
        tradingViewUrl: "https://www.tradingview.com/script/UKGKPPqM-Dynamic-Volume-Profile-Oscillator-AlphaAlgos/",
    },
    {
        id: "multi-oscillator-adaptive-kernel",
        title: "Multi-Oscillator Adaptive Kernel",
        description: "An advanced technical analysis tool that combines multiple oscillators through sophisticated kernel-based smoothing algorithms. Provides clearer trend signals while filtering out market noise across multiple timeframes.",
        image: "/indicators/multi-oscillator-adaptive-kernel.png",
        tradingViewUrl: "https://www.tradingview.com/script/TwEVMIVo-Multi-Oscillator-Adaptive-Kernel-AlphaAlgos/",
    },
    {
        id: "butterworth-filtered-median",
        title: "Smoothed Low-Pass Butterworth Filtered Median",
        description: "Designed to smooth price action and filter out noise while maintaining the dominant trend. Combines a Butterworth low-pass filter with a median-based smoothing approach to reduce short-term fluctuations.",
        image: "/indicators/butterworth-filtered-median.png",
        tradingViewUrl: "https://www.tradingview.com/script/SYXqzk7V-Smoothed-Low-Pass-Butterworth-Filtered-Median-AlphaAlgos/",
    },
];

const containerVariants: Variants = {
    hidden: { opacity: 0 },
    visible: {
        opacity: 1,
        transition: {
            staggerChildren: 0.1,
            delayChildren: 0.2,
        },
    },
};

const cardVariants: Variants = {
    hidden: { opacity: 0, y: 40, scale: 0.95 },
    visible: {
        opacity: 1,
        y: 0,
        scale: 1,
        transition: {
            duration: 0.6,
            ease: [0.23, 1, 0.32, 1],
        },
    },
};

export default function IndicatorsPage() {
    return (
        <div className="min-h-screen bg-[#000000] relative">
            {/* Ambient Background Orbs */}
            <div className="bg-orbs">
                <div className="orb orb-1" />
                <div className="orb orb-2" />
                <div className="orb orb-3" />
            </div>

            <Navbar />

            {/* Main Content */}
            <main className="relative z-10 pt-32 pb-20 px-6 md:px-12 lg:px-20">
                <div className="max-w-7xl mx-auto">
                    {/* Header */}
                    <motion.div
                        initial={{ opacity: 0, y: 30 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.8, ease: [0.23, 1, 0.32, 1] }}
                        className="text-center mb-16"
                    >
                        {/* Badge */}
                        <motion.div
                            initial={{ opacity: 0, scale: 0.8 }}
                            animate={{ opacity: 1, scale: 1 }}
                            transition={{ delay: 0.1, duration: 0.5 }}
                            className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-[rgba(168,85,247,0.08)] border border-[rgba(168,85,247,0.25)] mb-8"
                        >
                            <Sparkles className="w-4 h-4 text-[#a855f7]" />
                            <span className="text-xs font-semibold text-[#a855f7] tracking-[0.15em] uppercase">
                                TradingView Scripts
                            </span>
                        </motion.div>

                        <h1 className="text-4xl md:text-5xl lg:text-6xl font-bold mb-6">
                            <span className="text-white">TradingView </span>
                            <span className="gradient-text">Indicators</span>
                        </h1>
                        <p className="text-[#a1a1aa] text-base md:text-lg max-w-2xl mx-auto leading-relaxed">
                            Professional-grade technical indicators developed by AlphaNatt.
                            These indicators are <span className="text-[#4ecdc4]">completely free to use</span> and
                            designed to enhance your trading strategies with institutional-quality analysis.
                        </p>
                    </motion.div>

                    {/* Indicator Count */}
                    <motion.div
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        transition={{ delay: 0.3, duration: 0.5 }}
                        className="text-center mb-12"
                    >
                        <span className="text-[#52525b] text-sm">
                            Showing <span className="text-[#4ecdc4] font-semibold">{indicators.length}</span> indicators
                        </span>
                    </motion.div>

                    {/* Cards Grid */}
                    <motion.div
                        variants={containerVariants}
                        initial="hidden"
                        animate="visible"
                        className="grid md:grid-cols-2 lg:grid-cols-3 gap-6"
                    >
                        {indicators.map((indicator) => (
                            <motion.div
                                key={indicator.id}
                                variants={cardVariants}
                                className="group"
                            >
                                <div className="indicator-card h-full flex flex-col">
                                    {/* Image Container */}
                                    <div className="relative aspect-[16/9] overflow-hidden rounded-t-xl">
                                        <div className="absolute inset-0 bg-gradient-to-t from-[#000000] via-transparent to-transparent z-10" />
                                        <Image
                                            src={indicator.image}
                                            alt={indicator.title}
                                            fill
                                            className="object-cover transition-transform duration-700 group-hover:scale-105"
                                            style={{ objectPosition: indicator.imagePosition || 'center' }}
                                            sizes="(max-width: 768px) 100vw, (max-width: 1200px) 50vw, 33vw"
                                        />
                                        {/* Glow overlay on hover */}
                                        <div className="absolute inset-0 bg-gradient-to-br from-[rgba(78,205,196,0.1)] to-[rgba(168,85,247,0.1)] opacity-0 group-hover:opacity-100 transition-opacity duration-500 z-20" />
                                    </div>

                                    {/* Content */}
                                    <div className="p-6 flex-1 flex flex-col">
                                        <h3 className="text-lg font-bold text-white mb-3 group-hover:text-[#4ecdc4] transition-colors duration-300">
                                            {indicator.title}
                                        </h3>
                                        <p className="text-[#a1a1aa] text-sm leading-relaxed mb-6 flex-1 line-clamp-3">
                                            {indicator.description}
                                        </p>

                                        {/* CTA Button */}
                                        <a
                                            href={indicator.tradingViewUrl}
                                            target="_blank"
                                            rel="noopener noreferrer"
                                            className="indicator-button flex items-center justify-center gap-2 w-full"
                                        >
                                            <ExternalLink className="w-4 h-4" />
                                            <span>View on TradingView</span>
                                        </a>
                                    </div>
                                </div>
                            </motion.div>
                        ))}
                    </motion.div>

                    {/* More Coming Soon */}
                    <motion.div
                        initial={{ opacity: 0, y: 20 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ delay: 0.8, duration: 0.6 }}
                        className="text-center mt-16"
                    >
                        <div className="inline-flex items-center gap-3 px-6 py-3 rounded-full bg-[rgba(255,255,255,0.02)] border border-[rgba(255,255,255,0.06)]">
                            <div className="w-2 h-2 rounded-full bg-[#a855f7] animate-pulse" />
                            <span className="text-[#52525b] text-sm">More indicators coming soon</span>
                        </div>
                    </motion.div>
                </div>
            </main>

            {/* Footer */}
            <footer className="relative z-10 border-t border-[rgba(255,255,255,0.04)] py-16 px-6">
                <div className="max-w-7xl mx-auto text-center">
                    <div className="text-sm text-[#a1a1aa] mb-3 font-medium tracking-tight">
                        AlphaNatt Terminal
                    </div>
                    <div className="text-xs text-[#52525b]">
                        All indicators are free to use. Not financial advice.
                    </div>
                </div>
            </footer>
        </div>
    );
}
