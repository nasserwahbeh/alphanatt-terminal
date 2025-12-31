"use client";

import { useSession } from "next-auth/react";
import Image from "next/image";
import { useEffect, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
    Users,
    Crown,
    Trash2,
    RefreshCw,
    Shield,
    AlertTriangle,
    Check,
    X,
    Search
} from "lucide-react";
import { useRouter } from "next/navigation";

interface User {
    id: string;
    name: string | null;
    email: string | null;
    image: string | null;
    isPremium: boolean;
    createdAt: string;
}

const ADMIN_EMAIL = "nasserwahbeh198@gmail.com";

export default function AdminPage() {
    const { data: session, status } = useSession();
    const router = useRouter();
    const [users, setUsers] = useState<User[]>([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);
    const [searchTerm, setSearchTerm] = useState("");
    const [deleteConfirm, setDeleteConfirm] = useState<string | null>(null);
    const [updating, setUpdating] = useState<string | null>(null);

    // Check if current user is admin
    const isAdmin = session?.user?.email === ADMIN_EMAIL;

    // Redirect non-admins
    useEffect(() => {
        if (status === "loading") return;
        if (!session || !isAdmin) {
            router.push("/");
        }
    }, [session, status, isAdmin, router]);

    // Fetch users
    const fetchUsers = async () => {
        setLoading(true);
        try {
            const res = await fetch("/api/admin/users");
            if (!res.ok) throw new Error("Failed to fetch users");
            const data = await res.json();
            setUsers(data);
            setError(null);
        } catch (err) {
            setError(err instanceof Error ? err.message : "Unknown error");
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        if (isAdmin) {
            fetchUsers();
        }
    }, [isAdmin]);

    // Toggle premium status
    const togglePremium = async (userId: string, currentStatus: boolean) => {
        setUpdating(userId);
        try {
            const res = await fetch("/api/admin/users", {
                method: "PATCH",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ userId, isPremium: !currentStatus }),
            });
            if (!res.ok) throw new Error("Failed to update user");

            // Update local state
            setUsers(users.map(u =>
                u.id === userId ? { ...u, isPremium: !currentStatus } : u
            ));
        } catch (err) {
            setError(err instanceof Error ? err.message : "Failed to update");
        } finally {
            setUpdating(null);
        }
    };

    // Delete user
    const deleteUser = async (userId: string) => {
        setUpdating(userId);
        try {
            const res = await fetch("/api/admin/users", {
                method: "DELETE",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ userId }),
            });
            if (!res.ok) throw new Error("Failed to delete user");

            // Remove from local state
            setUsers(users.filter(u => u.id !== userId));
            setDeleteConfirm(null);
        } catch (err) {
            setError(err instanceof Error ? err.message : "Failed to delete");
        } finally {
            setUpdating(null);
        }
    };

    // Filter users by search
    const filteredUsers = users.filter(user =>
        (user.name?.toLowerCase() || "").includes(searchTerm.toLowerCase()) ||
        (user.email?.toLowerCase() || "").includes(searchTerm.toLowerCase())
    );

    // Loading state
    if (status === "loading" || (status === "authenticated" && !isAdmin)) {
        return (
            <div className="min-h-screen flex items-center justify-center">
                <div className="animate-pulse text-slate-400">Loading...</div>
            </div>
        );
    }

    // Not authorized
    if (!isAdmin) {
        return null;
    }

    return (
        <div className="min-h-screen px-4 py-6 md:px-8 lg:px-12">
            <div className="max-w-6xl mx-auto">
                {/* Header */}
                <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    className="mb-6"
                >
                    <div className="flex items-center justify-between">
                        <div className="flex items-center gap-3">
                            <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-purple-500/20 to-pink-500/20 border border-purple-500/30 flex items-center justify-center">
                                <Shield className="w-6 h-6 text-purple-400" />
                            </div>
                            <div>
                                <h1 className="text-2xl font-bold text-white">
                                    Admin Dashboard
                                </h1>
                                <p className="text-sm text-slate-500">
                                    Manage users and premium subscriptions
                                </p>
                            </div>
                        </div>
                        <button
                            onClick={fetchUsers}
                            disabled={loading}
                            className="p-2 rounded-lg bg-white/5 border border-white/10 hover:bg-white/10 transition-all"
                        >
                            <RefreshCw className={`w-5 h-5 text-slate-400 ${loading ? "animate-spin" : ""}`} />
                        </button>
                    </div>
                </motion.div>

                {/* Stats Cards */}
                <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: 0.05 }}
                    className="grid grid-cols-3 gap-4 mb-6"
                >
                    <div className="glass-card p-4">
                        <div className="flex items-center gap-3">
                            <div className="w-10 h-10 rounded-lg bg-cyan-500/10 flex items-center justify-center">
                                <Users className="w-5 h-5 text-cyan-400" />
                            </div>
                            <div>
                                <div className="text-2xl font-bold text-white">{users.length}</div>
                                <div className="text-xs text-slate-500">Total Users</div>
                            </div>
                        </div>
                    </div>
                    <div className="glass-card p-4">
                        <div className="flex items-center gap-3">
                            <div className="w-10 h-10 rounded-lg bg-purple-500/10 flex items-center justify-center">
                                <Crown className="w-5 h-5 text-purple-400" />
                            </div>
                            <div>
                                <div className="text-2xl font-bold text-white">
                                    {users.filter(u => u.isPremium).length}
                                </div>
                                <div className="text-xs text-slate-500">Premium Users</div>
                            </div>
                        </div>
                    </div>
                    <div className="glass-card p-4">
                        <div className="flex items-center gap-3">
                            <div className="w-10 h-10 rounded-lg bg-green-500/10 flex items-center justify-center">
                                <Users className="w-5 h-5 text-green-400" />
                            </div>
                            <div>
                                <div className="text-2xl font-bold text-white">
                                    {users.filter(u => !u.isPremium).length}
                                </div>
                                <div className="text-xs text-slate-500">Free Users</div>
                            </div>
                        </div>
                    </div>
                </motion.div>

                {/* Search Bar */}
                <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: 0.1 }}
                    className="mb-4"
                >
                    <div className="relative">
                        <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-500" />
                        <input
                            type="text"
                            placeholder="Search users by name or email..."
                            value={searchTerm}
                            onChange={(e) => setSearchTerm(e.target.value)}
                            className="w-full pl-10 pr-4 py-2.5 bg-white/5 border border-white/10 rounded-xl text-white placeholder-slate-500 focus:outline-none focus:border-purple-500/50 transition-all"
                        />
                    </div>
                </motion.div>

                {/* Error */}
                {error && (
                    <div className="glass-card p-4 border-red-500/30 mb-4">
                        <p className="text-red-400 text-sm">{error}</p>
                    </div>
                )}

                {/* Users Table */}
                <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: 0.15 }}
                    className="glass-card overflow-hidden"
                >
                    <div className="overflow-x-auto">
                        <table className="w-full">
                            <thead>
                                <tr className="border-b border-white/5">
                                    <th className="text-left text-xs font-medium text-slate-500 uppercase tracking-wider px-4 py-3">User</th>
                                    <th className="text-left text-xs font-medium text-slate-500 uppercase tracking-wider px-4 py-3">Email</th>
                                    <th className="text-left text-xs font-medium text-slate-500 uppercase tracking-wider px-4 py-3">Status</th>
                                    <th className="text-left text-xs font-medium text-slate-500 uppercase tracking-wider px-4 py-3">Joined</th>
                                    <th className="text-right text-xs font-medium text-slate-500 uppercase tracking-wider px-4 py-3">Actions</th>
                                </tr>
                            </thead>
                            <tbody>
                                {filteredUsers.map((user, idx) => (
                                    <tr
                                        key={user.id}
                                        className={`border-b border-white/5 hover:bg-white/[0.02] transition-colors ${user.email === ADMIN_EMAIL ? "bg-purple-500/5" : ""
                                            }`}
                                    >
                                        <td className="px-4 py-3">
                                            <div className="flex items-center gap-3">
                                                {user.image ? (
                                                    <Image
                                                        src={user.image}
                                                        alt={user.name || "User"}
                                                        width={32}
                                                        height={32}
                                                        className="w-8 h-8 rounded-lg object-cover"
                                                    />
                                                ) : (
                                                    <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-cyan-500 to-purple-500 flex items-center justify-center text-white text-xs font-bold">
                                                        {user.name?.charAt(0) || "?"}
                                                    </div>
                                                )}
                                                <div>
                                                    <div className="text-sm font-medium text-white flex items-center gap-2">
                                                        {user.name || "Unknown"}
                                                        {user.email === ADMIN_EMAIL && (
                                                            <span className="px-1.5 py-0.5 text-[10px] bg-purple-500/20 text-purple-400 rounded">
                                                                ADMIN
                                                            </span>
                                                        )}
                                                    </div>
                                                </div>
                                            </div>
                                        </td>
                                        <td className="px-4 py-3">
                                            <span className="text-sm text-slate-400">{user.email}</span>
                                        </td>
                                        <td className="px-4 py-3">
                                            {user.isPremium ? (
                                                <span className="inline-flex items-center gap-1 px-2 py-1 text-xs font-medium bg-purple-500/20 text-purple-400 rounded-lg">
                                                    <Crown className="w-3 h-3" />
                                                    Premium
                                                </span>
                                            ) : (
                                                <span className="inline-flex items-center gap-1 px-2 py-1 text-xs font-medium bg-slate-500/20 text-slate-400 rounded-lg">
                                                    Free
                                                </span>
                                            )}
                                        </td>
                                        <td className="px-4 py-3">
                                            <span className="text-sm text-slate-500">
                                                {new Date(user.createdAt).toLocaleDateString()}
                                            </span>
                                        </td>
                                        <td className="px-4 py-3">
                                            <div className="flex items-center justify-end gap-2">
                                                {/* Toggle Premium */}
                                                <button
                                                    onClick={() => togglePremium(user.id, user.isPremium)}
                                                    disabled={updating === user.id}
                                                    className={`px-3 py-1.5 text-xs font-medium rounded-lg transition-all ${user.isPremium
                                                            ? "bg-slate-500/20 text-slate-400 hover:bg-slate-500/30"
                                                            : "bg-purple-500/20 text-purple-400 hover:bg-purple-500/30"
                                                        } ${updating === user.id ? "opacity-50" : ""}`}
                                                >
                                                    {user.isPremium ? "Remove Premium" : "Give Premium"}
                                                </button>

                                                {/* Delete Button */}
                                                {user.email !== ADMIN_EMAIL && (
                                                    <>
                                                        {deleteConfirm === user.id ? (
                                                            <div className="flex items-center gap-1">
                                                                <button
                                                                    onClick={() => deleteUser(user.id)}
                                                                    disabled={updating === user.id}
                                                                    className="p-1.5 bg-red-500/20 text-red-400 rounded-lg hover:bg-red-500/30 transition-all"
                                                                >
                                                                    <Check className="w-4 h-4" />
                                                                </button>
                                                                <button
                                                                    onClick={() => setDeleteConfirm(null)}
                                                                    className="p-1.5 bg-slate-500/20 text-slate-400 rounded-lg hover:bg-slate-500/30 transition-all"
                                                                >
                                                                    <X className="w-4 h-4" />
                                                                </button>
                                                            </div>
                                                        ) : (
                                                            <button
                                                                onClick={() => setDeleteConfirm(user.id)}
                                                                className="p-1.5 bg-red-500/10 text-red-400/60 rounded-lg hover:bg-red-500/20 hover:text-red-400 transition-all"
                                                            >
                                                                <Trash2 className="w-4 h-4" />
                                                            </button>
                                                        )}
                                                    </>
                                                )}
                                            </div>
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>

                    {filteredUsers.length === 0 && !loading && (
                        <div className="p-8 text-center">
                            <p className="text-slate-500">No users found</p>
                        </div>
                    )}

                    {loading && (
                        <div className="p-8 text-center">
                            <div className="animate-pulse text-slate-400">Loading users...</div>
                        </div>
                    )}
                </motion.div>
            </div>
        </div>
    );
}
