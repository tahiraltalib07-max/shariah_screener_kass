import { NextResponse } from "next/server";
import { auth } from "@clerk/nextjs/server";

const ADMIN_EMAILS = (process.env.ADMIN_EMAILS || process.env.ADMIN_EMAIL || "tahir.altalib@gmail.com")
  .split(",")
  .map((e) => e.trim().toLowerCase())
  .filter(Boolean);

export async function POST() {
  const clerkSecretKey = process.env.CLERK_SECRET_KEY;
  if (!clerkSecretKey) {
    return NextResponse.json({ error: "Server not configured" }, { status: 500 });
  }

  const results: { email: string; success: boolean; error?: string }[] = [];

  for (const adminEmail of ADMIN_EMAILS) {
    try {
      const usersResponse = await fetch(
        `https://api.clerk.com/v1/users?email_address=${encodeURIComponent(adminEmail)}`,
        {
          headers: {
            Authorization: `Bearer ${clerkSecretKey}`,
          },
        }
      );

      if (!usersResponse.ok) {
        results.push({ email: adminEmail, success: false, error: "Failed to find user" });
        continue;
      }

      const users = await usersResponse.json();
      if (users.length === 0) {
        results.push({ email: adminEmail, success: false, error: "User not found. Sign up first." });
        continue;
      }

      const adminUser = users[0];

      const metadataResponse = await fetch(
        `https://api.clerk.com/v1/users/${adminUser.id}/metadata`,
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

      if (metadataResponse.ok) {
        results.push({ email: adminEmail, success: true });
      } else {
        const errorText = await metadataResponse.text();
        results.push({ email: adminEmail, success: false, error: errorText });
      }
    } catch (error) {
      results.push({ email: adminEmail, success: false, error: "Setup failed" });
    }
  }

  const allSuccess = results.every((r) => r.success);
  return NextResponse.json({
    success: allSuccess,
    results,
  }, { status: allSuccess ? 200 : 207 });
}
