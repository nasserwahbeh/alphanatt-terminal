"use client";

import Link from "next/link";
import { motion } from "framer-motion";
import { ArrowRight, TrendingUp, Target, Layers } from "lucide-react";
import { useMemo } from "react";

// ============================================
// GENERATE STARS (memoized to prevent re-render)
// ============================================

function useStars(count: number = 100) {
  return useMemo(() =>
    Array.from({ length: count }, (_, i) => ({
      id: i,
      left: Math.random() * 100,
      top: Math.random() * 70, // Keep stars in upper 70%
      size: Math.random() * 2 + 1,
      duration: Math.random() * 3 + 2, // 2-5s
      delay: Math.random() * 5,
    })),
    [count]
  );
}

// ============================================
// PRODUCT DATA
// ============================================

const products = [
  {
    title: "EMRS Strategy",
    description: "Momentum-based rotation between BTC, Gold, and Cash with adaptive allocation signals.",
    href: "/emrs",
    tag: "Live Signals",
    icon: TrendingUp,
    accent: "#8b5cf6",
  },
  {
    title: "Fair Value Model",
    description: "Three macro regression models weighted dynamically for Bitcoin's fundamental value.",
    href: "/composite-fair-value",
    tag: "3 Models",
    icon: Layers,
    accent: "#06b6d4",
  },
  {
    title: "DCA Engine",
    description: "ML determines optimal accumulation periods using multi-factor analysis.",
    href: "/dca",
    tag: "92% Confidence",
    icon: Target,
    accent: "#d946ef",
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
    description: "Access ML-powered signals and fair value models.",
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
            Trade the future, <em>smarter</em>
          </h1>

          <p className="hero-subtitle-kiyotaka">
            Why guess when you can know?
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
            const Icon = product.icon;
            // Alternate slide direction: left for even indices, right for odd
            const slideDirection = index % 2 === 0 ? -50 : 50;

            return (
              <motion.div
                key={product.title}
                initial={{ opacity: 0, x: slideDirection }}
                whileInView={{ opacity: 1, x: 0 }}
                viewport={{ once: true, margin: "-100px" }}
                transition={{
                  duration: 0.7,
                  delay: index * 0.15,
                  ease: [0.23, 1, 0.32, 1]
                }}
              >
                <Link href={product.href} className="block">
                  <div className="product-card">
                    <div className="product-card-inner">
                      <div className="product-card-image">
                        <div className="product-placeholder">
                          <div
                            className="product-placeholder-icon"
                            style={{
                              background: `${product.accent}20`,
                              borderColor: `${product.accent}40`,
                            }}
                          >
                            <Icon
                              className="w-full h-full"
                              style={{ color: product.accent }}
                            />
                          </div>
                        </div>
                        <span
                          className="product-card-tag"
                          style={{ background: product.accent }}
                        >
                          {product.tag}
                        </span>
                      </div>
                      <div className="product-card-body">
                        <h3 className="product-card-title">{product.title}</h3>
                        <p className="product-card-desc">{product.description}</p>
                        <span
                          className="product-card-link"
                          style={{ color: product.accent }}
                        >
                          Explore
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
