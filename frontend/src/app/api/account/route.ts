import { NextResponse } from "next/server"
import { auth } from "../../../../auth"
import { PrismaClient } from "@prisma/client"

const prisma = new PrismaClient()

export async function GET() {
    try {
        const session = await auth()

        if (!session?.user?.id) {
            return NextResponse.json({ error: "Unauthorized" }, { status: 401 })
        }

        const user = await prisma.user.findUnique({
            where: { id: session.user.id },
            select: {
                email: true,
                name: true,
                image: true,
                isPremium: true,
                createdAt: true,
            },
        })

        if (!user) {
            return NextResponse.json({ error: "User not found" }, { status: 404 })
        }

        return NextResponse.json(user)
    } catch (error) {
        console.error("Account fetch error:", error)
        return NextResponse.json(
            { error: "Failed to fetch account data" },
            { status: 500 }
        )
    }
}
