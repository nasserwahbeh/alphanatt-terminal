import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";
import Navbar from "@/components/Navbar";
import BackgroundOrbs from "@/components/BackgroundOrbs";
import AuthProvider from "@/components/AuthProvider";
import Footer from "@/components/Footer";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
});

export const metadata: Metadata = {
  title: "AlphaNatt Terminal | Quantitative Trading Dashboard",
  description: "Production-grade quantitative trading dashboard with EMRS momentum rotation, Bitcoin DCA engine, fair value models, and institutional-grade analytics.",
  keywords: ["trading", "bitcoin", "crypto", "DCA", "quantitative", "analytics"],
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark">
      <body className={`${inter.variable} antialiased`}>
        <AuthProvider>
          <BackgroundOrbs />
          <Navbar />
          <main className="relative z-10 pt-20">
            {children}
          </main>
          <Footer />
        </AuthProvider>
      </body>
    </html>
  );
}
