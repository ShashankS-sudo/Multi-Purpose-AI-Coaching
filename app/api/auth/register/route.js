import { NextResponse } from "next/server";
import { sendAuthOtpEmail } from "@/lib/mailer";

const BACKEND = process.env.BACKEND_API_BASE || process.env.NEXT_PUBLIC_API_BASE || "http://127.0.0.1:8000";

export async function POST(request) {
  try {
    const body = await request.json();
    const resp = await fetch(`${BACKEND}/api/auth/register`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const data = await resp.json();
    if (!resp.ok) {
      return NextResponse.json({ detail: data.detail || "Registration failed" }, { status: resp.status });
    }

    const mailRes = await sendAuthOtpEmail({
      to: data.email,
      name: data.name,
      otpCode: data.otp_code,
      purpose: "register",
    });

    return NextResponse.json({
      user_id: data.user_id,
      email: data.email,
      name: data.name,
      language: data.language,
      state: data.state,
      learning_mode: data.learning_mode,
      user_sha_key: data.user_sha_key,
      mail_mode: mailRes.mode,
      mail_preview_url: mailRes.previewUrl,
      ...(mailRes.mode !== "smtp" ? { dev_otp_hint: data.otp_code } : {}),
    });
  } catch (err) {
    return NextResponse.json({ detail: err.message || "Server error" }, { status: 500 });
  }
}
