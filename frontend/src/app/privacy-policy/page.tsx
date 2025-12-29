import { Metadata } from "next";

export const metadata: Metadata = {
    title: "Privacy Policy | AlphaNatt Terminal",
    description: "Privacy Policy for AlphaNatt Terminal - Learn how we handle your data.",
};

export default function PrivacyPolicyPage() {
    return (
        <div className="min-h-screen relative px-6 py-20 md:px-12 lg:px-20">
            <div className="max-w-4xl mx-auto">
                <h1 className="text-4xl font-bold text-white mb-8 tracking-tight">
                    Privacy Policy
                </h1>

                <div className="prose prose-invert max-w-none">
                    <p className="text-[#a1a1aa] text-lg mb-8 leading-relaxed">
                        Last updated: {new Date().toLocaleDateString('en-US', { month: 'long', day: 'numeric', year: 'numeric' })}
                    </p>

                    <div className="space-y-8">
                        <section className="p-6 rounded-2xl bg-[rgba(255,255,255,0.02)] border border-[rgba(255,255,255,0.04)]">
                            <h2 className="text-xl font-semibold text-white mb-4">1. Information We Collect</h2>
                            <p className="text-[#71717a] leading-relaxed">
                                We collect information you provide directly to us, such as when you create an account,
                                use our services, or communicate with us. This may include your name, email address,
                                and any other information you choose to provide.
                            </p>
                        </section>

                        <section className="p-6 rounded-2xl bg-[rgba(255,255,255,0.02)] border border-[rgba(255,255,255,0.04)]">
                            <h2 className="text-xl font-semibold text-white mb-4">2. How We Use Your Information</h2>
                            <p className="text-[#71717a] leading-relaxed">
                                We use the information we collect to provide, maintain, and improve our services,
                                to communicate with you, and to personalize your experience on AlphaNatt Terminal.
                            </p>
                        </section>

                        <section className="p-6 rounded-2xl bg-[rgba(255,255,255,0.02)] border border-[rgba(255,255,255,0.04)]">
                            <h2 className="text-xl font-semibold text-white mb-4">3. Data Security</h2>
                            <p className="text-[#71717a] leading-relaxed">
                                We implement appropriate security measures to protect your personal information
                                against unauthorized access, alteration, disclosure, or destruction.
                            </p>
                        </section>

                        <section className="p-6 rounded-2xl bg-[rgba(255,255,255,0.02)] border border-[rgba(255,255,255,0.04)]">
                            <h2 className="text-xl font-semibold text-white mb-4">4. Contact Us</h2>
                            <p className="text-[#71717a] leading-relaxed">
                                If you have any questions about this Privacy Policy, please contact us at{" "}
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
