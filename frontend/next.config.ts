import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Allow images from any domain
  images: {
    unoptimized: true,
  },
  // Empty turbopack config for Next.js 16
  turbopack: {},
};

export default nextConfig;
