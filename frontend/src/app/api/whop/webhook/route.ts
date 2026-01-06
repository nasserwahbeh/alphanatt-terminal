import { NextRequest, NextResponse } from "next/server"
import { PrismaClient } from "@prisma/client"
import crypto from "crypto"

const prisma = new PrismaClient()

// Verify Whop webhook signature
function verifyWebhookSignature(payload: string, signature: string, secret: string): boolean {
    const expectedSignature = crypto
        .createHmac("sha256", secret)
        .update(payload)
        .digest("hex")
    return crypto.timingSafeEqual(
        Buffer.from(signature),
        Buffer.from(expectedSignature)
    )
}

export async function POST(req: NextRequest) {
    try {
        const body = await req.text()
        const signature = req.headers.get("x-whop-signature") || ""

        // Verify webhook signature if secret is configured
        const webhookSecret = process.env.WHOP_WEBHOOK_SECRET
        if (webhookSecret && signature) {
            const isValid = verifyWebhookSignature(body, signature, webhookSecret)
            if (!isValid) {
                console.error("Invalid Whop webhook signature")
                return NextResponse.json({ error: "Invalid signature" }, { status: 401 })
            }
        }

        const event = JSON.parse(body)
        const eventType = event.action || event.event || event.type

        console.log("Whop webhook received:", eventType)

        // Extract user email from the webhook payload
        // Whop sends user info in different locations depending on event
        const userEmail =
            event.data?.email ||
            event.data?.user?.email ||
            event.membership?.user?.email ||
            event.user?.email

        const membershipId =
            event.data?.id ||
            event.membership?.id ||
            event.data?.membership_id

        const whopUserId =
            event.data?.user?.id ||
            event.membership?.user?.id ||
            event.user?.id

        if (!userEmail) {
            console.log("No email found in webhook payload:", JSON.stringify(event, null, 2))
            return NextResponse.json({ error: "No email in payload" }, { status: 400 })
        }

        const normalizedEmail = userEmail.toLowerCase()

        switch (eventType) {
            case "membership.went_valid":
            case "membership.created":
            case "membership_went_valid": {
                // Grant premium access
                const user = await prisma.user.findUnique({
                    where: { email: normalizedEmail }
                })

                if (user) {
                    await prisma.user.update({
                        where: { email: normalizedEmail },
                        data: {
                            isPremium: true,
                            whopMembershipId: membershipId || null,
                            whopUserId: whopUserId || null,
                        }
                    })
                    console.log(`Premium granted to user: ${normalizedEmail}`)
                } else {
                    console.log(`User not found for email: ${normalizedEmail} - they need to sign up first`)
                }
                break
            }

            case "membership.went_invalid":
            case "membership.cancelled":
            case "membership_went_invalid": {
                // Revoke premium access
                const user = await prisma.user.findUnique({
                    where: { email: normalizedEmail }
                })

                if (user) {
                    await prisma.user.update({
                        where: { email: normalizedEmail },
                        data: {
                            isPremium: false,
                            whopMembershipId: null,
                            whopUserId: null,
                        }
                    })
                    console.log(`Premium revoked from user: ${normalizedEmail}`)
                }
                break
            }

            default:
                console.log(`Unhandled Whop event type: ${eventType}`)
        }

        return NextResponse.json({ received: true })
    } catch (error) {
        console.error("Whop webhook error:", error)
        return NextResponse.json(
            { error: "Webhook processing failed" },
            { status: 500 }
        )
    }
}
