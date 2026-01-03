"use client";

import Link from "next/link";
import Image from "next/image";
import { motion } from "framer-motion";
import { ArrowRight } from "lucide-react";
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
    // Layers/stack icon SVG
    icon: (
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" className="product-card-logo">
        <path d="M12 2L2 7l10 5 10-5-10-5z" />
        <path d="M2 17l10 5 10-5" />
        <path d="M2 12l10 5 10-5" />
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
            Trade Smarter. <em>Spend Nothing.</em>
          </h1>

          <p className="hero-subtitle-kiyotaka">
            Why pay for premium signals when you can generate your own?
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
                        <Image
                          src={product.image}
                          alt={product.title}
                          fill
                          className="object-cover"
                        />
                      </div>
                      <div className="product-card-body">
                        {/* Kiyotaka-style header with icon + brand */}
                        <div className="product-card-header">
                          {product.icon}
                          <span className="product-card-brand">{product.brand}</span>
                        </div>
                        <h3 className="product-card-title">{product.title}</h3>
                        <p className="product-card-desc">{product.description}</p>
                        <span className="product-card-link">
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
