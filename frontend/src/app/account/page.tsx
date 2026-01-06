"use client";

import { useEffect, useState } from "react";
import { useSession } from "next-auth/react";
import { useRouter } from "next/navigation";
import { motion } from "framer-motion";
import {
    User,
    Mail,
    Calendar,
    Crown,
    CreditCard,
    Loader2,
    ExternalLink,
    Sparkles,
} from "lucide-react";
import Image from "next/image";
import Link from "next/link";

const WHOP_DASHBOARD_URL = "https://whop.com/orders";

interface UserData {
    email: string;
    name: string | null;
    image: string | null;
    isPremium: boolean;
    createdAt: string;
}

export default function AccountPage() {
    const { data: session, status } = useSession();
    const router = useRouter();
    const [userData, setUserData] = useState<UserData | null>(null);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        if (status === "unauthenticated") {
            router.push("/auth/signin?callbackUrl=/account");
        }
    }, [status, router]);

    useEffect(() => {
        const fetchUserData = async () => {
            if (session?.user?.id) {
                try {
                    const res = await fetch("/api/account");
                    if (res.ok) {
                        const data = await res.json();
                        setUserData(data);
                    }
                } catch (error) {
                    console.error("Failed to fetch user data:", error);
                } finally {
                    setLoading(false);
                }
            }
        };

        if (session?.user) {
            fetchUserData();
        }
    }, [session]);

    if (status === "loading" || loading) {
        return (
            <div className="min-h-[calc(100vh-5rem)] flex items-center justify-center">
                <Loader2 className="w-8 h-8 text-[#4ecdc4] animate-spin" />
            </div>
        );
    }

    if (!session) {
        return null;
    }

    const memberSince = userData?.createdAt
        ? new Date(userData.createdAt).toLocaleDateString("en-US", {
              month: "long",
              year: "numeric",
          })
        : "N/A";

    return (
        <div className="min-h-[calc(100vh-5rem)] px-4 py-12">
            <div className="max-w-2xl mx-auto">
                <motion.div
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.5 }}
                >
                    <h1 className="text-3xl font-bold text-white mb-8">My Account</h1>

                    {/* Profile Card */}
                    <div className="relative mb-6">
                        <div className="absolute -inset-0.5 bg-gradient-to-r from-[#4ecdc4]/20 to-[#a855f7]/20 rounded-2xl blur-lg opacity-50" />
                        <div className="relative bg-[rgba(10,10,10,0.9)] border border-[rgba(255,255,255,0.1)] rounded-2xl p-6">
                            <h2 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
                                <User className="w-5 h-5 text-[#4ecdc4]" />
                                Profile
                            </h2>

                            <div className="flex items-center gap-4 mb-6">
                                {session.user?.image ? (
                                    <Image
                                        src={session.user.image}
                                        alt={session.user.name || "User"}
                                        width={64}
                                        height={64}
                                        className="w-16 h-16 rounded-xl object-cover"
                                    />
                                ) : (
                                    <div className="w-16 h-16 rounded-xl bg-gradient-to-br from-[#4ecdc4] to-[#a855f7] flex items-center justify-center">
                                        <User className="w-8 h-8 text-white" />
                                    </div>
                                )}
                                <div>
                                    <p className="text-xl font-medium text-white">
                                        {session.user?.name || "User"}
                                    </p>
                                    <p className="text-[#71717a] text-sm flex items-center gap-1">
                                        <Mail className="w-3.5 h-3.5" />
                                        {session.user?.email}
                                    </p>
                                </div>
                            </div>

                            <div className="flex items-center gap-2 text-[#71717a] text-sm">
                                <Calendar className="w-4 h-4" />
                                <span>Member since {memberSince}</span>
                            </div>
                        </div>
                    </div>

                    {/* Subscription Card */}
                    <div className="relative">
                        <div className="absolute -inset-0.5 bg-gradient-to-r from-[#4ecdc4]/20 to-[#a855f7]/20 rounded-2xl blur-lg opacity-50" />
                        <div className="relative bg-[rgba(10,10,10,0.9)] border border-[rgba(255,255,255,0.1)] rounded-2xl p-6">
                            <h2 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
                                <CreditCard className="w-5 h-5 text-[#4ecdc4]" />
                                Subscription
                            </h2>

                            <div className="space-y-4">
                                {/* Current Plan */}
                                <div className="flex items-center justify-between p-4 bg-[rgba(255,255,255,0.03)] rounded-xl border border-[rgba(255,255,255,0.05)]">
                                    <div className="flex items-center gap-3">
                                        {session.user?.isPremium ? (
                                            <div className="w-10 h-10 rounded-lg bg-gradient-to-br from-[rgba(78,205,196,0.2)] to-[rgba(168,85,247,0.2)] flex items-center justify-center">
                                                <Crown className="w-5 h-5 text-[#4ecdc4]" />
                                            </div>
                                        ) : (
                                            <div className="w-10 h-10 rounded-lg bg-[rgba(255,255,255,0.05)] flex items-center justify-center">
                                                <User className="w-5 h-5 text-slate-400" />
                                            </div>
                                        )}
                                        <div>
                                            <p className="font-medium text-white">
                                                {session.user?.isPremium ? "Premium" : "Free"}
                                            </p>
                                            <p className="text-sm text-[#71717a]">
                                                {session.user?.isPremium
                                                    ? "Full access to all features"
                                                    : "Basic access"}
                                            </p>
                                        </div>
                                    </div>
                                    {session.user?.isPremium && (
                                        <span className="px-3 py-1 rounded-full text-xs font-medium bg-gradient-to-r from-[#4ecdc4]/20 to-[#a855f7]/20 text-[#4ecdc4] border border-[#4ecdc4]/20">
                                            <Sparkles className="w-3 h-3 inline-block mr-1" />
                                            Active
                                        </span>
                                    )}
                                </div>

                                {/* Actions */}
                                <div className="pt-4">
                                    {session.user?.isPremium ? (
                                        <motion.a
                                            href={WHOP_DASHBOARD_URL}
                                            target="_blank"
                                            rel="noopener noreferrer"
                                            className="w-full py-3 rounded-xl font-medium bg-[rgba(255,255,255,0.05)] text-white hover:bg-[rgba(255,255,255,0.1)] transition-all duration-300 flex items-center justify-center gap-2"
                                            whileHover={{ scale: 1.01 }}
                                            whileTap={{ scale: 0.99 }}
                                        >
                                            Manage on Whop
                                            <ExternalLink className="w-4 h-4" />
                                        </motion.a>
                                    ) : (
                                        <Link href="/pricing">
                                            <motion.button
                                                className="w-full py-3 rounded-xl font-medium bg-gradient-to-r from-[#4ecdc4] to-[#a855f7] text-white hover:opacity-90 transition-all duration-300"
                                                whileHover={{ scale: 1.01 }}
                                                whileTap={{ scale: 0.99 }}
                                            >
                                                Upgrade to Premium
                                            </motion.button>
                                        </Link>
                                    )}
                                </div>

                                <p className="text-xs text-[#52525b] text-center pt-2">
                                    {session.user?.isPremium
                                        ? "Manage your subscription, update payment, or cancel on Whop"
                                        : "Get premium to unlock all charts and features"}
                                </p>
                            </div>
                        </div>
                    </div>
                </motion.div>
            </div>
        </div>
    );
}
