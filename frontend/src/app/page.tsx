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
  Sparkles,
} from "lucide-react";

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
      delayChildren: 0.2,
    },
  },
};

const itemVariants: Variants = {
  hidden: { opacity: 0, y: 20 },
  visible: {
    opacity: 1,
    y: 0,
    transition: {
      duration: 0.5,
      ease: [0.25, 0.46, 0.45, 0.94],
    },
  },
};

export default function HomePage() {
  return (
    <div className="min-h-screen">
      {/* Hero Section */}
      <section className="relative px-6 pt-24 pb-32 md:px-12 lg:px-20">
        <div className="max-w-7xl mx-auto">
          <motion.div
            initial={{ opacity: 0, y: 30 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.8, ease: [0.25, 0.46, 0.45, 0.94] }}
            className="text-center"
          >
            {/* Subtitle */}
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ delay: 0.2 }}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-full bg-white/[0.03] border border-white/10 mb-10"
            >
              <Sparkles className="w-4 h-4 text-white/60" />
              <span className="text-xs font-medium text-white/60 tracking-widest uppercase">
                Quantitative Trading Terminal
              </span>
            </motion.div>

            {/* Main Title */}
            <h1 className="hero-title mb-8">
              <span className="text-white">COMMAND</span>
              <br />
              <span className="gradient-text">CENTER</span>
            </h1>

            {/* Description */}
            <motion.p
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ delay: 0.4 }}
              className="max-w-xl mx-auto text-base text-white/40 mb-14 leading-relaxed"
            >
              Institutional-grade analytics and trading signals powered by
              machine learning. Monitor markets, execute strategies, and
              maximize returns with precision.
            </motion.p>

            {/* CTA Buttons */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.6 }}
              className="flex flex-wrap justify-center gap-4"
            >
              <Link href="/emrs" className="glow-button flex items-center gap-2">
                <span>Launch EMRS</span>
                <ArrowRight className="w-4 h-4" />
              </Link>
              <Link
                href="/dca"
                className="px-8 py-3 rounded-full border border-white/10 text-white/50 hover:text-white hover:border-white/30 hover:bg-white/[0.02] transition-all duration-300 font-medium text-sm"
              >
                Explore DCA Engine
              </Link>
            </motion.div>
          </motion.div>
        </div>
      </section>

      {/* Stats Bar */}
      <section className="border-y border-white/[0.04] py-10 px-6">
        <div className="max-w-7xl mx-auto">
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.8 }}
            className="grid grid-cols-2 md:grid-cols-4 gap-10"
          >
            {[
              { label: "Active Strategies", value: "6" },
              { label: "Data Sources", value: "15+" },
              { label: "Update Frequency", value: "Daily" },
              { label: "Uptime", value: "99.9%" },
            ].map((stat, index) => (
              <div key={index} className="text-center">
                <div className="text-3xl font-semibold text-white mb-2">
                  {stat.value}
                </div>
                <div className="text-[11px] text-white/30 uppercase tracking-[0.2em]">
                  {stat.label}
                </div>
              </div>
            ))}
          </motion.div>
        </div>
      </section>

      {/* Modules Grid */}
      <section className="px-6 py-28 md:px-12 lg:px-20">
        <div className="max-w-7xl mx-auto">
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.4 }}
            className="text-center mb-20"
          >
            <h2 className="text-2xl font-semibold text-white mb-4 tracking-tight">
              Trading Modules
            </h2>
            <p className="text-white/40 text-sm max-w-md mx-auto">
              Select a module to dive into real-time analysis and actionable insights
            </p>
          </motion.div>

          <motion.div
            variants={containerVariants}
            initial="hidden"
            animate="visible"
            className="grid md:grid-cols-2 lg:grid-cols-3 gap-5"
          >
            {modules.map((module) => {
              const Icon = module.icon;
              return (
                <motion.div key={module.name} variants={itemVariants}>
                  <Link href={module.href} className="block group">
                    <div className="module-card h-full">
                      {/* Icon */}
                      <div className="module-icon">
                        <Icon className="w-5 h-5 text-white/60 group-hover:text-white transition-colors duration-300" />
                      </div>

                      {/* Title */}
                      <h3 className="text-lg font-semibold text-white mb-2 tracking-tight">
                        {module.name}
                      </h3>

                      {/* Description */}
                      <p className="text-white/40 text-sm mb-8 leading-relaxed">
                        {module.description}
                      </p>

                      {/* Stats */}
                      <div className="flex items-center justify-between pt-5 border-t border-white/[0.04]">
                        <div>
                          <div className="text-[10px] uppercase tracking-[0.15em] text-white/25 mb-1">
                            {module.stats.label}
                          </div>
                          <div className="text-sm font-medium text-white/70">
                            {module.stats.value}
                          </div>
                        </div>
                        <div className="w-9 h-9 rounded-full bg-white/[0.03] border border-white/[0.06] flex items-center justify-center group-hover:bg-white/[0.08] group-hover:border-white/[0.12] transition-all duration-300">
                          <ArrowRight className="w-3.5 h-3.5 text-white/40 group-hover:text-white transition-colors duration-300" />
                        </div>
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
      <footer className="border-t border-white/[0.04] py-14 px-6">
        <div className="max-w-7xl mx-auto text-center">
          <div className="text-sm text-white/30 mb-3 font-medium tracking-tight">
            AlphaNatt Terminal
          </div>
          <div className="text-xs text-white/20">
            Data provided for informational purposes only. Not financial advice.
          </div>
        </div>
      </footer>
    </div>
  );
}
