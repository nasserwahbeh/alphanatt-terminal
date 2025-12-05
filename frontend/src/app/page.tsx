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
    gradient: "from-cyan-500 to-blue-500",
    stats: { label: "Live Signal", value: "Active" },
  },
  {
    name: "DCA Engine",
    description: "Machine learning-powered Bitcoin DCA with multi-system valuation and adaptive periods",
    href: "/dca",
    icon: Target,
    gradient: "from-purple-500 to-pink-500",
    stats: { label: "ML Confidence", value: "92%" },
  },
  {
    name: "Fair Value Model",
    description: "Macroeconomic fair value analysis via M2 money supply polynomial regression",
    href: "/fair-value",
    icon: LineChart,
    gradient: "from-cyan-400 to-teal-500",
    stats: { label: "Model Type", value: "M2 Regression" },
  },
  {
    name: "Liquidation Heatmap",
    description: "Real-time liquidation level visualization with CCXT multi-exchange data",
    href: "/liquidation",
    icon: Flame,
    gradient: "from-orange-500 to-red-500",
    stats: { label: "Exchanges", value: "4 Active" },
  },
  {
    name: "Seasonality Analysis",
    description: "Historical performance patterns with monthly returns heatmap and cycle analysis",
    href: "/seasonality",
    icon: Calendar,
    gradient: "from-violet-500 to-purple-500",
    stats: { label: "Data Range", value: "10+ Years" },
  },
  {
    name: "BTC Metrics",
    description: "On-chain proxy indicators including SOPR, funding rates, and NUPL analysis",
    href: "/metrics",
    icon: BarChart3,
    gradient: "from-emerald-500 to-cyan-500",
    stats: { label: "Indicators", value: "6 Active" },
  },
];

const containerVariants: Variants = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: {
      staggerChildren: 0.1,
      delayChildren: 0.3,
    },
  },
};

const itemVariants: Variants = {
  hidden: { opacity: 0, y: 30 },
  visible: {
    opacity: 1,
    y: 0,
    transition: {
      duration: 0.6,
      ease: [0.4, 0, 0.2, 1],
    },
  },
};

export default function HomePage() {
  return (
    <div className="min-h-screen">
      {/* Hero Section */}
      <section className="relative px-6 pt-20 pb-32 md:px-12 lg:px-20">
        <div className="max-w-7xl mx-auto">
          <motion.div
            initial={{ opacity: 0, y: 30 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.8, ease: [0.4, 0, 0.2, 1] }}
            className="text-center"
          >
            {/* Subtitle */}
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ delay: 0.2 }}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-gradient-to-r from-cyan-500/10 to-purple-500/10 border border-cyan-500/20 mb-8"
            >
              <Sparkles className="w-4 h-4 text-cyan-400" />
              <span className="text-sm font-semibold text-cyan-400 tracking-wide">
                QUANTITATIVE TRADING TERMINAL
              </span>
            </motion.div>

            {/* Main Title */}
            <h1 className="hero-title mb-6">
              <span className="text-white">COMMAND</span>
              <br />
              <span className="gradient-text gradient-text-glow">CENTER</span>
            </h1>

            {/* Description */}
            <motion.p
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ delay: 0.4 }}
              className="max-w-2xl mx-auto text-lg text-slate-400 mb-12"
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
                className="px-6 py-3 rounded-full border border-white/10 text-slate-400 hover:text-white hover:border-white/20 transition-all font-medium"
              >
                Explore DCA Engine
              </Link>
            </motion.div>
          </motion.div>
        </div>
      </section>

      {/* Stats Bar */}
      <section className="border-y border-white/5 py-8 px-6">
        <div className="max-w-7xl mx-auto">
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.8 }}
            className="grid grid-cols-2 md:grid-cols-4 gap-8"
          >
            {[
              { label: "Active Strategies", value: "6" },
              { label: "Data Sources", value: "15+" },
              { label: "Update Frequency", value: "Daily" },
              { label: "Uptime", value: "99.9%" },
            ].map((stat, index) => (
              <div key={index} className="text-center">
                <div className="text-3xl font-bold text-white mb-1">
                  {stat.value}
                </div>
                <div className="text-sm text-slate-500 uppercase tracking-wider">
                  {stat.label}
                </div>
              </div>
            ))}
          </motion.div>
        </div>
      </section>

      {/* Modules Grid */}
      <section className="px-6 py-24 md:px-12 lg:px-20">
        <div className="max-w-7xl mx-auto">
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.4 }}
            className="text-center mb-16"
          >
            <h2 className="text-3xl font-bold text-white mb-4">
              Trading Modules
            </h2>
            <p className="text-slate-400 max-w-xl mx-auto">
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
                  <Link href={module.href} className="block">
                    <div className="module-card h-full">
                      {/* Icon */}
                      <div className="module-icon">
                        <Icon className={`w-6 h-6 bg-gradient-to-r ${module.gradient} bg-clip-text text-cyan-400`} />
                      </div>

                      {/* Title */}
                      <h3 className="text-xl font-bold text-white mb-2">
                        {module.name}
                      </h3>

                      {/* Description */}
                      <p className="text-slate-400 text-sm mb-6 leading-relaxed">
                        {module.description}
                      </p>

                      {/* Stats */}
                      <div className="flex items-center justify-between pt-4 border-t border-white/5">
                        <div>
                          <div className="text-[10px] uppercase tracking-wider text-slate-500 mb-1">
                            {module.stats.label}
                          </div>
                          <div className="text-sm font-semibold text-cyan-400">
                            {module.stats.value}
                          </div>
                        </div>
                        <div className="w-10 h-10 rounded-full bg-white/5 flex items-center justify-center group-hover:bg-cyan-500/10 transition-colors">
                          <ArrowRight className="w-4 h-4 text-slate-400" />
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
      <footer className="border-t border-white/5 py-12 px-6">
        <div className="max-w-7xl mx-auto text-center">
          <div className="text-sm text-slate-500 mb-4">
            AlphaNatt Terminal • Quantitative Trading Dashboard
          </div>
          <div className="text-xs text-slate-600">
            Data provided for informational purposes only. Not financial advice.
          </div>
        </div>
      </footer>
    </div>
  );
}
