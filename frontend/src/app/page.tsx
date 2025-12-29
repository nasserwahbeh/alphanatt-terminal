"use client";

import Link from "next/link";
import { motion, Variants, useInView, useScroll, useTransform } from "framer-motion";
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
  User,
  Briefcase,
  ChevronRight,
  BarChart2,
  TrendingDown,
  Wallet,
} from "lucide-react";
import { useState, useEffect, useRef } from "react";

// ============================================
// ANIMATION VARIANTS - Enhanced with more dynamic effects
// ============================================

const containerVariants: Variants = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: {
      staggerChildren: 0.08,
      delayChildren: 0.15,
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
      duration: 0.7,
      ease: [0.23, 1, 0.32, 1],
    },
  },
};

const fadeInUp: Variants = {
  hidden: { opacity: 0, y: 60 },
  visible: {
    opacity: 1,
    y: 0,
    transition: { duration: 1, ease: [0.23, 1, 0.32, 1] },
  },
};

const fadeInScale: Variants = {
  hidden: { opacity: 0, scale: 0.8 },
  visible: {
    opacity: 1,
    scale: 1,
    transition: { duration: 0.8, ease: [0.23, 1, 0.32, 1] },
  },
};

const slideInLeft: Variants = {
  hidden: { opacity: 0, x: -80 },
  visible: {
    opacity: 1,
    x: 0,
    transition: { duration: 0.8, ease: [0.23, 1, 0.32, 1] },
  },
};

const slideInRight: Variants = {
  hidden: { opacity: 0, x: 80 },
  visible: {
    opacity: 1,
    x: 0,
    transition: { duration: 0.8, ease: [0.23, 1, 0.32, 1] },
  },
};

const rotateIn: Variants = {
  hidden: { opacity: 0, rotate: -10, scale: 0.9 },
  visible: {
    opacity: 1,
    rotate: 0,
    scale: 1,
    transition: { duration: 0.8, ease: [0.23, 1, 0.32, 1] },
  },
};

// ============================================
// ANIMATED COUNTER HOOK
// ============================================

function useAnimatedCounter(end: number, duration: number = 2500, startOnView: boolean = true) {
  const [count, setCount] = useState(0);
  const [hasStarted, setHasStarted] = useState(!startOnView);
  const ref = useRef(null);
  const isInView = useInView(ref, { once: true, margin: "-100px" });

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
      const easeOut = 1 - Math.pow(1 - progress, 4);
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
// FLOATING PARTICLES COMPONENT
// ============================================

function FloatingParticles({ count = 20 }: { count?: number }) {
  const [particles, setParticles] = useState<Array<{
    id: number;
    left: string;
    delay: string;
    duration: string;
    size: number;
  }>>([]);

  useEffect(() => {
    const newParticles = Array.from({ length: count }, (_, i) => ({
      id: i,
      left: `${Math.random() * 100}%`,
      delay: `${Math.random() * 8}s`,
      duration: `${6 + Math.random() * 6}s`,
      size: 2 + Math.random() * 4,
    }));
    setParticles(newParticles);
  }, [count]);

  return (
    <div className="particle-container">
      {particles.map((p) => (
        <div
          key={p.id}
          className="particle"
          style={{
            left: p.left,
            bottom: 0,
            width: p.size,
            height: p.size,
            animationDelay: p.delay,
            animationDuration: p.duration,
          }}
        />
      ))}
    </div>
  );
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
  const [mousePosition, setMousePosition] = useState({ x: 0, y: 0 });
  const heroRef = useRef<HTMLDivElement>(null);
  const { scrollYProgress } = useScroll();
  const heroY = useTransform(scrollYProgress, [0, 0.5], [0, -100]);
  const heroOpacity = useTransform(scrollYProgress, [0, 0.3], [1, 0]);

  useEffect(() => {
    setStars(generateStars(150));
  }, []);

  useEffect(() => {
    const handleMouseMove = (e: MouseEvent) => {
      setMousePosition({ x: e.clientX, y: e.clientY });
    };
    window.addEventListener("mousemove", handleMouseMove);
    return () => window.removeEventListener("mousemove", handleMouseMove);
  }, []);

  return (
    <div className="min-h-screen relative overflow-hidden">
      {/* Animated Background Grid */}
      <div className="animated-grid" />

      {/* Floating Glow Orbs */}
      <div className="glow-orb glow-orb-1" />
      <div className="glow-orb glow-orb-2" />
      <div className="glow-orb glow-orb-3" />

      {/* Space Background */}
      <div className="hero-space-bg">
        <div className="space-gradient" />
        <div className="space-haze" />
        <div className="morphing-gradient" />
        <div className="stars-container">
          {stars.map((star) => (
            <motion.div
              key={star.id}
              className={`star ${star.sizeClass}`}
              style={{
                left: star.left,
                top: star.top,
                "--twinkle-duration": star.twinkleDuration,
                "--twinkle-delay": star.twinkleDelay,
                "--star-opacity": star.opacity,
              } as React.CSSProperties}
              initial={{ opacity: 0, scale: 0 }}
              animate={{ opacity: star.opacity, scale: 1 }}
              transition={{ delay: Math.random() * 2, duration: 1 }}
            />
          ))}
        </div>
        <div className="planet-horizon" />
      </div>

      {/* ============================================
          HERO SECTION
          ============================================ */}
      <motion.section
        ref={heroRef}
        style={{ y: heroY, opacity: heroOpacity }}
        className="relative z-10 px-6 pt-32 pb-24 md:px-12 lg:px-20"
      >
        <div className="max-w-7xl mx-auto">
          <motion.div
            initial={{ opacity: 0, y: 50 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 1.2, ease: [0.23, 1, 0.32, 1] }}
            className="text-center"
          >
            {/* Badge with breathing glow */}
            <motion.div
              initial={{ opacity: 0, scale: 0.5, y: -20 }}
              animate={{ opacity: 1, scale: 1, y: 0 }}
              transition={{ delay: 0.2, duration: 0.8, type: "spring", bounce: 0.4 }}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-full bg-[rgba(78,205,196,0.06)] border border-[rgba(78,205,196,0.2)] mb-10 breathing-glow"
            >
              <span className="relative flex h-2.5 w-2.5">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-[#4ecdc4] opacity-75"></span>
                <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-[#4ecdc4]"></span>
              </span>
              <span className="text-xs font-semibold text-[#4ecdc4] tracking-[0.15em] uppercase">
                Live Trading Signals
              </span>
            </motion.div>

            {/* Main Title with staggered reveal */}
            <div className="mb-8 overflow-hidden">
              <motion.h1
                className="text-5xl md:text-7xl lg:text-8xl font-black tracking-tight mb-4"
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                transition={{ delay: 0.3 }}
              >
                <motion.span
                  className="inline-block text-white"
                  initial={{ y: 100, opacity: 0 }}
                  animate={{ y: 0, opacity: 1 }}
                  transition={{ delay: 0.4, duration: 0.8, ease: [0.23, 1, 0.32, 1] }}
                >
                  DATA.
                </motion.span>{" "}
                <motion.span
                  className="inline-block shimmer-text"
                  initial={{ y: 100, opacity: 0 }}
                  animate={{ y: 0, opacity: 1 }}
                  transition={{ delay: 0.5, duration: 0.8, ease: [0.23, 1, 0.32, 1] }}
                  style={{
                    filter: "drop-shadow(0 0 60px rgba(78, 205, 196, 0.5)) drop-shadow(0 0 120px rgba(168, 85, 247, 0.3))",
                  }}
                >
                  DRIVEN.
                </motion.span>{" "}
                <motion.span
                  className="inline-block text-white"
                  initial={{ y: 100, opacity: 0 }}
                  animate={{ y: 0, opacity: 1 }}
                  transition={{ delay: 0.6, duration: 0.8, ease: [0.23, 1, 0.32, 1] }}
                >
                  ALPHA.
                </motion.span>
              </motion.h1>
              <motion.p
                className="text-xl md:text-2xl text-[#71717a] font-light tracking-wide"
                initial={{ opacity: 0, y: 30 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.7, duration: 0.8 }}
              >
                Institutional-Grade Quantitative Trading Terminal
              </motion.p>
            </div>

            {/* Description with fade */}
            <motion.p
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.9, duration: 0.8 }}
              className="max-w-2xl mx-auto text-base md:text-lg text-[#a1a1aa] mb-12 leading-relaxed"
            >
              Machine learning-powered signals, multi-factor valuation models, and real-time analytics.
              Built for traders who demand precision.
            </motion.p>

            {/* CTA Buttons with enhanced hover */}
            <motion.div
              initial={{ opacity: 0, y: 40 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 1.1, duration: 0.8 }}
              className="flex flex-wrap justify-center gap-4"
            >
              <motion.div whileHover={{ scale: 1.05, y: -2 }} whileTap={{ scale: 0.98 }}>
                <Link href="/auth/signin" className="glow-button flex items-center gap-3 group px-8 py-4">
                  <Zap className="w-5 h-5 icon-bounce" />
                  <span className="font-semibold">Join Now</span>
                  <ArrowRight className="w-4 h-4 group-hover:translate-x-2 transition-transform duration-300" />
                </Link>
              </motion.div>
              <motion.div whileHover={{ scale: 1.05, y: -2 }} whileTap={{ scale: 0.98 }}>
                <Link
                  href="/auth/signin"
                  className="px-8 py-4 rounded-full border border-[rgba(168,85,247,0.3)] text-[#a855f7] hover:text-white hover:border-[rgba(168,85,247,0.6)] hover:bg-[rgba(168,85,247,0.08)] hover:shadow-[0_0_40px_rgba(168,85,247,0.3)] transition-all duration-400 font-semibold flex items-center gap-3"
                >
                  <User className="w-5 h-5" />
                  <span>Sign In</span>
                </Link>
              </motion.div>
              <motion.div whileHover={{ scale: 1.05, y: -2 }} whileTap={{ scale: 0.98 }}>
                <Link
                  href="/auth/signin"
                  className="px-8 py-4 rounded-full border border-[rgba(34,211,238,0.3)] text-[#22d3ee] hover:text-white hover:border-[rgba(34,211,238,0.6)] hover:bg-[rgba(34,211,238,0.08)] hover:shadow-[0_0_40px_rgba(34,211,238,0.3)] transition-all duration-400 font-semibold flex items-center gap-3"
                >
                  <Sparkles className="w-5 h-5" />
                  <span>Create an Account</span>
                </Link>
              </motion.div>
            </motion.div>

            {/* Free account badge */}
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ delay: 1.3, duration: 0.8 }}
              className="flex justify-center mt-6"
            >
              <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-[rgba(78,205,196,0.06)] border border-[rgba(78,205,196,0.15)]">
                <span className="text-xs text-[#4ecdc4]">✓</span>
                <span className="text-xs text-[#a1a1aa]">Free to join</span>
                <span className="text-xs text-[#52525b]">•</span>
                <span className="text-xs text-[#a1a1aa]">No credit card required</span>
              </div>
            </motion.div>
          </motion.div>
        </div>

        {/* Floating Particles in Hero */}
        <FloatingParticles count={15} />
      </motion.section>

      {/* Section Divider */}
      <div className="section-divider max-w-4xl mx-auto" />

      {/* ============================================
          COMPETITIVE EDGE SECTION
          ============================================ */}
      <section className="relative z-10 px-6 py-24 md:px-12 lg:px-20 scan-line">
        <div className="max-w-7xl mx-auto">
          <motion.div
            initial="hidden"
            whileInView="visible"
            viewport={{ once: true, margin: "-100px" }}
            variants={fadeInUp}
            className="text-center mb-16"
          >
            <motion.span
              className="inline-block text-xs font-semibold tracking-[0.3em] text-[#4ecdc4] uppercase mb-4"
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
            >
              Why Choose Us
            </motion.span>
            <h2 className="text-3xl md:text-5xl font-bold text-white mb-4 tracking-tight">
              Our Competitive Edge
            </h2>
            <p className="text-[#71717a] max-w-2xl mx-auto text-lg">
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
                  whileHover={{ y: -12, scale: 1.03 }}
                  className="relative group card-shine"
                >
                  <div className="absolute inset-0 rounded-2xl bg-gradient-to-br opacity-0 group-hover:opacity-20 transition-opacity duration-700 blur-2xl" />
                  <div className="relative p-7 rounded-2xl bg-[rgba(255,255,255,0.02)] border border-[rgba(255,255,255,0.05)] hover:border-[rgba(78,205,196,0.4)] transition-all duration-500 h-full hover:shadow-[0_0_60px_rgba(78,205,196,0.15)]">
                    <motion.div
                      className={`w-14 h-14 rounded-xl bg-gradient-to-br ${edge.gradient} flex items-center justify-center mb-5 shadow-lg`}
                      whileHover={{ rotate: [0, -10, 10, 0], scale: 1.1 }}
                      transition={{ duration: 0.5 }}
                    >
                      <Icon className="w-7 h-7 text-white" />
                    </motion.div>
                    <h3 className="text-lg font-semibold text-white mb-3 group-hover:text-[#4ecdc4] transition-colors duration-300">{edge.title}</h3>
                    <p className="text-sm text-[#71717a] leading-relaxed">{edge.description}</p>
                  </div>
                </motion.div>
              );
            })}
          </motion.div>
        </div>
      </section>

      {/* Section Divider */}
      <div className="section-divider max-w-4xl mx-auto" />

      {/* ============================================
          STATS BANNER
          ============================================ */}
      <section className="relative z-10 py-20 px-6">
        <div className="max-w-7xl mx-auto">
          <motion.div
            initial="hidden"
            whileInView="visible"
            viewport={{ once: true }}
            variants={fadeInScale}
            className="relative rounded-3xl overflow-hidden breathing-glow"
          >
            {/* Animated Background */}
            <div className="absolute inset-0 bg-gradient-to-r from-[rgba(78,205,196,0.1)] via-[rgba(168,85,247,0.1)] to-[rgba(78,205,196,0.1)]" />
            <div className="absolute inset-0 backdrop-blur-2xl" />
            <div className="absolute inset-0 wave-bg" />
            <div className="absolute inset-[1px] rounded-3xl border border-[rgba(255,255,255,0.1)]" />

            <div className="relative grid grid-cols-2 md:grid-cols-4 gap-8 py-14 px-10">
              {stats.map((stat, index) => {
                const counter = useAnimatedCounter(typeof stat.value === "number" ? stat.value : 0);
                return (
                  <motion.div
                    key={index}
                    className="text-center"
                    initial={{ opacity: 0, scale: 0.5 }}
                    whileInView={{ opacity: 1, scale: 1 }}
                    viewport={{ once: true }}
                    transition={{ delay: index * 0.15, duration: 0.6, type: "spring", bounce: 0.4 }}
                  >
                    <div
                      ref={counter.ref}
                      className="text-5xl md:text-6xl font-bold text-white mb-3 tracking-tight counter-glow"
                    >
                      {stat.isText ? stat.value : counter.count}
                      {stat.suffix}
                    </div>
                    <div className="text-xs text-[#71717a] uppercase tracking-[0.25em]">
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
            <motion.span
              className="inline-block text-xs font-semibold tracking-[0.3em] text-[#a855f7] uppercase mb-4"
              initial={{ opacity: 0 }}
              whileInView={{ opacity: 1 }}
              viewport={{ once: true }}
            >
              Powering Our Analysis
            </motion.span>
            <h2 className="text-3xl md:text-5xl font-bold text-white mb-4 tracking-tight">
              Data Sources
            </h2>
            <p className="text-[#71717a] max-w-2xl mx-auto text-lg">
              Institutional-grade data aggregation powering our analysis
            </p>
          </motion.div>

          <motion.div
            variants={containerVariants}
            initial="hidden"
            whileInView="visible"
            viewport={{ once: true, margin: "-50px" }}
            className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-5"
          >
            {dataSources.map((source, index) => {
              const Icon = source.icon;
              return (
                <motion.div
                  key={index}
                  variants={itemVariants}
                  whileHover={{ scale: 1.08, y: -8, rotate: 1 }}
                  className="group p-6 rounded-2xl bg-[rgba(255,255,255,0.02)] border border-[rgba(255,255,255,0.05)] hover:border-[rgba(78,205,196,0.4)] hover:bg-[rgba(78,205,196,0.06)] transition-all duration-300 text-center card-shine"
                >
                  <motion.div
                    className="w-12 h-12 rounded-xl bg-[rgba(78,205,196,0.1)] flex items-center justify-center mx-auto mb-4"
                    whileHover={{ rotate: 360 }}
                    transition={{ duration: 0.6 }}
                  >
                    <Icon className="w-6 h-6 text-[#4ecdc4] group-hover:drop-shadow-[0_0_8px_rgba(78,205,196,0.8)]" />
                  </motion.div>
                  <h4 className="text-sm font-semibold text-white mb-1 group-hover:text-[#4ecdc4] transition-colors">{source.name}</h4>
                  <p className="text-[10px] text-[#52525b] group-hover:text-[#71717a] transition-colors">{source.description}</p>
                </motion.div>
              );
            })}
          </motion.div>
        </div>
      </section>

      {/* Section Divider */}
      <div className="section-divider max-w-4xl mx-auto" />

      {/* ============================================
          PLATFORM FEATURES SECTION
          ============================================ */}
      <section className="relative z-10 px-6 py-24 md:px-12 lg:px-20">
        <FloatingParticles count={10} />
        <div className="max-w-7xl mx-auto">
          <motion.div
            initial="hidden"
            whileInView="visible"
            viewport={{ once: true, margin: "-100px" }}
            variants={fadeInUp}
            className="text-center mb-16"
          >
            <motion.span
              className="inline-block text-xs font-semibold tracking-[0.3em] text-[#22d3ee] uppercase mb-4"
              initial={{ opacity: 0 }}
              whileInView={{ opacity: 1 }}
              viewport={{ once: true }}
            >
              Platform Modules
            </motion.span>
            <h2 className="text-3xl md:text-5xl font-bold text-white mb-4 tracking-tight">
              What We Offer
            </h2>
            <p className="text-[#71717a] max-w-2xl mx-auto text-lg">
              Advanced analytics platform with institutional-grade specifications
            </p>
          </motion.div>

          <motion.div
            variants={containerVariants}
            initial="hidden"
            whileInView="visible"
            viewport={{ once: true, margin: "-50px" }}
            className="grid md:grid-cols-2 gap-8"
          >
            {platformFeatures.map((feature, index) => {
              const Icon = feature.icon;
              const isLeft = index % 2 === 0;
              return (
                <motion.div
                  key={feature.name}
                  variants={isLeft ? slideInLeft : slideInRight}
                  custom={index}
                >
                  <Link href={feature.href} className="block group">
                    <motion.div
                      whileHover={{ scale: 1.03, y: -8 }}
                      className="relative p-8 rounded-3xl bg-[rgba(255,255,255,0.02)] border border-[rgba(255,255,255,0.05)] hover:border-[rgba(78,205,196,0.3)] transition-all duration-500 overflow-hidden h-full card-shine"
                    >
                      {/* Animated Glow Effect */}
                      <motion.div
                        className="absolute top-0 right-0 w-80 h-80 rounded-full blur-[100px] opacity-0 group-hover:opacity-30 transition-opacity duration-700"
                        style={{ background: feature.accent }}
                        animate={{ rotate: 360 }}
                        transition={{ duration: 20, repeat: Infinity, ease: "linear" }}
                      />

                      <div className="relative">
                        {/* Header */}
                        <div className="flex items-start justify-between mb-6">
                          <motion.div
                            className="w-16 h-16 rounded-2xl flex items-center justify-center"
                            style={{ background: `${feature.accent}18`, border: `1px solid ${feature.accent}40` }}
                            whileHover={{ rotate: [0, -5, 5, 0], scale: 1.1 }}
                            transition={{ duration: 0.4 }}
                          >
                            <Icon className="w-8 h-8" style={{ color: feature.accent }} />
                          </motion.div>
                          <div className="text-right">
                            <div className="text-[10px] uppercase tracking-[0.15em] text-[#52525b] mb-1">
                              {feature.stats.label}
                            </div>
                            <motion.div
                              className="text-xl font-bold"
                              style={{ color: feature.accent }}
                              animate={{ opacity: [1, 0.7, 1] }}
                              transition={{ duration: 2, repeat: Infinity }}
                            >
                              {feature.stats.value}
                            </motion.div>
                          </div>
                        </div>

                        {/* Content */}
                        <div className="mb-6">
                          <div className="text-xs font-semibold tracking-[0.2em] uppercase mb-2" style={{ color: feature.accent }}>
                            {feature.name}
                          </div>
                          <h3 className="text-xl font-bold text-white mb-3 group-hover:text-[#4ecdc4] transition-colors duration-300">{feature.title}</h3>
                          <p className="text-sm text-[#71717a] leading-relaxed">{feature.description}</p>
                        </div>

                        {/* CTA */}
                        <motion.div
                          className="flex items-center gap-2 text-sm font-medium"
                          style={{ color: feature.accent }}
                          whileHover={{ x: 5 }}
                        >
                          <span>Explore {feature.name}</span>
                          <ChevronRight className="w-4 h-4 group-hover:translate-x-2 transition-transform duration-300" />
                        </motion.div>
                      </div>
                    </motion.div>
                  </Link>
                </motion.div>
              );
            })}
          </motion.div>
        </div>
      </section>

      {/* Section Divider */}
      <div className="section-divider max-w-4xl mx-auto" />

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
            <motion.span
              className="inline-block text-xs font-semibold tracking-[0.3em] text-[#f472b6] uppercase mb-4"
              initial={{ opacity: 0 }}
              whileInView={{ opacity: 1 }}
              viewport={{ once: true }}
            >
              Built For You
            </motion.span>
            <h2 className="text-3xl md:text-5xl font-bold text-white mb-4 tracking-tight">
              Who We Serve
            </h2>
            <p className="text-[#71717a] max-w-2xl mx-auto text-lg">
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
                  variants={index === 0 ? slideInLeft : slideInRight}
                  whileHover={{ y: -8 }}
                  className="relative group"
                >
                  <div className="absolute inset-0 rounded-3xl bg-gradient-to-br from-[rgba(78,205,196,0.15)] to-[rgba(168,85,247,0.15)] opacity-0 group-hover:opacity-100 transition-opacity duration-700 blur-2xl" />
                  <div className="relative p-10 rounded-3xl bg-[rgba(255,255,255,0.02)] border border-[rgba(255,255,255,0.05)] hover:border-[rgba(78,205,196,0.25)] transition-all duration-500 card-shine">
                    <motion.div
                      className="w-18 h-18 rounded-2xl bg-gradient-to-br from-[#4ecdc4] to-[#a855f7] flex items-center justify-center mb-6 shadow-lg w-[72px] h-[72px]"
                      whileHover={{ rotate: [0, 10, -10, 0], scale: 1.1 }}
                      transition={{ duration: 0.5 }}
                    >
                      <Icon className="w-9 h-9 text-white" />
                    </motion.div>
                    <h3 className="text-2xl font-bold text-white mb-3 group-hover:text-[#4ecdc4] transition-colors duration-300">{audience.title}</h3>
                    <p className="text-[#71717a] mb-6 leading-relaxed">{audience.description}</p>
                    <ul className="space-y-3">
                      {audience.features.map((feature, i) => (
                        <motion.li
                          key={i}
                          className="flex items-center gap-3 text-sm text-[#a1a1aa]"
                          initial={{ opacity: 0, x: -20 }}
                          whileInView={{ opacity: 1, x: 0 }}
                          viewport={{ once: true }}
                          transition={{ delay: i * 0.1 }}
                        >
                          <motion.div
                            className="w-2 h-2 rounded-full bg-[#4ecdc4]"
                            animate={{ scale: [1, 1.3, 1] }}
                            transition={{ duration: 2, repeat: Infinity, delay: i * 0.2 }}
                          />
                          {feature}
                        </motion.li>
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
        <FloatingParticles count={25} />
        <div className="max-w-5xl mx-auto">
          <motion.div
            initial="hidden"
            whileInView="visible"
            viewport={{ once: true, margin: "-100px" }}
            variants={fadeInScale}
            className="relative rounded-3xl overflow-hidden"
          >
            {/* Animated Gradient Background */}
            <div className="absolute inset-0 bg-gradient-to-br from-[rgba(78,205,196,0.15)] via-[rgba(168,85,247,0.1)] to-[rgba(78,205,196,0.15)]" />
            <div className="absolute inset-0 backdrop-blur-3xl" />
            <div className="morphing-gradient" />

            {/* Animated Glow Orbs */}
            <motion.div
              className="absolute top-0 left-1/2 -translate-x-1/2 w-[500px] h-[500px] bg-[#4ecdc4] rounded-full blur-[150px] opacity-20"
              animate={{ scale: [1, 1.2, 1], opacity: [0.15, 0.25, 0.15] }}
              transition={{ duration: 8, repeat: Infinity }}
            />
            <motion.div
              className="absolute bottom-0 right-0 w-72 h-72 bg-[#a855f7] rounded-full blur-[120px] opacity-20"
              animate={{ scale: [1, 1.3, 1], x: [0, 20, 0] }}
              transition={{ duration: 10, repeat: Infinity }}
            />

            <div className="relative px-8 py-20 md:px-16 md:py-24 text-center">
              <motion.h2
                className="text-4xl md:text-6xl font-bold mb-6"
                initial={{ opacity: 0, y: 30 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ delay: 0.2, duration: 0.8 }}
              >
                <span className="text-white">Ready to</span>{" "}
                <span className="shimmer-text" style={{ filter: "drop-shadow(0 0 40px rgba(78,205,196,0.5))" }}>Extract</span>{" "}
                <span className="text-white">Your Alpha?</span>
              </motion.h2>

              <motion.p
                className="text-lg md:text-xl text-[#a1a1aa] mb-12 max-w-2xl mx-auto"
                initial={{ opacity: 0 }}
                whileInView={{ opacity: 1 }}
                viewport={{ once: true }}
                transition={{ delay: 0.4 }}
              >
                The markets never sleep, and neither should your edge. Join traders who've discovered
                the power of data-driven analysis.
              </motion.p>

              <motion.div
                className="flex flex-wrap justify-center gap-5 mb-12"
                initial={{ opacity: 0, y: 30 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ delay: 0.5 }}
              >
                <motion.div whileHover={{ scale: 1.05 }} whileTap={{ scale: 0.98 }}>
                  <Link href="/auth/signin" className="glow-button flex items-center gap-3 group px-10 py-5 text-lg">
                    <span className="font-semibold">Get Started</span>
                    <ArrowRight className="w-5 h-5 group-hover:translate-x-2 transition-transform duration-300" />
                  </Link>
                </motion.div>
                <motion.div whileHover={{ scale: 1.05 }} whileTap={{ scale: 0.98 }}>
                  <Link
                    href="/indicators"
                    className="px-10 py-5 text-lg rounded-full bg-white/5 border border-white/10 hover:bg-white/10 hover:border-white/25 transition-all duration-300 font-semibold text-white flex items-center gap-3 hover:shadow-[0_0_40px_rgba(168,85,247,0.2)]"
                  >
                    <Sparkles className="w-5 h-5 text-[#a855f7]" />
                    <span>View Indicators</span>
                  </Link>
                </motion.div>
              </motion.div>

              {/* Trust Indicators */}
              <motion.div
                className="flex flex-wrap justify-center gap-8 text-sm text-[#71717a]"
                initial={{ opacity: 0 }}
                whileInView={{ opacity: 1 }}
                viewport={{ once: true }}
                transition={{ delay: 0.6 }}
              >
                {[
                  { icon: Clock, text: "Real-time data updates" },
                  { icon: Shield, text: "Backtested strategies" },
                  { icon: Zap, text: "ML-powered signals" },
                ].map((item, i) => (
                  <motion.div
                    key={i}
                    className="flex items-center gap-2"
                    whileHover={{ scale: 1.05, color: "#4ecdc4" }}
                  >
                    <item.icon className="w-4 h-4 text-[#4ecdc4]" />
                    <span>{item.text}</span>
                  </motion.div>
                ))}
              </motion.div>
            </div>
          </motion.div>
        </div>
      </section>
    </div>
  );
}
