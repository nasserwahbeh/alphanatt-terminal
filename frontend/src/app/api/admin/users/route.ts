import { auth } from "../../../../../auth"
import { PrismaClient } from "@prisma/client"
import { NextRequest, NextResponse } from "next/server"

const prisma = new PrismaClient()

const ADMIN_EMAIL = "nasserwahbeh198@gmail.com"

// Check if the current user is admin
async function isAdmin() {
    const session = await auth()
    return session?.user?.email === ADMIN_EMAIL
}

// GET - List all users
export async function GET() {
    if (!(await isAdmin())) {
        return NextResponse.json({ error: "Unauthorized" }, { status: 403 })
    }

    try {
        const users = await prisma.user.findMany({
            select: {
                id: true,
                name: true,
                email: true,
                image: true,
                isPremium: true,
                createdAt: true,
            },
            orderBy: { createdAt: "desc" },
        })
        return NextResponse.json(users)
    } catch (error) {
        console.error("Failed to fetch users:", error)
        return NextResponse.json({ error: "Failed to fetch users" }, { status: 500 })
    }
}

// PATCH - Update user premium status
export async function PATCH(request: NextRequest) {
    if (!(await isAdmin())) {
        return NextResponse.json({ error: "Unauthorized" }, { status: 403 })
    }

    try {
        const { userId, isPremium } = await request.json()

        if (!userId || typeof isPremium !== "boolean") {
            return NextResponse.json({ error: "Invalid request body" }, { status: 400 })
        }

        const user = await prisma.user.update({
            where: { id: userId },
            data: { isPremium },
            select: {
                id: true,
                name: true,
                email: true,
                isPremium: true,
            },
        })

        return NextResponse.json(user)
    } catch (error) {
        console.error("Failed to update user:", error)
        return NextResponse.json({ error: "Failed to update user" }, { status: 500 })
    }
}

// DELETE - Delete a user
export async function DELETE(request: NextRequest) {
    if (!(await isAdmin())) {
        return NextResponse.json({ error: "Unauthorized" }, { status: 403 })
    }

    try {
        const { userId } = await request.json()

        if (!userId) {
            return NextResponse.json({ error: "User ID required" }, { status: 400 })
        }

        // Prevent deleting admin
        const user = await prisma.user.findUnique({ where: { id: userId } })
        if (user?.email === ADMIN_EMAIL) {
            return NextResponse.json({ error: "Cannot delete admin user" }, { status: 400 })
        }

        await prisma.user.delete({ where: { id: userId } })

        return NextResponse.json({ success: true })
    } catch (error) {
        console.error("Failed to delete user:", error)
        return NextResponse.json({ error: "Failed to delete user" }, { status: 500 })
    }
}
