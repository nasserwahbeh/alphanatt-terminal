"use client";

import Link from "next/link";
import Image from "next/image";
import { motion } from "framer-motion";
import { ArrowRight, Check, Zap, Crown, ExternalLink, Lock } from "lucide-react";
import { useMemo } from "react";

// ============================================
// GENERATE STARS (memoized to prevent re-render)
// ============================================

function useStars(count: number = 100) {
  return useMemo(() =>
    Array.from({ length: count }, (_, i) => ({
      id: i,
      left: Math.random() * 100,
      top: Math.random() * 85, // Keep stars in upper 85%
      size: Math.random() * 2 + 1,
      duration: Math.random() * 3 + 2, // 2-5s
      delay: Math.random() * 5,
    })),
    [count]
  );
}

// ============================================
// PRODUCT DATA - Kiyotaka style with logo + brand
// ============================================

const products = [
  {
    brand: "Alphanatt",
    title: "Charts",
    description: "Powered by our proprietary charting engine, capable of rendering real-time market microstructure, order-book heatmaps, and every layer of aggregated market data in one unified view.",
    href: "/charts",
    image: "/charts/mvrv-momentum.png",
    wide: false,
    // Chart line icon SVG
    icon: (
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" className="product-card-logo">
        <path d="M3 3v18h18" />
        <path d="M7 12l4-4 4 4 5-5" />
      </svg>
    ),
  },
  {
    brand: "Alphanatt",
    title: "Indicators",
    description: "A collection of proprietary indicators designed for professional traders. From momentum oscillators to on-chain metrics, each indicator is built for precision and clarity.",
    href: "/indicators",
    image: "/indicators/holographic-market-microstructure.png",
    wide: false,
    // Layers/stack icon SVG
    icon: (
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" className="product-card-logo">
        <path d="M12 2L2 7l10 5 10-5-10-5z" />
        <path d="M2 17l10 5 10-5" />
        <path d="M2 12l10 5 10-5" />
      </svg>
    ),
  },
  {
    brand: "Alphanatt",
    title: "Premium Tools",
    description: "Unlock quantitative trading systems: EMRS rotation strategy for crypto majors, DCA Engine with Z-score valuation timing, and Fair Value models combining M2 money supply with on-chain metrics.",
    href: "/pricing",
    image: "/premium/premium-tools.png",
    wide: true,
    premium: true,
    // Crown icon SVG
    icon: (
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" className="product-card-logo">
        <path d="M2 4l3 12h14l3-12-6 7-4-7-4 7-6-7z" />
        <path d="M4 18h16v2H4z" />
      </svg>
    ),
  },
];

const steps = [
  {
    number: "01",
    title: "Connect",
    description: "Sign up in 30 seconds. No credit card required.",
  },
  {
    number: "02",
    title: "Analyze",
    description: "Access charts, heatmaps, and quantitative analytics tools.",
  },
  {
    number: "03",
    title: "Execute",
    description: "Make data-driven decisions with confidence.",
  },
];

// ============================================
// MAIN COMPONENT
// ============================================

export default function HomePage() {
  const stars = useStars(100);

  return (
    <div className="min-h-screen relative">
      {/* ============================================
          KIYOTAKA-STYLE HERO
          ============================================ */}
      <section className="hero-kiyotaka">
        {/* Gradient Sky Background */}
        <div className="hero-sky" />

        {/* Floating Gradient Orbs */}
        <div className="hero-orbs">
          <div className="hero-orb hero-orb-1" />
          <div className="hero-orb hero-orb-2" />
          <div className="hero-orb hero-orb-3" />
          <div className="hero-orb hero-orb-4" />
        </div>

        {/* Twinkling Stars */}
        <div className="stars-container">
          {stars.map((star) => (
            <div
              key={star.id}
              className="star"
              style={{
                left: `${star.left}%`,
                top: `${star.top}%`,
                width: `${star.size}px`,
                height: `${star.size}px`,
                // @ts-ignore
                "--duration": `${star.duration}s`,
                "--delay": `${star.delay}s`,
              } as React.CSSProperties}
            />
          ))}
        </div>

        {/* Curved Horizon with Glow */}
        <div className="horizon" />
        <div className="horizon-glow" />

        {/* Fade to next section */}
        <div className="hero-fade-bottom" />

        {/* Hero Content */}
        <motion.div
          className="hero-content-centered"
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 1, ease: [0.23, 1, 0.32, 1] }}
        >
          <h1 className="hero-title-kiyotaka">
            Escape the gravity of <em>average</em>
          </h1>

          <p className="hero-subtitle-kiyotaka">
            Why follow the herd's pull when you have the force to break away?
          </p>

          <Link href="/auth/signin">
            <motion.button
              className="hero-cta-light"
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
            >
              <span>Get Started</span>
            </motion.button>
          </Link>
        </motion.div>
      </section>

      {/* ============================================
          PRODUCT SHOWCASE
          ============================================ */}
      <section className="product-section">
        <motion.div
          className="product-section-header"
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.6 }}
        >
          <span className="product-section-label">Platform</span>
          <h2 className="product-section-title">Professional Analytics</h2>
          <p className="product-section-subtitle">
            Institutional-grade tools for data-driven trading decisions
          </p>
        </motion.div>

        <div className="product-grid">
          {products.map((product, index) => {
            // Alternate slide direction: left for even indices, right for odd
            const slideDirection = index % 2 === 0 ? -50 : 50;
            const isWide = 'wide' in product && product.wide;
            const isPremium = 'premium' in product && product.premium;

            return (
              <motion.div
                key={product.title}
                initial={{ opacity: 0, x: isWide ? 0 : slideDirection, y: isWide ? 30 : 0 }}
                whileInView={{ opacity: 1, x: 0, y: 0 }}
                viewport={{ once: true, margin: "-100px" }}
                transition={{
                  duration: 0.7,
                  delay: index * 0.15,
                  ease: [0.23, 1, 0.32, 1]
                }}
                className={isWide ? "md:col-span-2" : ""}
              >
                <Link href={product.href} className="block h-full">
                  <div className={`product-card h-full ${isWide ? "product-card-wide" : ""} ${isPremium ? "product-card-premium" : ""}`}>
                    <div className={`product-card-inner ${isWide ? "md:flex-row" : ""}`}>
                      <div className={`product-card-image ${isWide ? "md:w-1/2 md:min-h-full" : ""}`}>
                        <Image
                          src={product.image}
                          alt={product.title}
                          fill
                          className="object-cover"
                        />
                        {isPremium && (
                          <div className="absolute top-4 right-4 px-3 py-1 rounded-full bg-gradient-to-r from-[#4ecdc4] to-[#a855f7] text-white text-xs font-medium flex items-center gap-1.5">
                            <Crown className="w-3 h-3" />
                            Premium
                          </div>
                        )}
                      </div>
                      <div className={`product-card-body ${isWide ? "md:w-1/2 md:flex md:flex-col md:justify-center" : ""}`}>
                        {/* Kiyotaka-style header with icon + brand */}
                        <div className="product-card-header">
                          {product.icon}
                          <span className="product-card-brand">{product.brand}</span>
                        </div>
                        <h3 className="product-card-title">{product.title}</h3>
                        <p className="product-card-desc">{product.description}</p>
                        <span className="product-card-link">
                          {isPremium ? "View Plans" : "Explore"}
                          <ArrowRight className="w-4 h-4" />
                        </span>
                      </div>
                    </div>
                  </div>
                </Link>
              </motion.div>
            );
          })}
        </div>
      </section>

      {/* ============================================
          HOW IT WORKS
          ============================================ */}
      <section className="how-section">
        <motion.div
          className="how-section-header"
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.6 }}
        >
          <h2 className="how-section-title">How It Works</h2>
        </motion.div>

        <div className="steps-container">
          {steps.map((step, index) => (
            <motion.div
              key={step.number}
              className="step"
              initial={{ opacity: 0, y: 30 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ duration: 0.5, delay: index * 0.15 }}
            >
              <span className="step-number">{step.number}</span>
              <h3 className="step-title">{step.title}</h3>
              <p className="step-desc">{step.description}</p>
            </motion.div>
          ))}
        </div>
      </section>

      {/* ============================================
          CHOOSE YOUR PLAN
          ============================================ */}
      <section className="py-24 px-4">
        <motion.div
          className="max-w-5xl mx-auto"
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.6 }}
        >
          <div className="text-center mb-12">
            <h2 className="text-3xl md:text-4xl font-bold text-white mb-4">
              Choose Your Plan
            </h2>
            <p className="text-[#71717a] text-lg max-w-2xl mx-auto">
              Start free or unlock premium quantitative trading systems
            </p>
          </div>

          <div className="grid md:grid-cols-2 gap-8 max-w-4xl mx-auto">
            {/* Free Tier */}
            <motion.div
              initial={{ opacity: 0, x: -20 }}
              whileInView={{ opacity: 1, x: 0 }}
              viewport={{ once: true }}
              transition={{ duration: 0.5, delay: 0.1 }}
              className="relative"
            >
              <div className="h-full bg-[rgba(10,10,10,0.9)] border border-[rgba(255,255,255,0.1)] rounded-2xl p-8">
                <div className="flex items-center gap-3 mb-4">
                  <div className="w-10 h-10 rounded-xl bg-[rgba(255,255,255,0.05)] flex items-center justify-center">
                    <Zap className="w-5 h-5 text-slate-400" />
                  </div>
                  <h3 className="text-2xl font-bold text-white">Free</h3>
                </div>

                <div className="mb-4">
                  <span className="text-4xl font-bold text-white">$0</span>
                  <span className="text-[#71717a]">/month</span>
                </div>

                <p className="text-[#71717a] mb-6">Access all charts and indicators</p>

                <ul className="space-y-3 mb-8">
                  {["All charts & heatmaps", "All on-chain indicators", "Daily data updates"].map((feature, index) => (
                    <li key={index} className="flex items-start gap-3">
                      <Check className="w-5 h-5 text-slate-500 mt-0.5 shrink-0" />
                      <span className="text-slate-300">{feature}</span>
                    </li>
                  ))}
                </ul>

                <Link href="/auth/signup">
                  <motion.button
                    className="w-full py-3 rounded-xl font-medium bg-[rgba(255,255,255,0.05)] text-slate-300 hover:bg-[rgba(255,255,255,0.1)] transition-all duration-300"
                    whileHover={{ scale: 1.02 }}
                    whileTap={{ scale: 0.98 }}
                  >
                    Get Started Free
                  </motion.button>
                </Link>
              </div>
            </motion.div>

            {/* Premium Tier */}
            <motion.div
              initial={{ opacity: 0, x: 20 }}
              whileInView={{ opacity: 1, x: 0 }}
              viewport={{ once: true }}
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
                  <h3 className="text-2xl font-bold text-white">Premium</h3>
                </div>

                <div className="mb-4">
                  <span className="text-4xl font-bold text-white">$19.99</span>
                  <span className="text-[#71717a]">/month</span>
                </div>

                <p className="text-[#71717a] mb-6">Unlock quantitative trading systems</p>

                <ul className="space-y-3 mb-8">
                  {[
                    "Everything in Free",
                    "EMRS Quantitative System",
                    "DCA Engine",
                    "Fair Value Model",
                    "AlphaNatt Suite Tools",
                    "Priority support",
                  ].map((feature, index) => (
                    <li key={index} className="flex items-start gap-3">
                      <Check className="w-5 h-5 text-[#4ecdc4] mt-0.5 shrink-0" />
                      <span className="text-slate-300">{feature}</span>
                    </li>
                  ))}
                </ul>

                <Link href="/pricing">
                  <motion.button
                    className="w-full py-3 rounded-xl font-medium bg-gradient-to-r from-[#4ecdc4] to-[#a855f7] text-white hover:opacity-90 transition-all duration-300 flex items-center justify-center gap-2"
                    whileHover={{ scale: 1.02 }}
                    whileTap={{ scale: 0.98 }}
                  >
                    Get Premium
                    <ExternalLink className="w-4 h-4" />
                  </motion.button>
                </Link>
              </div>
            </motion.div>
          </div>
        </motion.div>
      </section>

      {/* ============================================
          FINAL CTA
          ============================================ */}
      <section className="final-cta-section">
        <motion.div
          initial={{ opacity: 0, y: 30 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.7 }}
        >
          <h2 className="final-cta-title">
            Ready to trade{" "}
            <span className="gradient-text">smarter</span>?
          </h2>
          <p className="final-cta-subtitle">
            Join traders using data-driven analysis to stay ahead of the market.
          </p>

          <Link href="/auth/signin">
            <motion.button
              className="hero-cta-light"
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
            >
              <span>Get Started</span>
              <ArrowRight className="w-4 h-4" />
            </motion.button>
          </Link>
        </motion.div>
      </section>
    </div>
  );
}
