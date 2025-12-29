import { Metadata } from "next";

export const metadata: Metadata = {
    title: "Terms of Service | AlphaNatt Terminal",
    description: "Terms of Service for AlphaNatt Terminal - Read our terms and conditions.",
};

export default function TermsOfServicePage() {
    return (
        <div className="min-h-screen relative px-6 py-20 md:px-12 lg:px-20">
            <div className="max-w-4xl mx-auto">
                <h1 className="text-4xl font-bold text-white mb-8 tracking-tight">
                    Terms of Service
                </h1>

                <div className="prose prose-invert max-w-none">
                    <p className="text-[#a1a1aa] text-lg mb-8 leading-relaxed">
                        Last updated: {new Date().toLocaleDateString('en-US', { month: 'long', day: 'numeric', year: 'numeric' })}
                    </p>

                    <div className="space-y-8">
                        <section className="p-6 rounded-2xl bg-[rgba(255,255,255,0.02)] border border-[rgba(255,255,255,0.04)]">
                            <h2 className="text-xl font-semibold text-white mb-4">1. Acceptance of Terms</h2>
                            <p className="text-[#71717a] leading-relaxed">
                                By accessing and using AlphaNatt Terminal, you accept and agree to be bound by these
                                Terms of Service. If you do not agree to these terms, please do not use our services.
                            </p>
                        </section>

                        <section className="p-6 rounded-2xl bg-[rgba(255,255,255,0.02)] border border-[rgba(255,255,255,0.04)]">
                            <h2 className="text-xl font-semibold text-white mb-4">2. Not Financial Advice</h2>
                            <p className="text-[#71717a] leading-relaxed">
                                <strong className="text-white">Important:</strong> All data, signals, and information
                                provided by AlphaNatt Terminal are for informational purposes only and do not constitute
                                financial advice. You should not rely on this information to make investment decisions.
                                Always consult with a qualified financial advisor before making any investment.
                            </p>
                        </section>

                        <section className="p-6 rounded-2xl bg-[rgba(255,255,255,0.02)] border border-[rgba(255,255,255,0.04)]">
                            <h2 className="text-xl font-semibold text-white mb-4">3. Use of Services</h2>
                            <p className="text-[#71717a] leading-relaxed">
                                You agree to use our services only for lawful purposes and in accordance with these Terms.
                                You are responsible for maintaining the security of your account credentials.
                            </p>
                        </section>

                        <section className="p-6 rounded-2xl bg-[rgba(255,255,255,0.02)] border border-[rgba(255,255,255,0.04)]">
                            <h2 className="text-xl font-semibold text-white mb-4">4. Limitation of Liability</h2>
                            <p className="text-[#71717a] leading-relaxed">
                                AlphaNatt Terminal shall not be liable for any indirect, incidental, special, consequential,
                                or punitive damages resulting from your use of the services. Trading and investing involve
                                risk, and past performance is not indicative of future results.
                            </p>
                        </section>

                        <section className="p-6 rounded-2xl bg-[rgba(255,255,255,0.02)] border border-[rgba(255,255,255,0.04)]">
                            <h2 className="text-xl font-semibold text-white mb-4">5. Contact Us</h2>
                            <p className="text-[#71717a] leading-relaxed">
                                If you have any questions about these Terms of Service, please contact us at{" "}
                                <a
                                    href="mailto:contact@alphanatt.com"
                                    className="text-[#4ecdc4] hover:underline"
                                >
                                    contact@alphanatt.com
                                </a>.
                            </p>
                        </section>
                    </div>
                </div>
            </div>
        </div>
    );
}
