"use client";

import Link from "next/link";
import { motion, Variants, useInView } from "framer-motion";
import {
  TrendingUp,
  LineChart,
  Target,
  BarChart3,
  ArrowRight,
  Zap,
  Brain,
  Activity,
  Globe,
  Database,
  PieChart,
  Layers,
  Sparkles,
  Shield,
  Clock,
  Users,
  Briefcase,
  ChevronRight,
  BarChart2,
  TrendingDown,
  Wallet,
} from "lucide-react";
import { useState, useEffect, useRef } from "react";

// ============================================
// ANIMATION VARIANTS
// ============================================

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

const itemVariants: Variants = {
  hidden: { opacity: 0, y: 30 },
  visible: {
    opacity: 1,
    y: 0,
    transition: {
      duration: 0.6,
      ease: [0.23, 1, 0.32, 1],
    },
  },
};

const fadeInUp: Variants = {
  hidden: { opacity: 0, y: 40 },
  visible: {
    opacity: 1,
    y: 0,
    transition: { duration: 0.8, ease: [0.23, 1, 0.32, 1] },
  },
};

const scaleIn: Variants = {
  hidden: { opacity: 0, scale: 0.9 },
  visible: {
    opacity: 1,
    scale: 1,
    transition: { duration: 0.6, ease: [0.23, 1, 0.32, 1] },
  },
};

// ============================================
// ANIMATED COUNTER HOOK
// ============================================

function useAnimatedCounter(end: number, duration: number = 2000, startOnView: boolean = true) {
  const [count, setCount] = useState(0);
  const [hasStarted, setHasStarted] = useState(!startOnView);
  const ref = useRef(null);
  const isInView = useInView(ref, { once: true });

  useEffect(() => {
    if (startOnView && isInView) {
      setHasStarted(true);
    }
  }, [isInView, startOnView]);

  useEffect(() => {
    if (!hasStarted) return;

    let startTime: number;
    let animationFrame: number;

    const animate = (timestamp: number) => {
      if (!startTime) startTime = timestamp;
      const progress = Math.min((timestamp - startTime) / duration, 1);
      const easeOut = 1 - Math.pow(1 - progress, 3);
      setCount(Math.floor(easeOut * end));

      if (progress < 1) {
        animationFrame = requestAnimationFrame(animate);
      }
    };

    animationFrame = requestAnimationFrame(animate);
    return () => cancelAnimationFrame(animationFrame);
  }, [end, duration, hasStarted]);

  return { count, ref };
}

// ============================================
// STAR GENERATION
// ============================================

function generateStars(count: number) {
  const sizes = ["star-tiny", "star-small", "star-medium", "star-large", "star-bright"];
  const sizeWeights = [0.35, 0.3, 0.2, 0.1, 0.05];

  const stars = [];
  for (let i = 0; i < count; i++) {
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
      opacity:
        sizeClass === "star-tiny"
          ? 0.3
          : sizeClass === "star-small"
            ? 0.5
            : sizeClass === "star-medium"
              ? 0.7
              : sizeClass === "star-large"
                ? 0.85
                : 1,
    });
  }
  return stars;
}

// ============================================
// DATA
// ============================================

const competitiveEdges = [
  {
    icon: Brain,
    title: "ML-Powered Signals",
    description: "Machine learning algorithms analyze patterns across multiple timeframes for optimal entry points",
    gradient: "from-[#4ecdc4] to-[#44a08d]",
  },
  {
    icon: Activity,
    title: "Real-Time Analytics",
    description: "Live market data processing with institutional-grade metrics updated continuously",
    gradient: "from-[#a855f7] to-[#6366f1]",
  },
  {
    icon: Shield,
    title: "Backtested Strategies",
    description: "Every signal backed by rigorous historical testing across multiple market cycles",
    gradient: "from-[#22d3ee] to-[#0ea5e9]",
  },
  {
    icon: Database,
    title: "Multi-Source Data",
    description: "Aggregating on-chain, macro, derivatives, and sentiment data for complete market view",
    gradient: "from-[#f472b6] to-[#a855f7]",
  },
];

const dataSources = [
  { icon: Globe, name: "Macro Indicators", description: "M2 Supply, Interest Rates, Liquidity" },
  { icon: Layers, name: "On-Chain Metrics", description: "Network Health, Whale Movements" },
  { icon: BarChart2, name: "Derivatives Data", description: "Futures, Options, Funding Rates" },
  { icon: TrendingDown, name: "Risk Metrics", description: "Drawdowns, Volatility, Correlation" },
  { icon: PieChart, name: "Valuation Models", description: "Fair Value, SPX, Gold Regression" },
  { icon: Wallet, name: "DeFi Analytics", description: "TVL, Yields, Protocol Metrics" },
];

const platformFeatures = [
  {
    name: "EMRS",
    title: "Enhanced Momentum Rotation Strategy",
    description: "Adaptive asset allocation with real-time signals. Switches between crypto, gold, and cash based on momentum and macro conditions.",
    href: "/emrs",
    icon: TrendingUp,
    stats: { label: "Signal Type", value: "Live" },
    accent: "#4ecdc4",
  },
  {
    name: "DCA Engine",
    title: "Machine Learning DCA Optimizer",
    description: "Multi-system valuation analysis determines optimal Bitcoin accumulation periods. Combines fair value signals with momentum indicators.",
    href: "/dca",
    icon: Target,
    stats: { label: "ML Confidence", value: "92%" },
    accent: "#a855f7",
  },
  {
    name: "Fair Value",
    title: "Composite Fair Value Model",
    description: "Three macroeconomic regression models (M2, SPX, Gold) weighted dynamically to provide Bitcoin's fundamental valuation.",
    href: "/composite-fair-value",
    icon: LineChart,
    stats: { label: "Active Models", value: "3" },
    accent: "#22d3ee",
  },
  {
    name: "Charts",
    title: "Professional Analytics Suite",
    description: "IV Heatmaps, Seasonality Analysis, On-Chain Metrics, and Liquidation data - institutional-grade visualization tools.",
    href: "/charts",
    icon: BarChart3,
    stats: { label: "Charts", value: "5+" },
    accent: "#f472b6",
  },
];

const audienceTypes = [
  {
    icon: Users,
    title: "Retail Traders",
    description: "Independent traders seeking data-driven signals and clear market insights without the complexity of building your own systems.",
    features: ["Simple-to-follow signals", "Clear entry/exit points", "Mobile-friendly dashboard"],
  },
  {
    icon: Briefcase,
    title: "Quantitative Analysts",
    description: "Data-driven professionals integrating advanced analytics into research workflows and trading strategies.",
    features: ["Raw data access", "Multiple valuation models", "Historical backtests"],
  },
];

const stats = [
  { label: "Active Strategies", value: 6, suffix: "" },
  { label: "Data Sources", value: 15, suffix: "+" },
  { label: "Update Frequency", value: "Daily", isText: true },
  { label: "Uptime", value: 99.9, suffix: "%" },
];

// ============================================
// MAIN COMPONENT
// ============================================

export default function HomePage() {
  const [stars, setStars] = useState<ReturnType<typeof generateStars>>([]);

  useEffect(() => {
    setStars(generateStars(120));
  }, []);

  return (
    <div className="min-h-screen relative overflow-hidden">
      {/* Space Background */}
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
                "--twinkle-duration": star.twinkleDuration,
                "--twinkle-delay": star.twinkleDelay,
                "--star-opacity": star.opacity,
              } as React.CSSProperties}
            />
          ))}
        </div>
        <div className="planet-horizon" />
      </div>

      {/* ============================================
          HERO SECTION
          ============================================ */}
      <section className="relative z-10 px-6 pt-32 pb-24 md:px-12 lg:px-20">
        <div className="max-w-7xl mx-auto">
          <motion.div
            initial={{ opacity: 0, y: 50 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 1, ease: [0.23, 1, 0.32, 1] }}
            className="text-center"
          >
            {/* Badge */}
            <motion.div
              initial={{ opacity: 0, scale: 0.8 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ delay: 0.2, duration: 0.6 }}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-full bg-[rgba(78,205,196,0.06)] border border-[rgba(78,205,196,0.2)] mb-10"
            >
              <span className="relative flex h-2 w-2">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-[#4ecdc4] opacity-75"></span>
                <span className="relative inline-flex rounded-full h-2 w-2 bg-[#4ecdc4]"></span>
              </span>
              <span className="text-xs font-semibold text-[#4ecdc4] tracking-[0.15em] uppercase">
                Live Trading Signals
              </span>
            </motion.div>

            {/* Main Title */}
            <div className="mb-8">
              <motion.h1
                className="text-5xl md:text-7xl lg:text-8xl font-black tracking-tight mb-4"
                initial={{ opacity: 0, y: 30 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.3, duration: 0.8 }}
              >
                <span className="text-white">DATA.</span>{" "}
                <span className="gradient-text gradient-text-glow">DRIVEN.</span>{" "}
                <span className="text-white">ALPHA.</span>
              </motion.h1>
              <motion.p
                className="text-xl md:text-2xl text-[#71717a] font-light tracking-wide"
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                transition={{ delay: 0.5, duration: 0.8 }}
              >
                Institutional-Grade Quantitative Trading Terminal
              </motion.p>
            </div>

            {/* Description */}
            <motion.p
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ delay: 0.7, duration: 0.8 }}
              className="max-w-2xl mx-auto text-base md:text-lg text-[#a1a1aa] mb-12 leading-relaxed"
            >
              Machine learning-powered signals, multi-factor valuation models, and real-time analytics.
              Built for traders who demand precision.
            </motion.p>

            {/* CTA Buttons */}
            <motion.div
              initial={{ opacity: 0, y: 30 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.9, duration: 0.6 }}
              className="flex flex-wrap justify-center gap-4"
            >
              <Link href="/emrs" className="glow-button flex items-center gap-3 group px-8 py-4">
                <Zap className="w-5 h-5" />
                <span className="font-semibold">Launch EMRS</span>
                <ArrowRight className="w-4 h-4 group-hover:translate-x-1 transition-transform duration-300" />
              </Link>
              <Link
                href="/dca"
                className="px-8 py-4 rounded-full border border-[rgba(168,85,247,0.3)] text-[#a855f7] hover:text-white hover:border-[rgba(168,85,247,0.6)] hover:bg-[rgba(168,85,247,0.08)] hover:shadow-[0_0_30px_rgba(168,85,247,0.2)] transition-all duration-400 font-semibold flex items-center gap-3"
              >
                <Target className="w-5 h-5" />
                <span>Explore DCA Engine</span>
              </Link>
            </motion.div>
          </motion.div>
        </div>
      </section>

      {/* ============================================
          COMPETITIVE EDGE SECTION
          ============================================ */}
      <section className="relative z-10 px-6 py-24 md:px-12 lg:px-20">
        <div className="max-w-7xl mx-auto">
          <motion.div
            initial="hidden"
            whileInView="visible"
            viewport={{ once: true, margin: "-100px" }}
            variants={fadeInUp}
            className="text-center mb-16"
          >
            <h2 className="text-3xl md:text-4xl font-bold text-white mb-4 tracking-tight">
              Our Competitive Edge
            </h2>
            <p className="text-[#71717a] max-w-2xl mx-auto">
              Rigorously backtested, probability-driven signals with proven market performance
            </p>
          </motion.div>

          <motion.div
            variants={containerVariants}
            initial="hidden"
            whileInView="visible"
            viewport={{ once: true, margin: "-50px" }}
            className="grid md:grid-cols-2 lg:grid-cols-4 gap-6"
          >
            {competitiveEdges.map((edge, index) => {
              const Icon = edge.icon;
              return (
                <motion.div
                  key={index}
                  variants={itemVariants}
                  whileHover={{ y: -8, scale: 1.02 }}
                  className="relative group"
                >
                  <div className="absolute inset-0 rounded-2xl bg-gradient-to-br opacity-0 group-hover:opacity-10 transition-opacity duration-500 blur-xl"
                    style={{ backgroundImage: `linear-gradient(to bottom right, var(--tw-gradient-stops))` }}
                  />
                  <div className="relative p-6 rounded-2xl bg-[rgba(255,255,255,0.02)] border border-[rgba(255,255,255,0.05)] hover:border-[rgba(78,205,196,0.3)] transition-all duration-500 h-full">
                    <div className={`w-12 h-12 rounded-xl bg-gradient-to-br ${edge.gradient} flex items-center justify-center mb-5 shadow-lg group-hover:shadow-[0_0_30px_rgba(78,205,196,0.3)] transition-shadow duration-500`}>
                      <Icon className="w-6 h-6 text-white" />
                    </div>
                    <h3 className="text-lg font-semibold text-white mb-2">{edge.title}</h3>
                    <p className="text-sm text-[#71717a] leading-relaxed">{edge.description}</p>
                  </div>
                </motion.div>
              );
            })}
          </motion.div>
        </div>
      </section>

      {/* ============================================
          STATS BANNER
          ============================================ */}
      <section className="relative z-10 py-16 px-6">
        <div className="max-w-7xl mx-auto">
          <motion.div
            initial="hidden"
            whileInView="visible"
            viewport={{ once: true }}
            variants={scaleIn}
            className="relative rounded-3xl overflow-hidden"
          >
            {/* Gradient Background */}
            <div className="absolute inset-0 bg-gradient-to-r from-[rgba(78,205,196,0.08)] via-[rgba(168,85,247,0.08)] to-[rgba(78,205,196,0.08)]" />
            <div className="absolute inset-0 backdrop-blur-xl" />
            <div className="absolute inset-[1px] rounded-3xl border border-[rgba(255,255,255,0.08)]" />

            <div className="relative grid grid-cols-2 md:grid-cols-4 gap-8 py-12 px-8">
              {stats.map((stat, index) => {
                const counter = useAnimatedCounter(typeof stat.value === "number" ? stat.value : 0);
                return (
                  <motion.div
                    key={index}
                    className="text-center"
                    initial={{ opacity: 0, y: 20 }}
                    whileInView={{ opacity: 1, y: 0 }}
                    viewport={{ once: true }}
                    transition={{ delay: index * 0.1, duration: 0.5 }}
                  >
                    <div ref={counter.ref} className="text-4xl md:text-5xl font-bold text-white mb-2 tracking-tight">
                      {stat.isText ? stat.value : counter.count}
                      {stat.suffix}
                    </div>
                    <div className="text-xs text-[#71717a] uppercase tracking-[0.2em]">
                      {stat.label}
                    </div>
                  </motion.div>
                );
              })}
            </div>
          </motion.div>
        </div>
      </section>

      {/* ============================================
          DATA SOURCES SECTION
          ============================================ */}
      <section className="relative z-10 px-6 py-24 md:px-12 lg:px-20">
        <div className="max-w-7xl mx-auto">
          <motion.div
            initial="hidden"
            whileInView="visible"
            viewport={{ once: true, margin: "-100px" }}
            variants={fadeInUp}
            className="text-center mb-16"
          >
            <h2 className="text-3xl md:text-4xl font-bold text-white mb-4 tracking-tight">
              Data Sources
            </h2>
            <p className="text-[#71717a] max-w-2xl mx-auto">
              Institutional-grade data aggregation powering our analysis
            </p>
          </motion.div>

          <motion.div
            variants={containerVariants}
            initial="hidden"
            whileInView="visible"
            viewport={{ once: true, margin: "-50px" }}
            className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4"
          >
            {dataSources.map((source, index) => {
              const Icon = source.icon;
              return (
                <motion.div
                  key={index}
                  variants={itemVariants}
                  whileHover={{ scale: 1.05, y: -4 }}
                  className="group p-5 rounded-2xl bg-[rgba(255,255,255,0.02)] border border-[rgba(255,255,255,0.05)] hover:border-[rgba(78,205,196,0.3)] hover:bg-[rgba(78,205,196,0.04)] transition-all duration-300 text-center"
                >
                  <div className="w-10 h-10 rounded-xl bg-[rgba(78,205,196,0.1)] flex items-center justify-center mx-auto mb-3 group-hover:bg-[rgba(78,205,196,0.2)] group-hover:shadow-[0_0_20px_rgba(78,205,196,0.2)] transition-all duration-300">
                    <Icon className="w-5 h-5 text-[#4ecdc4]" />
                  </div>
                  <h4 className="text-sm font-semibold text-white mb-1">{source.name}</h4>
                  <p className="text-[10px] text-[#52525b]">{source.description}</p>
                </motion.div>
              );
            })}
          </motion.div>
        </div>
      </section>

      {/* ============================================
          PLATFORM FEATURES SECTION
          ============================================ */}
      <section className="relative z-10 px-6 py-24 md:px-12 lg:px-20">
        <div className="max-w-7xl mx-auto">
          <motion.div
            initial="hidden"
            whileInView="visible"
            viewport={{ once: true, margin: "-100px" }}
            variants={fadeInUp}
            className="text-center mb-16"
          >
            <h2 className="text-3xl md:text-4xl font-bold text-white mb-4 tracking-tight">
              What We Offer
            </h2>
            <p className="text-[#71717a] max-w-2xl mx-auto">
              Advanced analytics platform with institutional-grade specifications
            </p>
          </motion.div>

          <motion.div
            variants={containerVariants}
            initial="hidden"
            whileInView="visible"
            viewport={{ once: true, margin: "-50px" }}
            className="grid md:grid-cols-2 gap-6"
          >
            {platformFeatures.map((feature, index) => {
              const Icon = feature.icon;
              return (
                <motion.div key={feature.name} variants={itemVariants}>
                  <Link href={feature.href} className="block group">
                    <motion.div
                      whileHover={{ scale: 1.02 }}
                      className="relative p-8 rounded-2xl bg-[rgba(255,255,255,0.02)] border border-[rgba(255,255,255,0.05)] hover:border-[rgba(78,205,196,0.3)] transition-all duration-500 overflow-hidden h-full"
                    >
                      {/* Glow Effect */}
                      <div
                        className="absolute top-0 right-0 w-64 h-64 rounded-full opacity-0 group-hover:opacity-20 transition-opacity duration-700 blur-3xl"
                        style={{ background: feature.accent }}
                      />

                      <div className="relative">
                        {/* Header */}
                        <div className="flex items-start justify-between mb-6">
                          <div
                            className="w-14 h-14 rounded-2xl flex items-center justify-center"
                            style={{ background: `${feature.accent}15`, border: `1px solid ${feature.accent}30` }}
                          >
                            <Icon className="w-7 h-7" style={{ color: feature.accent }} />
                          </div>
                          <div className="text-right">
                            <div className="text-[10px] uppercase tracking-[0.15em] text-[#52525b] mb-1">
                              {feature.stats.label}
                            </div>
                            <div className="text-lg font-bold" style={{ color: feature.accent }}>
                              {feature.stats.value}
                            </div>
                          </div>
                        </div>

                        {/* Content */}
                        <div className="mb-6">
                          <div className="text-xs font-semibold tracking-[0.2em] uppercase mb-2" style={{ color: feature.accent }}>
                            {feature.name}
                          </div>
                          <h3 className="text-xl font-bold text-white mb-3">{feature.title}</h3>
                          <p className="text-sm text-[#71717a] leading-relaxed">{feature.description}</p>
                        </div>

                        {/* CTA */}
                        <div className="flex items-center gap-2 text-sm font-medium" style={{ color: feature.accent }}>
                          <span>Explore {feature.name}</span>
                          <ChevronRight className="w-4 h-4 group-hover:translate-x-1 transition-transform duration-300" />
                        </div>
                      </div>
                    </motion.div>
                  </Link>
                </motion.div>
              );
            })}
          </motion.div>
        </div>
      </section>

      {/* ============================================
          WHO WE SERVE SECTION
          ============================================ */}
      <section className="relative z-10 px-6 py-24 md:px-12 lg:px-20">
        <div className="max-w-7xl mx-auto">
          <motion.div
            initial="hidden"
            whileInView="visible"
            viewport={{ once: true, margin: "-100px" }}
            variants={fadeInUp}
            className="text-center mb-16"
          >
            <h2 className="text-3xl md:text-4xl font-bold text-white mb-4 tracking-tight">
              Who We Serve
            </h2>
            <p className="text-[#71717a] max-w-2xl mx-auto">
              Built for real workflows. No fluff—just fast, reliable tools that scale.
            </p>
          </motion.div>

          <motion.div
            variants={containerVariants}
            initial="hidden"
            whileInView="visible"
            viewport={{ once: true, margin: "-50px" }}
            className="grid md:grid-cols-2 gap-8"
          >
            {audienceTypes.map((audience, index) => {
              const Icon = audience.icon;
              return (
                <motion.div
                  key={index}
                  variants={itemVariants}
                  whileHover={{ y: -4 }}
                  className="relative group"
                >
                  <div className="absolute inset-0 rounded-3xl bg-gradient-to-br from-[rgba(78,205,196,0.1)] to-[rgba(168,85,247,0.1)] opacity-0 group-hover:opacity-100 transition-opacity duration-500 blur-xl" />
                  <div className="relative p-8 rounded-3xl bg-[rgba(255,255,255,0.02)] border border-[rgba(255,255,255,0.05)] hover:border-[rgba(78,205,196,0.2)] transition-all duration-500">
                    <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-[#4ecdc4] to-[#a855f7] flex items-center justify-center mb-6 shadow-lg">
                      <Icon className="w-8 h-8 text-white" />
                    </div>
                    <h3 className="text-2xl font-bold text-white mb-3">{audience.title}</h3>
                    <p className="text-[#71717a] mb-6 leading-relaxed">{audience.description}</p>
                    <ul className="space-y-2">
                      {audience.features.map((feature, i) => (
                        <li key={i} className="flex items-center gap-3 text-sm text-[#a1a1aa]">
                          <div className="w-1.5 h-1.5 rounded-full bg-[#4ecdc4]" />
                          {feature}
                        </li>
                      ))}
                    </ul>
                  </div>
                </motion.div>
              );
            })}
          </motion.div>
        </div>
      </section>

      {/* ============================================
          FINAL CTA SECTION
          ============================================ */}
      <section className="relative z-10 px-6 py-32 md:px-12 lg:px-20">
        <div className="max-w-5xl mx-auto">
          <motion.div
            initial="hidden"
            whileInView="visible"
            viewport={{ once: true, margin: "-100px" }}
            variants={scaleIn}
            className="relative rounded-3xl overflow-hidden"
          >
            {/* Gradient Background */}
            <div className="absolute inset-0 bg-gradient-to-br from-[rgba(78,205,196,0.15)] via-[rgba(168,85,247,0.1)] to-[rgba(78,205,196,0.15)]" />
            <div className="absolute inset-0 backdrop-blur-2xl" />

            {/* Animated Glow */}
            <div className="absolute top-0 left-1/2 -translate-x-1/2 w-96 h-96 bg-[#4ecdc4] rounded-full blur-[120px] opacity-20" />
            <div className="absolute bottom-0 right-0 w-64 h-64 bg-[#a855f7] rounded-full blur-[100px] opacity-20" />

            <div className="relative px-8 py-16 md:px-16 md:py-20 text-center">
              <motion.h2
                className="text-4xl md:text-5xl font-bold mb-6"
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ delay: 0.2 }}
              >
                <span className="text-white">Ready to</span>{" "}
                <span className="gradient-text gradient-text-glow">Extract</span>{" "}
                <span className="text-white">Your Alpha?</span>
              </motion.h2>

              <motion.p
                className="text-lg text-[#a1a1aa] mb-10 max-w-2xl mx-auto"
                initial={{ opacity: 0 }}
                whileInView={{ opacity: 1 }}
                viewport={{ once: true }}
                transition={{ delay: 0.3 }}
              >
                The markets never sleep, and neither should your edge. Join traders who've discovered
                the power of data-driven analysis.
              </motion.p>

              <motion.div
                className="flex flex-wrap justify-center gap-4 mb-10"
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ delay: 0.4 }}
              >
                <Link href="/emrs" className="glow-button flex items-center gap-3 group px-8 py-4">
                  <span className="font-semibold">Start Trading Smarter</span>
                  <ArrowRight className="w-4 h-4 group-hover:translate-x-1 transition-transform duration-300" />
                </Link>
                <Link
                  href="/indicators"
                  className="px-8 py-4 rounded-full bg-white/5 border border-white/10 hover:bg-white/10 hover:border-white/20 transition-all duration-300 font-semibold text-white flex items-center gap-3"
                >
                  <Sparkles className="w-5 h-5 text-[#a855f7]" />
                  <span>View Indicators</span>
                </Link>
              </motion.div>

              {/* Trust Indicators */}
              <motion.div
                className="flex flex-wrap justify-center gap-6 text-sm text-[#71717a]"
                initial={{ opacity: 0 }}
                whileInView={{ opacity: 1 }}
                viewport={{ once: true }}
                transition={{ delay: 0.5 }}
              >
                <div className="flex items-center gap-2">
                  <Clock className="w-4 h-4 text-[#4ecdc4]" />
                  <span>Real-time data updates</span>
                </div>
                <div className="flex items-center gap-2">
                  <Shield className="w-4 h-4 text-[#4ecdc4]" />
                  <span>Backtested strategies</span>
                </div>
                <div className="flex items-center gap-2">
                  <Zap className="w-4 h-4 text-[#4ecdc4]" />
                  <span>ML-powered signals</span>
                </div>
              </motion.div>
            </div>
          </motion.div>
        </div>
      </section>
    </div>
  );
}
