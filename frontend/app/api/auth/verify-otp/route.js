import { NextResponse } from "next/server";
import { sendWelcomeEmail } from "@/lib/mailer";

const BACKEND = process.env.BACKEND_API_BASE || process.env.NEXT_PUBLIC_API_BASE || "http://127.0.0.1:8000";

export async function POST(request) {
  try {
    const body = await request.json();
    const { send_welcome, ...backendBody } = body;
    const resp = await fetch(`${BACKEND}/api/auth/verify-otp`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(backendBody),
    });
    const data = await resp.json();
    if (!resp.ok) {
      return NextResponse.json(data, { status: resp.status });
    }

    let welcomeMail = null;
    if (send_welcome !== false) {
      try {
        welcomeMail = await sendWelcomeEmail({ to: data.email, name: data.name });
      } catch {
        // Non-blocking: account verification succeeds even if welcome dispatch fails
      }
    }

    return NextResponse.json(
      {
        ...data,
        welcome_mail_mode: welcomeMail?.mode || null,
        welcome_mail_preview_url: welcomeMail?.previewUrl || null,
      },
      { status: 200 }
    );
  } catch (err) {
    return NextResponse.json({ detail: err.message || "Server error" }, { status: 500 });
  }
}
