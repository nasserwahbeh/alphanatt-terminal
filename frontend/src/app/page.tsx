"use client";

import Link from "next/link";
import { motion, Variants } from "framer-motion";
import {
  TrendingUp,
  LineChart,
  Target,
  Flame,
  Calendar,
  BarChart3,
  ArrowRight,
  Zap,
  Activity,
} from "lucide-react";
import { useState, useEffect } from "react";

const modules = [
  {
    name: "EMRS",
    description: "Enhanced Momentum Rotation Strategy with adaptive asset allocation and real-time signals",
    href: "/emrs",
    icon: TrendingUp,
    stats: { label: "Live Signal", value: "Active" },
  },
  {
    name: "DCA Engine",
    description: "Machine learning-powered Bitcoin DCA with multi-system valuation and adaptive periods",
    href: "/dca",
    icon: Target,
    stats: { label: "ML Confidence", value: "92%" },
  },
  {
    name: "Fair Value Model",
    description: "Macroeconomic fair value analysis via M2 money supply polynomial regression",
    href: "/fair-value",
    icon: LineChart,
    stats: { label: "Model Type", value: "M2 Regression" },
  },
  {
    name: "Liquidation Heatmap",
    description: "Real-time liquidation level visualization with CCXT multi-exchange data",
    href: "/liquidation",
    icon: Flame,
    stats: { label: "Exchanges", value: "4 Active" },
  },
  {
    name: "IV Heatmap",
    description: "Options implied volatility surface by moneyness with BTC price overlay",
    href: "/iv-heatmap",
    icon: Activity,
    stats: { label: "Source", value: "Deribit" },
  },
  {
    name: "Seasonality Analysis",
    description: "Historical performance patterns with monthly returns heatmap and cycle analysis",
    href: "/seasonality",
    icon: Calendar,
    stats: { label: "Data Range", value: "10+ Years" },
  },
  {
    name: "BTC Metrics",
    description: "On-chain proxy indicators including SOPR, funding rates, and NUPL analysis",
    href: "/metrics",
    icon: BarChart3,
    stats: { label: "Indicators", value: "6 Active" },
  },
];

const containerVariants: Variants = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: {
      staggerChildren: 0.08,
      delayChildren: 0.3,
    },
  },
};

const itemVariants: Variants = {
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

// Generate stars with random positions and properties
function generateStars(count: number) {
  const sizes = ['star-tiny', 'star-small', 'star-medium', 'star-large', 'star-bright'];
  const sizeWeights = [0.35, 0.3, 0.2, 0.1, 0.05]; // More small stars, fewer bright ones

  const stars = [];
  for (let i = 0; i < count; i++) {
    // Weighted random size selection
    const rand = Math.random();
    let cumulative = 0;
    let sizeClass = sizes[0];
    for (let j = 0; j < sizeWeights.length; j++) {
      cumulative += sizeWeights[j];
      if (rand < cumulative) {
        sizeClass = sizes[j];
        break;
      }
    }

    stars.push({
      id: i,
      left: `${Math.random() * 100}%`,
      top: `${Math.random() * 100}%`,
      sizeClass,
      twinkleDuration: `${2 + Math.random() * 4}s`,
      twinkleDelay: `${Math.random() * 5}s`,
      opacity: sizeClass === 'star-tiny' ? 0.3 : sizeClass === 'star-small' ? 0.5 : sizeClass === 'star-medium' ? 0.7 : sizeClass === 'star-large' ? 0.85 : 1,
    });
  }
  return stars;
}

export default function HomePage() {
  // Generate stars only on client-side to avoid hydration mismatch
  const [stars, setStars] = useState<ReturnType<typeof generateStars>>([]);

  useEffect(() => {
    setStars(generateStars(100));
  }, []);

  return (
    <div className="min-h-screen relative">
      {/* Space Background - Hero Only */}
      <div className="hero-space-bg">
        <div className="space-gradient" />
        <div className="space-haze" />
        <div className="stars-container">
          {stars.map((star) => (
            <div
              key={star.id}
              className={`star ${star.sizeClass}`}
              style={{
                left: star.left,
                top: star.top,
                '--twinkle-duration': star.twinkleDuration,
                '--twinkle-delay': star.twinkleDelay,
                '--star-opacity': star.opacity,
              } as React.CSSProperties}
            />
          ))}
        </div>
        <div className="planet-horizon" />
      </div>

      {/* Hero Section */}
      <section className="relative z-10 px-6 pt-32 pb-40 md:px-12 lg:px-20">
        <div className="max-w-7xl mx-auto">
          <motion.div
            initial={{ opacity: 0, y: 50 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 1, ease: [0.23, 1, 0.32, 1] }}
            className="text-center"
          >
            {/* Subtitle Badge */}
            <motion.div
              initial={{ opacity: 0, scale: 0.8 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ delay: 0.2, duration: 0.6, ease: [0.23, 1, 0.32, 1] }}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-full bg-[rgba(78,205,196,0.06)] border border-[rgba(78,205,196,0.2)] mb-12"
            >
              <Zap className="w-4 h-4 text-[#4ecdc4]" />
              <span className="text-xs font-semibold text-[#4ecdc4] tracking-[0.15em] uppercase">
                Quantitative Trading Terminal
              </span>
            </motion.div>

            {/* Main Title */}
            <h1 className="hero-title mb-10">
              <motion.span
                className="text-white inline-block"
                initial={{ opacity: 0, y: 30 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.3, duration: 0.8, ease: [0.23, 1, 0.32, 1] }}
              >
                COMMAND
              </motion.span>
              <br />
              <motion.span
                className="gradient-text gradient-text-glow inline-block"
                initial={{ opacity: 0, y: 30 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.5, duration: 0.8, ease: [0.23, 1, 0.32, 1] }}
              >
                CENTER
              </motion.span>
            </h1>

            {/* Description */}
            <motion.p
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ delay: 0.7, duration: 0.8 }}
              className="max-w-lg mx-auto text-base text-[#a1a1aa] mb-16 leading-relaxed"
            >
              Institutional-grade analytics and trading signals powered by
              machine learning. Monitor markets, execute strategies, and
              maximize returns with precision.
            </motion.p>

            {/* CTA Buttons */}
            <motion.div
              initial={{ opacity: 0, y: 30 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.9, duration: 0.6, ease: [0.23, 1, 0.32, 1] }}
              className="flex flex-wrap justify-center gap-5"
            >
              <Link href="/emrs" className="glow-button flex items-center gap-3 group">
                <span>Launch EMRS</span>
                <ArrowRight className="w-4 h-4 group-hover:translate-x-1 transition-transform duration-300" />
              </Link>
              <Link
                href="/dca"
                className="px-8 py-3.5 rounded-full border border-[rgba(168,85,247,0.3)] text-[#a855f7] hover:text-white hover:border-[rgba(168,85,247,0.6)] hover:bg-[rgba(168,85,247,0.08)] hover:shadow-[0_0_30px_rgba(168,85,247,0.2)] transition-all duration-400 font-semibold text-sm"
              >
                Explore DCA Engine
              </Link>
            </motion.div>
          </motion.div>
        </div>
      </section>

      {/* Stats Bar */}
      <section className="relative z-10 border-y border-[rgba(255,255,255,0.04)] py-14 px-6">
        <div className="max-w-7xl mx-auto">
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 1.1, duration: 0.8 }}
            className="grid grid-cols-2 md:grid-cols-4 gap-12"
          >
            {[
              { label: "Active Strategies", value: "6" },
              { label: "Data Sources", value: "15+" },
              { label: "Update Frequency", value: "Daily" },
              { label: "Uptime", value: "99.9%" },
            ].map((stat, index) => (
              <motion.div
                key={index}
                className="text-center"
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 1.2 + index * 0.1, duration: 0.5 }}
              >
                <div className="text-4xl font-bold text-white mb-2 tracking-tight">
                  {stat.value}
                </div>
                <div className="text-[11px] text-[#52525b] uppercase tracking-[0.2em]">
                  {stat.label}
                </div>
              </motion.div>
            ))}
          </motion.div>
        </div>
      </section>

      {/* Modules Grid */}
      <section className="relative z-10 px-6 py-32 md:px-12 lg:px-20">
        <div className="max-w-7xl mx-auto">
          <motion.div
            initial={{ opacity: 0, y: 30 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.4, duration: 0.8 }}
            className="text-center mb-20"
          >
            <h2 className="text-3xl font-bold text-white mb-4 tracking-tight">
              Trading Modules
            </h2>
            <p className="text-[#a1a1aa] text-sm max-w-md mx-auto">
              Select a module to dive into real-time analysis and actionable insights
            </p>
          </motion.div>

          <motion.div
            variants={containerVariants}
            initial="hidden"
            animate="visible"
            className="grid md:grid-cols-2 lg:grid-cols-3 gap-6"
          >
            {modules.map((module) => {
              const Icon = module.icon;
              return (
                <motion.div key={module.name} variants={itemVariants}>
                  <Link href={module.href} className="block group">
                    <div className="module-card h-full">
                      {/* Icon */}
                      <div className="module-icon">
                        <Icon className="w-5 h-5 text-[#4ecdc4] group-hover:text-white transition-colors duration-400" />
                      </div>

                      {/* Title */}
                      <h3 className="text-lg font-bold text-white mb-3 tracking-tight group-hover:text-[#4ecdc4] transition-colors duration-400">
                        {module.name}
                      </h3>

                      {/* Description */}
                      <p className="text-[#a1a1aa] text-sm mb-8 leading-relaxed">
                        {module.description}
                      </p>

                      {/* Stats */}
                      <div className="flex items-center justify-between pt-5 border-t border-[rgba(255,255,255,0.04)]">
                        <div>
                          <div className="text-[10px] uppercase tracking-[0.15em] text-[#52525b] mb-1">
                            {module.stats.label}
                          </div>
                          <div className="text-sm font-semibold text-[#4ecdc4]">
                            {module.stats.value}
                          </div>
                        </div>
                        <motion.div
                          className="w-10 h-10 rounded-full bg-[rgba(78,205,196,0.06)] border border-[rgba(78,205,196,0.15)] flex items-center justify-center"
                          whileHover={{ scale: 1.1 }}
                          whileTap={{ scale: 0.95 }}
                        >
                          <ArrowRight className="w-4 h-4 text-[#4ecdc4] group-hover:translate-x-0.5 transition-transform duration-300" />
                        </motion.div>
                      </div>
                    </div>
                  </Link>
                </motion.div>
              );
            })}
          </motion.div>
        </div>
      </section>

      {/* Footer */}
      <footer className="relative z-10 border-t border-[rgba(255,255,255,0.04)] py-16 px-6">
        <div className="max-w-7xl mx-auto text-center">
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 1.5, duration: 0.6 }}
          >
            <div className="text-sm text-[#a1a1aa] mb-3 font-medium tracking-tight">
              AlphaNatt Terminal
            </div>
            <div className="text-xs text-[#52525b]">
              Data provided for informational purposes only. Not financial advice.
            </div>
          </motion.div>
        </div>
      </footer >
    </div >
  );
}
