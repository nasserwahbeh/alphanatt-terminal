"use client";

import Link from "next/link";
import { motion, useInView } from "framer-motion";
import {
  TrendingUp,
  Target,
  BarChart3,
  ArrowRight,
  Zap,
  Layers,
  Activity,
  Shield,
  Clock,
  LineChart,
} from "lucide-react";
import { useState, useEffect, useRef } from "react";

// ============================================
// ANIMATED COUNTER HOOK
// ============================================

function useAnimatedCounter(end: number, duration: number = 2000) {
  const [count, setCount] = useState(0);
  const [hasStarted, setHasStarted] = useState(false);
  const ref = useRef(null);
  const isInView = useInView(ref, { once: true, margin: "-50px" });

  useEffect(() => {
    if (isInView) setHasStarted(true);
  }, [isInView]);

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
// SVG CHART COMPONENTS
// ============================================

const FairValueChart = () => (
  <svg viewBox="0 0 280 120" className="w-full h-full">
    <defs>
      <linearGradient id="fairValueGrad" x1="0%" y1="0%" x2="0%" y2="100%">
        <stop offset="0%" stopColor="#8b5cf6" stopOpacity="0.3" />
        <stop offset="100%" stopColor="#8b5cf6" stopOpacity="0" />
      </linearGradient>
    </defs>
    {/* Price line */}
    <path
      d="M10 90 Q50 85, 70 70 T120 55 T170 40 T220 50 T270 35"
      fill="none"
      stroke="#8b5cf6"
      strokeWidth="2"
    />
    {/* Fair value band */}
    <path
      d="M10 95 Q50 90, 70 80 T120 65 T170 55 T220 60 T270 45 L270 120 L10 120 Z"
      fill="url(#fairValueGrad)"
    />
    {/* Fair value line */}
    <path
      d="M10 85 Q50 80, 70 65 T120 50 T170 35 T220 45 T270 30"
      fill="none"
      stroke="#06b6d4"
      strokeWidth="2"
      strokeDasharray="4,4"
    />
  </svg>
);

const HeatmapChart = () => (
  <svg viewBox="0 0 280 120" className="w-full h-full">
    {[...Array(8)].map((_, row) =>
      [...Array(14)].map((_, col) => {
        const intensity = Math.random();
        const color = intensity > 0.7 ? "#ef4444" : intensity > 0.4 ? "#f59e0b" : "#22c55e";
        const opacity = 0.3 + intensity * 0.5;
        return (
          <rect
            key={`${row}-${col}`}
            x={col * 20 + 2}
            y={row * 15 + 2}
            width="18"
            height="13"
            fill={color}
            opacity={opacity}
            rx="2"
          />
        );
      })
    )}
  </svg>
);

const MomentumChart = () => (
  <svg viewBox="0 0 280 120" className="w-full h-full">
    {/* Bars */}
    {[35, 45, 30, 60, 75, 55, 80, 65, 90, 70, 85, 95].map((height, i) => (
      <rect
        key={i}
        x={i * 23 + 5}
        y={120 - height}
        width="18"
        height={height}
        fill={height > 70 ? "#22c55e" : height > 50 ? "#8b5cf6" : "#64748b"}
        opacity="0.8"
        rx="3"
      />
    ))}
    {/* Trend line */}
    <path
      d="M14 85 L37 75 L60 88 L83 60 L106 45 L129 55 L152 40 L175 50 L198 30 L221 42 L244 35 L267 25"
      fill="none"
      stroke="#06b6d4"
      strokeWidth="2"
    />
  </svg>
);

// ============================================
// DATA
// ============================================

const chartShowcaseItems = [
  {
    title: "Fair Value Model",
    badge: "Live",
    chart: FairValueChart,
  },
  {
    title: "Liquidation Heatmap",
    badge: "Real-time",
    chart: HeatmapChart,
  },
  {
    title: "Momentum Analysis",
    badge: "ML",
    chart: MomentumChart,
  },
];

const stats = [
  { value: 6, label: "Active Strategies", suffix: "", gradient: "from-violet-400 to-violet-300" },
  { value: 15, label: "Data Sources", suffix: "+", gradient: "from-cyan-400 to-cyan-300" },
  { value: "Daily", label: "Update Frequency", isText: true, gradient: "from-fuchsia-400 to-fuchsia-300" },
  { value: 99, label: "Uptime", suffix: "%", gradient: "from-violet-400 to-cyan-300" },
];

const platformFeatures = [
  {
    name: "EMRS",
    title: "Enhanced Momentum Rotation",
    description: "Adaptive allocation switching between crypto, gold, and cash based on momentum signals.",
    href: "/emrs",
    icon: TrendingUp,
    tag: "Live Signals",
    accent: "#8b5cf6",
  },
  {
    name: "DCA Engine",
    title: "ML-Powered DCA Optimizer",
    description: "Machine learning determines optimal Bitcoin accumulation periods using multi-factor analysis.",
    href: "/dca",
    icon: Target,
    tag: "92% Confidence",
    accent: "#06b6d4",
  },
  {
    name: "Fair Value",
    title: "Composite Valuation Model",
    description: "Three macro regression models weighted dynamically for Bitcoin's fundamental value.",
    href: "/composite-fair-value",
    icon: Layers,
    tag: "3 Models",
    accent: "#d946ef",
  },
  {
    name: "Charts",
    title: "Professional Analytics",
    description: "IV Heatmaps, Seasonality, On-Chain Metrics, and Liquidation visualization tools.",
    href: "/charts",
    icon: BarChart3,
    tag: "5+ Charts",
    accent: "#06b6d4",
  },
];

// ============================================
// MAIN COMPONENT
// ============================================

export default function HomePage() {
  return (
    <div className="min-h-screen relative overflow-hidden">
      {/* Background Orbs */}
      <div className="fixed inset-0 pointer-events-none z-0 overflow-hidden">
        <div className="absolute -top-[30%] -left-[15%] w-[800px] h-[800px] rounded-full bg-violet-600/15 blur-[150px]" />
        <div className="absolute -bottom-[30%] -right-[15%] w-[700px] h-[700px] rounded-full bg-cyan-500/10 blur-[130px]" />
        <div className="absolute top-1/3 left-1/2 -translate-x-1/2 w-[500px] h-[500px] rounded-full bg-fuchsia-500/8 blur-[100px]" />
      </div>

      {/* ============================================
          HERO SECTION - Clean & Bold
          ============================================ */}
      <section className="relative z-10 px-6 pt-36 pb-16 md:px-12 lg:px-20">
        <div className="max-w-6xl mx-auto text-center">
          {/* Badge */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6 }}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-violet-500/10 border border-violet-500/20 mb-8"
          >
            <span className="relative flex h-2 w-2">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-violet-500 opacity-60"></span>
              <span className="relative inline-flex rounded-full h-2 w-2 bg-violet-500"></span>
            </span>
            <span className="text-xs font-medium text-violet-400 tracking-wider uppercase">
              Live Trading Signals
            </span>
          </motion.div>

          {/* Title */}
          <motion.h1
            initial={{ opacity: 0, y: 30 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.8, delay: 0.1 }}
            className="hero-title-massive mb-6"
          >
            <span className="text-white">DATA.</span>{" "}
            <span className="hero-gradient-word">DRIVEN.</span>{" "}
            <span className="text-white">ALPHA.</span>
          </motion.h1>

          {/* Subtitle */}
          <motion.p
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.8, delay: 0.2 }}
            className="text-lg md:text-xl text-slate-400 mb-10 max-w-2xl mx-auto"
          >
            Institutional-grade quantitative analytics powered by machine learning.
          </motion.p>

          {/* Single CTA */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.8, delay: 0.3 }}
            className="mb-8"
          >
            <Link href="/auth/signin">
              <motion.button
                className="glow-button flex items-center gap-3 mx-auto px-10 py-4 text-base"
                whileHover={{ scale: 1.03, y: -2 }}
                whileTap={{ scale: 0.98 }}
              >
                <Zap className="w-5 h-5" />
                <span className="font-semibold">Get Started Free</span>
                <ArrowRight className="w-4 h-4" />
              </motion.button>
            </Link>
          </motion.div>

          {/* Trust Badges */}
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ duration: 0.8, delay: 0.5 }}
            className="trust-badges"
          >
            <div className="trust-badge">
              <Activity className="trust-badge-icon" />
              <span>Real-time Data</span>
            </div>
            <div className="trust-badge">
              <Shield className="trust-badge-icon" />
              <span>Backtested</span>
            </div>
            <div className="trust-badge">
              <Zap className="trust-badge-icon" />
              <span>ML-Powered</span>
            </div>
          </motion.div>
        </div>
      </section>

      {/* ============================================
          FLOATING CHART SHOWCASE
          ============================================ */}
      <section className="relative z-10 px-6 py-16 md:px-12 lg:px-20 overflow-hidden">
        <div className="max-w-6xl mx-auto">
          <motion.div
            initial={{ opacity: 0, y: 60 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, margin: "-100px" }}
            transition={{ duration: 1 }}
            className="chart-showcase-container"
          >
            {chartShowcaseItems.map((item, index) => {
              const ChartComponent = item.chart;
              return (
                <motion.div
                  key={index}
                  className="chart-showcase-card-3d"
                  initial={{ opacity: 0, y: 40 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  viewport={{ once: true }}
                  transition={{ duration: 0.8, delay: index * 0.15 }}
                >
                  <div className="chart-card-window-header">
                    <div className="chart-card-window-dots">
                      <span></span>
                      <span></span>
                      <span></span>
                    </div>
                    <span className="chart-card-window-title">{item.title}</span>
                  </div>
                  <div className="chart-card-content">
                    <ChartComponent />
                    <div className="chart-card-label">
                      <span className="chart-card-label-badge">{item.badge}</span>
                    </div>
                  </div>
                </motion.div>
              );
            })}
          </motion.div>
        </div>
      </section>

      {/* ============================================
          MASSIVE STATS SECTION
          ============================================ */}
      <section className="relative z-10 px-6 py-24 md:px-12 lg:px-20">
        <div className="max-w-6xl mx-auto">
          <motion.div
            initial={{ opacity: 0 }}
            whileInView={{ opacity: 1 }}
            viewport={{ once: true }}
            transition={{ duration: 0.8 }}
            className="stats-massive-container"
          >
            {stats.map((stat, index) => {
              const counter = useAnimatedCounter(typeof stat.value === "number" ? stat.value : 0);
              return (
                <motion.div
                  key={index}
                  className="stat-massive"
                  initial={{ opacity: 0, y: 30 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  viewport={{ once: true }}
                  transition={{ duration: 0.6, delay: index * 0.1 }}
                >
                  <div
                    ref={counter.ref}
                    className={`stat-massive-number bg-gradient-to-br ${stat.gradient} bg-clip-text text-transparent`}
                  >
                    {stat.isText ? stat.value : counter.count}
                    {stat.suffix}
                  </div>
                  <div className="stat-massive-label">{stat.label}</div>
                </motion.div>
              );
            })}
          </motion.div>
        </div>
      </section>

      {/* ============================================
          PLATFORM FEATURES - Premium Cards
          ============================================ */}
      <section className="relative z-10 px-6 py-24 md:px-12 lg:px-20">
        <div className="max-w-6xl mx-auto">
          {/* Section Header */}
          <motion.div
            initial={{ opacity: 0, y: 30 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            transition={{ duration: 0.8 }}
            className="text-center mb-16"
          >
            <span className="text-xs font-semibold tracking-[0.2em] text-violet-400 uppercase mb-4 block">
              Platform
            </span>
            <h2 className="text-3xl md:text-5xl font-bold text-white mb-4">
              Powerful Analytics
            </h2>
            <p className="text-slate-400 max-w-xl mx-auto">
              Professional-grade tools for data-driven trading decisions
            </p>
          </motion.div>

          {/* Feature Cards Grid */}
          <div className="grid md:grid-cols-2 gap-6">
            {platformFeatures.map((feature, index) => {
              const Icon = feature.icon;
              return (
                <motion.div
                  key={feature.name}
                  initial={{ opacity: 0, y: 30 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  viewport={{ once: true }}
                  transition={{ duration: 0.6, delay: index * 0.1 }}
                >
                  <Link href={feature.href} className="block group">
                    <div className="feature-card-premium">
                      {/* Chart Preview Area */}
                      <div className="feature-card-chart-preview flex items-center justify-center">
                        <motion.div
                          className="w-20 h-20 rounded-2xl flex items-center justify-center"
                          style={{ background: `${feature.accent}20`, border: `1px solid ${feature.accent}40` }}
                          whileHover={{ scale: 1.1, rotate: 5 }}
                          transition={{ duration: 0.3 }}
                        >
                          <Icon className="w-10 h-10" style={{ color: feature.accent }} />
                        </motion.div>
                      </div>

                      {/* Card Body */}
                      <div className="feature-card-body">
                        <span className="feature-card-tag" style={{ borderColor: `${feature.accent}40`, color: feature.accent }}>
                          {feature.tag}
                        </span>
                        <h3 className="feature-card-title">{feature.title}</h3>
                        <p className="feature-card-description">{feature.description}</p>
                        <span className="feature-card-link" style={{ color: feature.accent }}>
                          Explore {feature.name}
                          <ArrowRight className="w-4 h-4 group-hover:translate-x-1 transition-transform" />
                        </span>
                      </div>
                    </div>
                  </Link>
                </motion.div>
              );
            })}
          </div>
        </div>
      </section>

      {/* ============================================
          FINAL CTA - Clean & Simple
          ============================================ */}
      <section className="relative z-10 px-6 py-32 md:px-12 lg:px-20">
        <div className="max-w-4xl mx-auto">
          <motion.div
            initial={{ opacity: 0, y: 40 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            transition={{ duration: 0.8 }}
            className="text-center"
          >
            <h2 className="text-4xl md:text-6xl font-bold mb-6">
              <span className="text-white">Ready to Extract</span>{" "}
              <span className="hero-gradient-word">Your Alpha</span>
              <span className="text-white">?</span>
            </h2>

            <p className="text-lg text-slate-400 mb-10 max-w-xl mx-auto">
              Join traders using data-driven analysis to stay ahead of the market.
            </p>

            <motion.div whileHover={{ scale: 1.03 }} whileTap={{ scale: 0.98 }}>
              <Link
                href="/auth/signin"
                className="glow-button inline-flex items-center gap-3 px-12 py-5 text-lg"
              >
                <span className="font-semibold">Get Started</span>
                <ArrowRight className="w-5 h-5" />
              </Link>
            </motion.div>

            {/* Trust Footer */}
            <div className="mt-10 flex flex-wrap justify-center gap-6 text-sm text-slate-500">
              <div className="flex items-center gap-2">
                <Clock className="w-4 h-4 text-violet-500" />
                <span>Real-time updates</span>
              </div>
              <div className="flex items-center gap-2">
                <Shield className="w-4 h-4 text-violet-500" />
                <span>Backtested strategies</span>
              </div>
              <div className="flex items-center gap-2">
                <LineChart className="w-4 h-4 text-violet-500" />
                <span>Multi-factor analysis</span>
              </div>
            </div>
          </motion.div>
        </div>
      </section>
    </div>
  );
}
