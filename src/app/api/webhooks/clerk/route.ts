import { NextRequest, NextResponse } from "next/server";

const ADMIN_EMAILS = (process.env.ADMIN_EMAILS || process.env.ADMIN_EMAIL || "tahir.altalib@gmail.com")
  .split(",")
  .map((e) => e.trim().toLowerCase())
  .filter(Boolean);

export async function POST(req: NextRequest) {
  try {
    const payload = await req.json();
    const eventType = payload.type;

    if (eventType === "user.created") {
      const user = payload.data;
      const emails = user.email_addresses || [];
      const primaryEmail = emails.find(
        (e: { id: string }) => e.id === user.primary_email_address_id
      );

      if (primaryEmail && ADMIN_EMAILS.includes(primaryEmail.email_address.toLowerCase())) {
        const clerkSecretKey = process.env.CLERK_SECRET_KEY;
        if (!clerkSecretKey) {
          console.error("CLERK_SECRET_KEY not set, cannot assign admin role");
          return NextResponse.json({ received: true, adminAssigned: false });
        }

        const response = await fetch(
          `https://api.clerk.com/v1/users/${user.id}/metadata`,
          {
            method: "PATCH",
            headers: {
              Authorization: `Bearer ${clerkSecretKey}`,
              "Content-Type": "application/json",
            },
            body: JSON.stringify({
              public_metadata: {
                role: "admin",
              },
            }),
          }
        );

        if (response.ok) {
          console.log(`Admin role assigned to ${primaryEmail.email_address}`);
          return NextResponse.json({ received: true, adminAssigned: true });
        } else {
          console.error("Failed to assign admin role:", await response.text());
        }
      }
    }

    return NextResponse.json({ received: true });
  } catch (error) {
    console.error("Webhook error:", error);
    return NextResponse.json({ error: "Webhook processing failed" }, { status: 500 });
  }
}
